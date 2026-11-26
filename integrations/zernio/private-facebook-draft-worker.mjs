// One private draft transfer, no public HTTP endpoint and no schedule installed.
// Only the selected Simberg MP4 and original JPG are eligible.
const API="https://zernio.com/api/v1";
const ACCOUNT="6b07d305a87a2348c79997b8";
const PAGE="1510949542095441";
const PREFIX="facebook-staging/20261125/";
const RECEIPT=PREFIX+"zernio-simberg-draft-v1.json";
const LOCK=PREFIX+"zernio-simberg-draft-v1.lock";
const FILES=[
 {name:"02_Simberg_Facebook.mp4",mime:"video/mp4",size:22139644,sha:"571514c40f7a7c67d76634b1cd1ffefa85b7787ab1811ae7dba9084f500a7071"},
 {name:"02_Simberg_cover.jpg",mime:"image/jpeg",size:1009717,sha:"15f1b48a363f003105fdc93fa8e7d814592a4e7dafa0034729b8a53177216515"}
];
const TITLE="The Garden of Death — Hugo Simberg";
const CAPTION="Tre scheletri che si prendono cura dei fiori. Sicuramente una delle rappresentazioni della morte più particolari che abbia mai visto.\n\nHugo Simberg dipinse quest'opera nel 1896. La cosa curiosa è che, nonostante il soggetto, il quadro trasmette quasi tranquillità.\n\nA voi che sensazione lascia?\n\n🎨 The Garden of Death (1896) — Hugo Simberg | Finnish National Gallery, Helsinki.\nRiproduzione dell'opera: pubblico dominio, Wikimedia Commons (https://commons.wikimedia.org/wiki/File:Hugo_Simberg_-_The_Garden_of_Death_-_Google_Art_Project.jpg).\nFoto dell'ambiente: Daniel Naber, CC BY 4.0, adattata (https://commons.wikimedia.org/wiki/File:Museum_Barberini_Innenraum_leer.jpg ; https://creativecommons.org/licenses/by/4.0/). Scenografia editoriale, non allestimento originale del museo. Voce narrante sintetica; musica originale sintetizzata.\n\n#HugoSimberg #DarkArt #Simbolismo #StoriaDellArte #ArtVision";
const hash=async b=>Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",b)),x=>x.toString(16).padStart(2,"0")).join("");
function https(s){const u=new URL(s);if(u.protocol!=="https:"||u.username||u.password)throw Error("INVALID_MEDIA_URL");return u.href;}
async function api(env,path,method="GET",body,headers={}){
 const res=await fetch(API+path,{method,redirect:"error",headers:{Authorization:"Bearer "+env.ZERNIO_API_KEY,Accept:"application/json",...(body?{"Content-Type":"application/json"}:{}),...headers},...(body?{body:JSON.stringify(body)}:{})});
 if(!res.ok)throw Error("ZERNIO_HTTP_"+res.status+"_"+method+"_"+path.split("?")[0].replace(/[^a-z0-9/_-]/gi,""));
 return await res.json();
}
async function save(env,state,extra={}){await env.MEDIA.put(RECEIPT,JSON.stringify({state,artist:"Hugo Simberg",page:PAGE,updatedAt:new Date().toISOString(),...extra}),{httpMetadata:{contentType:"application/json"}});}
async function verified(env,f){const o=await env.MEDIA.get(PREFIX+f.name);if(!o||o.size!==f.size)throw Error("MISSING_OR_SIZE_MISMATCH");const b=await o.arrayBuffer();if(await hash(b)!==f.sha)throw Error("SHA_MISMATCH");return b;}
async function upload(env,f,bytes){const q=await api(env,"/media/presign","POST",{filename:f.name,contentType:f.mime,size:f.size});const u=https(q.uploadUrl),p=https(q.publicUrl);const r=await fetch(u,{method:"PUT",redirect:"error",headers:{"Content-Type":f.mime},body:bytes});if(!r.ok)throw Error("MEDIA_UPLOAD_HTTP_"+r.status);const check=await fetch(p,{method:"GET",redirect:"error"});if(!check.ok)throw Error("MEDIA_READBACK_HTTP_"+check.status);const b=await check.arrayBuffer();if(b.byteLength!==f.size||await hash(b)!==f.sha)throw Error("MEDIA_READBACK_SHA_MISMATCH");return p;}
function matches(p){return /hugo simberg|garden of death/i.test(String(p.content||p.message||p.title||""));}
async function run(env){
 if(!env.ZERNIO_API_KEY){await save(env,"BLOCKED_MISSING_ZERNIO_API_KEY");return;}
 if(await env.MEDIA.head(LOCK))return;
 let attempted=false;
 try{
  const q=await api(env,"/accounts/"+ACCOUNT);
  const a=q.account||q;
  if(String(a._id||a.id)!==ACCOUNT||a.platform!=="facebook"||String(a.username||a.displayName||"").trim().toLowerCase()!=="visionevideo")throw Error("ACCOUNT_MISMATCH");
  const rows=await api(env,"/posts?limit=50&accountId="+ACCOUNT);
  if(!Array.isArray(rows.posts))throw Error("ZERNIO_POST_LIST_UNVERIFIED");
  if(rows.posts.some(matches))throw Error("EXISTING_ZERNIO_POST");
  if(rows.pagination?.hasMore||rows.pagination?.total>rows.posts.length)throw Error("ZERNIO_POST_LIST_INCOMPLETE");
  const live=await api(env,"/accounts/"+ACCOUNT+"/posts?limit=25");
  if(!Array.isArray(live.posts)||live.pagination?.hasMore)throw Error("FACEBOOK_LIVE_LIST_UNVERIFIED");
  if(live.posts.some(matches))throw Error("EXISTING_FACEBOOK_POST");
  const video=await verified(env,FILES[0]),cover=await verified(env,FILES[1]);
  await save(env,"PRIVATE_FILES_VERIFIED");
  const lock=await env.MEDIA.put(LOCK,"one authorized draft attempt",{onlyIf:{etagDoesNotMatch:"*"}});
  if(!lock)return;
  attempted=true;
  const v=await upload(env,FILES[0],video),c=await upload(env,FILES[1],cover);
  await save(env,"ZERNIO_MEDIA_SHA256_VERIFIED");
  // Simberg is 118.85 seconds. Use the documented Facebook feed-video route (omit contentType); do not truncate the source.
  // Never publish or schedule automatically from this initial draft-only worker.
  const result=await api(env,"/posts","POST",{content:CAPTION,mediaItems:[{type:"video",url:v,thumbnail:c}],platforms:[{platform:"facebook",accountId:ACCOUNT,platformSpecificData:{pageId:PAGE}}],isDraft:true,publishNow:false,timezone:"Europe/Rome"},{"Idempotency-Key":"artvision-simberg-v218-facebook-draft-20261126","x-request-id":"f3fd8b0c-86f1-4cf9-bd45-80e5cd312618"});
  const id=String(result.post?._id||result.post?.id||result.existingPost?._id||result.existingPost?.id||"");
  if(!/^[a-f0-9]{24}$/i.test(id))throw Error("DRAFT_ID_UNVERIFIED");
  await save(env,"DRAFT_CREATE_ACCEPTED",{postId:id});
  const got=await api(env,"/posts/"+id);const post=got.post||got;
  if(post.status!=="draft"||!Array.isArray(post.mediaItems)||!post.mediaItems.some(x=>x.type==="video"&&x.thumbnail))throw Error("DRAFT_COVER_READBACK_UNVERIFIED");
  const thumb=post.mediaItems.find(x=>x.type==="video").thumbnail;
  const test=await fetch(https(thumb),{redirect:"error"});if(!test.ok||await hash(await test.arrayBuffer())!==FILES[1].sha)throw Error("DRAFT_COVER_SHA_UNVERIFIED");
  await save(env,"DRAFT_EXACT_COVER_CONFIRMED",{postId:id});
 }catch(e){await save(env,attempted?"HOLD_NO_RETRY":"PREFLIGHT_BLOCKED",{reason:String(e.message||"ERROR").slice(0,180)});}
}
export default{fetch(){return new Response(null,{status:404});},async scheduled(_,env){await run(env);}};