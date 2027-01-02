import assert from 'node:assert/strict';
import worker from '../integrations/video_library_laboratorio/workspace-base.mjs';

// Tests never write to R2 or use owner files.
const spill='ARTVISION_LEON_SPILLIAERT_V1_1_FULLHD.mp4';
const pending='ARTVISION_KHNOPFF_V361_ANDROID.mp4';
const keys=['PUBLIC.mp4','HIDDEN.mp4','DELETED.mp4','UNREGISTERED.mp4',spill,pending];
const objects=keys.map(key=>({key,size:8,uploaded:new Date('2026-11-22T00:00:00Z')}));
const info={
 'PUBLIC.mp4':{duration:30,width:720,height:1280},
 'HIDDEN.mp4':{duration:5},'DELETED.mp4':{duration:12},
 [spill]:{duration:72.7},[pending]:{duration:48.7}
};
const manage={'HIDDEN.mp4':{hidden:true}};
const deleted={'DELETED.mp4':{reason:'owner-deleted'}};
const records={'catalog/info.json':info,'catalog/manage.json':manage,'catalog/deleted.json':deleted};
const mediaBytes=new Uint8Array([1,2,3,4,5,6,7,8]);
const makeEnv=(overrides={})=>({VIDEOS:{
 get:async key=>key in records?{json:async()=>records[key]}:
  keys.includes(key)?{
   body:mediaBytes,size:8,httpEtag:'"fixture"',
   range:{offset:0,length:8},
   writeHttpMetadata:headers=>headers.set('content-type','video/mp4')
  }:null,
 head:async key=>keys.includes(key)?{size:8,uploaded:new Date('2026-11-22T00:00:00Z')}:null,
 list:async()=>({objects,truncated:false}),
 ...overrides
}});
const test=async (url,env=makeEnv(),headers={})=>
 worker.fetch(new Request('https://vls.example'+url,{headers}),env);

// Existing /api/files fixture must filter hidden, deleted and unregistered videos.
const normal=await test('/api/files');
assert.equal(normal.status,200);
assert.deepEqual((await normal.json()).map(x=>x.key),['PUBLIC.mp4']);
assert.equal((await test('/api/files',makeEnv({get:async()=>null}))).status,503);
assert.equal((await test('/api/files',makeEnv({get:async()=>{throw Error('R2 down')}}))).status,503);
assert.equal((await test('/api/files',makeEnv({get:async key=>({json:async()=>key==='catalog/manage.json'?[]:records[key]})}))).status,503);
assert.equal((await test('/api/files',{})).status,503);

// All guest listings must hide known private review even when an info record exists.
const catalog=await test('/api/catalog');
assert.equal(catalog.status,200);
const catalogKeys=(await catalog.json()).items.filter(x=>x.available).map(x=>x.key);
assert.deepEqual(catalogKeys,['PUBLIC.mp4']);
const metadata=await test('/api/metadata');
assert.equal(metadata.status,200);
assert.deepEqual(Object.keys(await metadata.json()),['PUBLIC.mp4']);

// Direct URL access must not bypass the catalog. No private byte may be streamed.
for(const urlPrefix of ['/media/','/download/','/watch/','/info/','/download-info/']){
 for(const key of keys.slice(1)){
  const r=await test(urlPrefix+encodeURIComponent(key));
  assert.equal(r.status,404,urlPrefix+key+' status '+r.status);
 }
 const publicVideo=await test(urlPrefix+'PUBLIC.mp4');
 assert.ok([200,206].includes(publicVideo.status),urlPrefix+publicVideo.status);
}
assert.equal((await test('/cover/'+spill.replace(/\.mp4$/,''))).status,404);
assert.equal((await test('/cover/'+pending.replace(/\.mp4$/,''))).status,404);

const partial=await test('/media/PUBLIC.mp4',makeEnv(),{Range:'bytes=0-7'});
assert.equal(partial.status,206);
assert.equal(partial.headers.get('content-range'),'bytes 0-7/8');
assert.deepEqual([...new Uint8Array(await partial.arrayBuffer())],[...mediaBytes]);

