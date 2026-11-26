// One-test encrypted R2 transfer. Only a running workflow in the owner's
// exact repository/branch can request the two authorized social assets.
// No plaintext media, credentials, or private keys are served or committed.
const REPO='GGIANLUCAA/Tra-le-pagine-';
const REPO_ID='1424142756';
const BRANCH='feature/facebook-graphpost-mcp-v1';
const WORKFLOW='.github/workflows/facebook-encrypted-transfer-test.yml';
const EXP=Date.parse('2026-11-26T10:00:00Z');
const CHUNK=1048576;
const ASSETS={video:{name:'02_Simberg_Facebook.mp4',size:22139644},cover:{name:'02_Simberg_cover.jpg',size:1009717}};
const PREFIX='facebook-staging/20261125/';
const enc=new TextEncoder();
const fail=(status,code)=>new Response(null,{status,headers:{'Cache-Control':'no-store','X-Artvision-Transfer-Status':code}});
const b64=s=>Uint8Array.from(atob(s.replace(/-/g,'+').replace(/_/g,'/').padEnd(Math.ceil(s.length/4)*4,'=')),c=>c.charCodeAt(0));
const b64out=b=>btoa(String.fromCharCode(...new Uint8Array(b))).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'');
const cache=new Map();
async function gh(path){const r=await fetch('https://api.github.com/repos/'+REPO+path,{redirect:'error',headers:{Accept:'application/vnd.github+json','User-Agent':'ArtVision-encrypted-transfer-v1'}});if(!r.ok)throw Error('github-'+r.status);return r.json();}
async function identity(run){
 const old=cache.get(run);
 if(old&&old.until>Date.now())return old.value;
 const r=await gh('/actions/runs/'+run);
 if(String(r.id)!==run||String(r.repository?.id)!==REPO_ID||r.head_branch!==BRANCH||r.path!==WORKFLOW||r.event!=='push'||r.status!=='in_progress'||r.run_attempt!==1)throw Error('run-mismatch');
 const f=await gh('/contents/requests/facebook-transfer/'+run+'.json?ref='+encodeURIComponent(BRANCH));
 if(f.encoding!=='base64'||f.size>8000)throw Error('key-format');
 const doc=JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(f.content.replace(/\s/g,'')),c=>c.charCodeAt(0))));
 if(String(doc.run_id)!==run||doc.head_sha!==r.head_sha||doc.scope!=='simberg-v218-transfer-only'||!Number.isFinite(doc.expires)||doc.expires*1000<Date.now()||doc.expires*1000>EXP)throw Error('key-identity');
 for(const k of [doc.signing,doc.encryption])if(k?.kty!=='RSA'||typeof k.n!=='string'||k.n.length<340||k.n.length>700||k.e!=='AQAB'||k.d)throw Error('key-invalid');
 const signing=await crypto.subtle.importKey('jwk',doc.signing,{name:'RSA-PSS',hash:'SHA-256'},false,['verify']);
 const encryption=await crypto.subtle.importKey('jwk',doc.encryption,{name:'RSA-OAEP',hash:'SHA-256'},false,['encrypt']);
 const value={signing,encryption,expires:doc.expires};
 if(cache.size>8)cache.clear();
 cache.set(run,{value,until:Math.min(Date.now()+60000,doc.expires*1000)});
 return value;
}
export default {async fetch(req,env){
 if(Date.now()>=EXP)return fail(410,'expired');
 const u=new URL(req.url),m=/^\/v1\/([0-9]{1,20})\/(video|cover)\/([0-9]{1,3})$/.exec(u.pathname);
 if(req.method!=='GET'||!m||u.search)return fail(404,'route');
 const [_,run,asset,num]=m;const index=Number(num),f=ASSETS[asset],offset=index*CHUNK;
 if(String(index)!==num||offset>=f.size)return fail(404,'range');
 const stamp=req.headers.get('X-Transfer-Time')||'',sig=req.headers.get('X-Transfer-Signature')||'';
 if(!/^\d{10}$/.test(stamp)||Math.abs(Math.floor(Date.now()/1000)-Number(stamp))>90||!/^[-_A-Za-z0-9]{340,700}$/.test(sig))return fail(401,'proof-required');
 let id;
 try{id=await identity(run);}catch(e){return fail(403,String(e.message).startsWith('github-')?e.message:'identity-rejected');}
 const aad=enc.encode('GET|'+u.pathname+'|'+stamp);
 try{if(!await crypto.subtle.verify({name:'RSA-PSS',saltLength:32},id.signing,b64(sig),aad))return fail(403,'signature');}
 catch{return fail(403,'signature');}
 if(Date.now()>=id.expires*1000)return fail(410,'key-expired');
 const obj=await env.MEDIA.get(PREFIX+f.name,{range:{offset,length:Math.min(CHUNK,f.size-offset)}});
 if(!obj)return fail(404,'object');
 const bytes=await obj.arrayBuffer();
 if(bytes.byteLength!==Math.min(CHUNK,f.size-offset))return fail(503,'length');
 const aes=await crypto.subtle.generateKey({name:'AES-GCM',length:256},true,['encrypt']);
 const raw=await crypto.subtle.exportKey('raw',aes),iv=crypto.getRandomValues(new Uint8Array(12));
 const wrapped=await crypto.subtle.encrypt({name:'RSA-OAEP'},id.encryption,raw);
 const cipher=await crypto.subtle.encrypt({name:'AES-GCM',iv,additionalData:aad},aes,bytes);
 return new Response(cipher,{headers:{'Content-Type':'application/octet-stream','Cache-Control':'private, no-store','X-Wrapped-Key':b64out(wrapped),'X-Transfer-IV':b64out(iv),'X-Artvision-Transfer-Status':'encrypted'}});
}};