// Missing/corrupt manifests always fail closed; never leak an unregistered MP4.
for(const path of ['/api/files','/api/catalog','/api/metadata','/media/PUBLIC.mp4','/download/PUBLIC.mp4']){
 const bad=await test(path,makeEnv({get:async()=>null}));
 assert.equal(bad.status,503,path);
}
console.log('PASS VLS guest catalog, direct media, download, watch and Range privacy');

 
// Owner-only playback regression: freshly imported MP4 has no public info yet.
const ownerKey='test-owner-token-not-a-real-secret-1234567890';
const digest=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(ownerKey))),x=>x.toString(16).padStart(2,'0')).join('');
const ownerEnv={...makeEnv(),ADMIN_KEY_SHA256:digest};
const session=(headers={},method='POST')=>worker.fetch(new Request('https://vls.example/api/owner-playback-session',{method,headers}),ownerEnv);
assert.equal((await session()).status,401);
assert.equal((await session({Authorization:'Bearer '+ownerKey,Origin:'https://other.example'})).status,403);
const issued=await session({Authorization:'Bearer '+ownerKey,Origin:'https://vls.example'});
assert.equal(issued.status,200);
const setCookie=issued.headers.get('set-cookie');
assert.match(setCookie,/HttpOnly/);assert.match(setCookie,/Secure/);assert.match(setCookie,/SameSite=Strict/);
assert(!setCookie.includes(ownerKey));
const cookie=setCookie.split(';')[0];
const privateRange=await test('/media/UNREGISTERED.mp4',ownerEnv,{Cookie:cookie,Range:'bytes=0-7'});
assert.equal(privateRange.status,206);
assert.equal(privateRange.headers.get('cache-control'),'private, no-store');
assert.equal(privateRange.headers.get('content-range'),'bytes 0-7/8');
assert.deepEqual([...new Uint8Array(await privateRange.arrayBuffer())],[...mediaBytes]);
assert.equal((await test('/download/UNREGISTERED.mp4',ownerEnv,{Cookie:cookie,Range:'bytes=0-7'})).status,206);
assert.equal((await test('/media/UNREGISTERED.mp4',ownerEnv)).status,404);
const forged=cookie.slice(0,-1)+(cookie.endsWith('a')?'b':'a');
assert.equal((await test('/media/UNREGISTERED.mp4',ownerEnv,{Cookie:forged})).status,404);
for(const k of ['HIDDEN.mp4','DELETED.mp4',spill,pending])assert.equal((await test('/media/'+k,ownerEnv,{Cookie:cookie})).status,404,k);
const expired='__Host-vls-owner-play='+String(Date.now()-1000)+'.'+'a'.repeat(64);
assert.equal((await test('/media/UNREGISTERED.mp4',ownerEnv,{Cookie:expired})).status,404);
assert.equal((await test('/media/UNREGISTERED.mp4',{...makeEnv({get:async()=>null}),ADMIN_KEY_SHA256:digest},{Cookie:cookie})).status,503);
const ownerCatalog=await test('/api/catalog',ownerEnv,{Authorization:'Bearer '+ownerKey});
assert((await ownerCatalog.json()).items.some(x=>x.key==='UNREGISTERED.mp4'));
const guestCatalog=await test('/api/catalog',ownerEnv,{Cookie:cookie});
assert(!(await guestCatalog.json()).items.some(x=>x.key==='UNREGISTERED.mp4'));
assert.match((await session({Origin:'https://vls.example'},'DELETE')).headers.get('set-cookie'),/Max-Age=0/);
console.log('PASS owner playback: authenticated range, no guest release, no cache, hidden/deleted/private quarantine intact');

// The Worker serves R2's HTML, which can lag behind the canonical source.
const playerPatches=[["function play(x){if(x.available===false){log('Video presente solo in ChatGPT: trasferimento non ancora disponibile');return}g.selected=x;$('#playerTitle').textContent=x.viewTitle;$('#playerInfo').textContent=dur(x.duration)+' · '+size(x.size)+' · '+x.viewCategory;$('#video').src=mediaURL(x);if(x.cover)$('#video').poster=x.cover;else $('#video').removeAttribute('poster');if(!$('#player').open)$('#player').showModal();$('#video').play().catch(()=>{});}","let vlsPlaybackExpiry=0;\nasync function vlsEnsureOwnerPlayback(){\n if(!g.admin||!g.token)return;\n if(vlsPlaybackExpiry>Date.now()+60000)return;\n const r=await fetch('/api/owner-playback-session',{method:'POST',headers:{Authorization:'Bearer '+g.token},credentials:'same-origin',cache:'no-store'});\n if(!r.ok)throw Error('Accesso player HTTP '+r.status);\n const data=await r.json();if(!data.ok||!Number.isFinite(data.expiresAt))throw Error('Sessione player non valida');vlsPlaybackExpiry=data.expiresAt;\n}\nasync function play(x){\n if(x.available===false){log('Video presente solo in ChatGPT: trasferimento non ancora disponibile');return}\n g.selected=x;const video=$('#video'),info=$('#playerInfo');\n const summary=dur(x.duration)+' · '+size(x.size)+' · '+x.viewCategory;\n $('#playerTitle').textContent=x.viewTitle;info.textContent=summary;\n video.pause();video.removeAttribute('src');if(g.admin&&g.token)video.load();\n if(x.cover)video.poster=x.cover;else video.removeAttribute('poster');\n if(!$('#player').open)$('#player').showModal();\n video.onerror=()=>{if(g.selected===x)info.textContent=summary+' · Riproduzione non riuscita. Riprova o segnala il video.'};\n try{if(g.admin&&g.token)await vlsEnsureOwnerPlayback();if(g.selected!==x||!$('#player').open)return;video.src=mediaURL(x);await video.play().catch(()=>{});}\n catch(e){if(g.selected===x)info.textContent=summary+' · '+e.message}\n}"],["$('#adminLogout').onclick=()=>{closeControlCenter();g.token='';g.admin=false;g.studio=false;g.selectionMode=false;g.selectedKeys.clear();localStorage.removeItem('vlsAdmin');$('#includeArchived').checked=false;applyStudioVisibility();load(true)};","$('#adminLogout').onclick=()=>{closeControlCenter();vlsPlaybackExpiry=0;fetch('/api/owner-playback-session',{method:'DELETE',credentials:'same-origin',cache:'no-store'}).catch(()=>{});g.token='';g.admin=false;g.studio=false;g.selectionMode=false;g.selectedKeys.clear();localStorage.removeItem('vlsAdmin');$('#includeArchived').checked=false;applyStudioVisibility();load(true)};"],["function socialActivate(index){","async function socialActivate(index){"],[" socialVideo.muted=social.muted;socialVideo.src=mediaURL(x);"," socialVideo.muted=social.muted;socialVideo.removeAttribute('src');if(g.admin&&g.token)socialVideo.load();try{if(g.admin&&g.token)await vlsEnsureOwnerPlayback()}catch(e){log(e.message);return}if(social.index!==index||!$('#socialViewer').open)return;socialVideo.src=mediaURL(x);"]];
const oldShell='<html><script>\n'+playerPatches.map(p=>p[0]).join('\n')+'\n</script></html>';
const newShell='<html><script>\n'+playerPatches.map(p=>p[1]).join('\n')+'\n</script></html>';
const rootWithShell=async html=>(await test('/',makeEnv({get:async key=>key==='site/index.html'?{size:html.length,text:async()=>html}:null}))).text();
assert.equal(await rootWithShell(oldShell),newShell);
assert.equal(await rootWithShell(newShell),newShell);
const mismatched=oldShell.replace(playerPatches[1][0],'// unknown logout implementation');
assert.equal(await rootWithShell(mismatched),mismatched);
console.log('PASS legacy R2 HTML upgrade, idempotence and unknown-shell guard');
