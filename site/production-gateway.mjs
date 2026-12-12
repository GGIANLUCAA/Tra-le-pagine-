/* Optional serverless production adapter. Private R2 + public-repo standard
 * GitHub Actions. Disabled unless explicitly configured; never publishes media.
 * No provider keys, paid runner labels, scheduled jobs, or JavaScript-readable token storage.
 */
const PREFIX='private-studio/v2/',REPOSITORY='GGIANLUCAA/Tra-le-pagine-';
const BRANCH='feature/artvision-curated-agent-skills-20261112';
const WORKFLOW='cinematic-director-v23.yml',ISSUER='https://token.actions.githubusercontent.com';
const ID=/^[a-f0-9]{32}$/,SHA=/^[a-f0-9]{64}$/,utf8=new TextEncoder();
const FINISHED=new Set(['completed','cancelled','failed','interrupted']);
const FILES={video:['video.mp4','video/mp4'],cover:['cover.jpg','image/jpeg'],poster:['poster.jpg','image/jpeg'],kit:['kit.zip','application/zip'],project:['project.zip','application/zip'],verification:['verification.json','application/json']};
const reply=(data,status=200)=>Response.json(data,{status,headers:{'Cache-Control':'private, no-store','X-Content-Type-Options':'nosniff'}});
function fail(message,status=400){throw Object.assign(Error(message),{status});}
function text(v,max=160){if(typeof v!=='string'||!v.trim()||v.length>max||/[\x00-\x1f]/.test(v))fail('Completa il testo richiesto');return v.trim();}
const uid=()=>crypto.randomUUID().replaceAll('-','');
const hex=b=>Array.from(new Uint8Array(b),x=>x.toString(16).padStart(2,'0')).join('');
async function digest(value){return hex(await crypto.subtle.digest('SHA-256',utf8.encode(value)));}
function bytes64(value){return Uint8Array.from(atob(value.replaceAll('-','+').replaceAll('_','/')),x=>x.charCodeAt(0));}
const encoded=value=>btoa(String.fromCharCode(...value)).replaceAll('+','-').replaceAll('/','_').replaceAll('=','');
const key=path=>PREFIX+path;
async function read(env,path){const o=await env.STUDIO_STORE.get(key(path));return o?{data:await o.json(),etag:o.etag}:null;}
async function write(env,path,data,etag){return env.STUDIO_STORE.put(key(path),JSON.stringify(data),{httpMetadata:{contentType:'application/json'},onlyIf:etag?{etagMatches:etag}:{etagDoesNotMatch:'*'}});}
async function updateIndex(env,kind,row){
  for(let n=0;n<5;n++){
    const old=await read(env,'index.json'),data=old?.data||{projects:[],jobs:[]};
    data[kind]=[row,...data[kind].filter(x=>x.id!==row.id)].slice(0,100);
    if(await write(env,'index.json',data,old?.etag))return;
  }
  fail('Registro occupato. Il progetto resta conservato: ricarica lo studio.',503);
}
async function changeJob(env,id,mutate){
  for(let n=0;n<5;n++){
    const old=await read(env,'jobs/'+id+'.json');if(!old)fail('Produzione non trovata',404);
    const next=await mutate(structuredClone(old.data));if(!next)return old.data;
    next.updated=Date.now()/1000;
    if(await write(env,'jobs/'+id+'.json',next,old.etag)){await updateIndex(env,'jobs',next);return next;}
  }
  fail('Produzione aggiornata altrove. Ricarica lo studio.',409);
}
async function seal(env,data){
  const k=await crypto.subtle.importKey('raw',await crypto.subtle.digest('SHA-256',utf8.encode(env.STUDIO_SESSION_SECRET)),{name:'AES-GCM'},false,['encrypt']);
  const iv=crypto.getRandomValues(new Uint8Array(12)),body=await crypto.subtle.encrypt({name:'AES-GCM',iv},k,utf8.encode(JSON.stringify(data)));
  return encoded(iv)+'.'+encoded(new Uint8Array(body));
}
async function session(request,env){
  try{
    const value=(request.headers.get('Cookie')||'').split(';').map(x=>x.trim()).find(x=>x.startsWith('__Host-studio_session='))?.split('=')[1];
    if(!value)return null;const [a,b]=value.split('.');
    const k=await crypto.subtle.importKey('raw',await crypto.subtle.digest('SHA-256',utf8.encode(env.STUDIO_SESSION_SECRET)),{name:'AES-GCM'},false,['decrypt']);
    const data=JSON.parse(new TextDecoder().decode(await crypto.subtle.decrypt({name:'AES-GCM',iv:bytes64(a)},k,bytes64(b))));
    return data.exp>Date.now()&&data.login==='ggianlucaa'?data:null;
  }catch{return null;}
}
async function jsonBody(request){
  const reader=request.body?.getReader();if(!reader)fail('Richiesta vuota');const chunks=[];let size=0;
  while(true){const {done,value}=await reader.read();if(done)break;size+=value.byteLength;if(size>131072){await reader.cancel();fail('Richiesta troppo grande',413);}chunks.push(value);}
  const data=new Uint8Array(size);let offset=0;for(const b of chunks){data.set(b,offset);offset+=b.length;}
  try{return JSON.parse(new TextDecoder().decode(data));}catch{fail('Dati non validi');}
}
async function github(path,token,options={}){
  return fetch('https://api.github.com'+path,{...options,redirect:'manual',headers:{Accept:'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','User-Agent':'ArtVision-private-studio',Authorization:'Bearer '+token,'Content-Type':'application/json'}});
}
export function validateRunnerClaims(c,env){
  const now=Date.now()/1000;
  if(c.iss!==ISSUER||c.aud!==env.STUDIO_PUBLIC_ORIGIN+'/studio-production'||!Number.isFinite(c.exp)||c.exp<=now||!Number.isFinite(c.nbf)||c.nbf>now+60||!Number.isFinite(c.iat)||c.iat>now+60||c.iat<now-3600||c.exp-c.iat>3600||c.repository!==REPOSITORY||c.repository_visibility!=='public'||c.ref!=='refs/heads/'+BRANCH||c.event_name!=='workflow_dispatch'||c.actor?.toLowerCase()!=='ggianlucaa'||c.workflow_ref!==REPOSITORY+'/.github/workflows/'+WORKFLOW+'@refs/heads/'+BRANCH||c.sha!==env.STUDIO_CODE_SHA||c.workflow_sha!==env.STUDIO_CODE_SHA||!/^\d+$/.test(String(c.run_id))||!/^\d+$/.test(String(c.run_attempt)))fail('Identità del runner non autorizzata',403);
  return c;
}
let jwksCache;
async function runner(request,env){
  const raw=(request.headers.get('Authorization')||'').replace(/^Bearer /,'');if(raw.length>16000)fail('Identità non valida',403);
  try{
    const parts=raw.split('.');if(parts.length!==3)fail('Identità non valida',403);
    const header=JSON.parse(new TextDecoder().decode(bytes64(parts[0])));if(header.alg!=='RS256'||typeof header.kid!=='string')fail('Identità non valida',403);
    if(!jwksCache||jwksCache.expires<Date.now()){
      const r=await fetch(ISSUER+'/.well-known/jwks',{redirect:'manual'});if(!r.ok)fail('Verifica del runner temporaneamente indisponibile',503);
      jwksCache={keys:(await r.json()).keys,expires:Date.now()+300000};
    }
    const jwk=jwksCache.keys.find(k=>k.kid===header.kid&&k.kty==='RSA');if(!jwk)fail('Identità non valida',403);
    const k=await crypto.subtle.importKey('jwk',jwk,{name:'RSASSA-PKCS1-v1_5',hash:'SHA-256'},false,['verify']);
    if(!await crypto.subtle.verify('RSASSA-PKCS1-v1_5',k,bytes64(parts[2]),utf8.encode(parts[0]+'.'+parts[1])))fail('Identità non valida',403);
    return validateRunnerClaims(JSON.parse(new TextDecoder().decode(bytes64(parts[1]))),env);
  }catch(e){if(e.status)throw e;fail('Identità non valida',403);}
}
async function media(env,path,request,filename,type){
  const range=request.headers.get('Range');if(range&&!/^bytes=\d+-\d*$/.test(range))return reply({error:'Intervallo non valido'},416);
  if(range){const m=range.match(/^bytes=(\d+)-(\d*)$/),head=await env.STUDIO_STORE.head(key(path));if(!head)fail('File non disponibile',404);if(Number(m[1])>=head.size||(m[2]&&Number(m[2])<Number(m[1])))return new Response(null,{status:416,headers:{'Content-Range':'bytes */'+head.size,'Cache-Control':'no-store'}});}
  const object=await env.STUDIO_STORE.get(key(path),range?{range:request.headers}:undefined);if(!object)fail('File non disponibile',404);
  const headers=new Headers({'Content-Type':type||object.httpMetadata?.contentType||'application/octet-stream','Cache-Control':'private, no-store','Accept-Ranges':'bytes','X-Content-Type-Options':'nosniff'});
  if(filename)headers.set('Content-Disposition','attachment; filename="'+filename+'"');
  const r=object.range;
  if(range&&r){headers.set('Content-Range',`bytes ${r.offset}-${r.offset+r.length-1}/${object.size}`);headers.set('Content-Length',String(r.length));}
  else headers.set('Content-Length',String(object.size));
  return new Response(request.method==='HEAD'?null:object.body,{status:range&&r?206:200,headers});
}
async function project(env,id){if(!ID.test(id))fail('Progetto non valido');const p=await read(env,'projects/'+id+'.json');if(!p)fail('Progetto non trovato',404);return p;}
function projectView(p){
  const works=new Map(p.recipe.assets.map(a=>[a.id,a]));let start=0;
  const shots=p.recipe.shots.map((s,index)=>{const a=works.get(s.asset_id),row={index,title:a.title,purpose:s.purpose,start,seconds:s.frames/30,image:'/api/projects/'+p.id+'/shots/'+index};start+=row.seconds;return row;});
  return {id:p.id,title:p.title,artist:p.artist,template:p.template,created:p.created,seconds:Math.round(start*100)/100,works:works.size,shots,source_review:p.template==='upload'?'declared_by_user':'documented_sources',export:'/api/projects/'+p.id+'/export',export_label:'Esporta ricetta e riferimenti (JSON)'};
}
function sourceRecord(e){if(!e||typeof e.file!=='string'||!(/^[\w .-]{1,180}$/).test(e.file)||!SHA.test(e.sha256))fail('Riferimento sorgente non valido');return {file:e.file,sha256:e.sha256};}
async function createProject(env,input){
  const catalog=(await read(env,'catalog.json'))?.data;if(!catalog)fail('Materiali non ancora collegati',503);
  const id=uid(),title=text(input.title,100);let recipe,files,template;
  if(input.template!=='upload'){
    const t=catalog.templates.find(t=>t.id===input.template);if(!t)fail('Percorso non disponibile');
    recipe=structuredClone(t.recipe);files=t.files;template=t.id;
    const options=recipe.editorial_plan?.narrative_design?.visual_options;
    const sequences=[recipe.shots,...(options?[options.map(o=>o.shot)]:[])];
    for(const shots of sequences)for(const i of [0,shots.length-1])Object.assign(shots[i],{text_style:'none',caption:'',subtitle:'',safe_title:{title,artist:recipe.artist,start_s:i===0?0:Math.max(0,shots[i].frames/30-4.5)}});
    recipe.safe_bookend={title,artist:recipe.artist};
  }else{
    const artist=text(input.artist,100),rows=input.images,music=catalog.templates.find(t=>t.id===input.music);
    if(!Array.isArray(rows)||rows.length<1||rows.length>24||!music)fail('Scegli immagini e musica disponibili');
    recipe={schema:'artist-portrait-v1',format:'artist_portrait',artist,narrated:false,assets:[],music:{...music.recipe.music,file:'music.mp3',excerpt_start_s:0,fade_in_s:.4,fade_out_s:1},safe_bookend:{title,artist}};files=[];const beats=[],options=[];let total=0,bytes=0;
    for(let i=0;i<rows.length;i++){
      const row=rows[i],upload=await read(env,'uploads/'+text(row.upload,32)+'.json');if(!upload||!ID.test(row.upload))fail('Immagine non trovata');
      const u=upload.data,seconds=Number(row.seconds),name=text(row.title,150),purpose=text(row.purpose||'Mostrare '+name,400),url=text(row.source,1500);
      if(!url.startsWith('https://')||!['CC0','PUBLIC DOMAIN','CC BY 4.0'].includes(row.license))fail('Indica fonte HTTPS e licenza');
      if(!Number.isFinite(seconds)||seconds<2||seconds>20)fail('Durata immagine: da 2 a 20 secondi');
      const aid='work_'+String(i).padStart(2,'0'),file=aid+(u.type==='image/png'?'.png':'.jpg'),frames=Math.round(seconds*30);total+=frames;bytes+=u.size;
      const shot={asset_id:aid,frames,crop:[0,0,1,1],purpose,layout:'whole_artwork',text_style:'none',caption:''};
      if(i===0||i===rows.length-1)shot.safe_title={title,artist,start_s:0};
      recipe.assets.push({id:aid,file,sha256:u.sha256,creator:artist,role:'artwork',title:name,source_url:url,license:row.license,source_review:'declared_by_user'});files.push({file,sha256:u.sha256});
      beats.push({id:aid,roles:[...(i===0?['opening']:[]),...(i===rows.length-1?['ending']:[])],meaning:purpose,emotion:text(input.direction||'Osservazione attenta delle opere',600),transition_reason:purpose,visual_needs:[aid]});
      options.push({id:aid,beat_id:aid,covers:[aid],visible_evidence:name,selection_reason:purpose,priority:'essential',shot});
    }
    if(total<=225||total>2700||bytes>128*1024*1024)fail('Scegli un film oltre 7,5 e fino a 90 secondi, entro 128 MiB di immagini');
    const intent={viewer_promise:title,opening:options[0].selection_reason,development:text(input.direction||'Seguire le opere nell’ordine scelto',600),ending:options.at(-1).selection_reason,style:'Opera intera, composizione stabile, tempi scelti dall’utente'};
    recipe.editorial_plan={narrative_design:{direction_mode:'adaptive-v1',audio_mode:'music',emotional_intent:intent,story_beats:beats,visual_options:options,image_count_reason:'Tutte le opere selezionate dall’utente',pace_reason:'Tempi scelti dall’utente'}};recipe.shots=options.map(o=>o.shot);
    files.push(sourceRecord(recipe.music));template='upload';
  }
  recipe.id='studio_'+id.slice(0,16);files=files.map(sourceRecord);
  for(const file of files)if(!await env.STUDIO_STORE.head(key('blobs/'+file.sha256+'.bin')))fail('Materiale sorgente non disponibile',409);
  const p={id,title,artist:recipe.artist,template,created:Date.now()/1000,recipe,files};
  if(!await write(env,'projects/'+id+'.json',p))fail('Progetto già presente',409);
  await updateIndex(env,'projects',{id,title,artist:p.artist,template,created:p.created});return projectView(p);
}
async function dispatch(env,pid,nonce,token){
  if(env.STUDIO_EXECUTION_ENABLED!=='true')fail('Montaggio non ancora attivato su GitHub Actions',503);
  if(!/^[a-f0-9-]{32,40}$/i.test(nonce||''))fail('Identificativo richiesta non valido');
  const p=await project(env,pid),id=(await digest(pid+':'+nonce)).slice(0,32),old=await read(env,'jobs/'+id+'.json');if(old)return old.data;
  if(p.data.latest_job){const active=await read(env,'jobs/'+p.data.latest_job+'.json');if(active&&!FINISHED.has(active.data.status))return active.data;}
  const repo=await github('/repos/'+REPOSITORY,token);if(!repo.ok||(await repo.json()).visibility!=='public')fail('Il runner gratuito richiede il repository pubblico verificato',403);
  const branch=await github('/repos/'+REPOSITORY+'/commits/'+encodeURIComponent(BRANCH),token);if(!branch.ok||(await branch.json()).sha!==env.STUDIO_CODE_SHA)fail('Il ramo è cambiato: occorre verificare la versione collegata prima del render',409);
  const now=Date.now()/1000,job={id,project:pid,title:p.data.title,artist:p.data.artist,status:'dispatching',phase:'queue',completed:0,total:p.data.recipe.shots.length,created:now,updated:now,message:'Invio del progetto al runner GitHub',events:[]};
  if(!await write(env,'jobs/'+id+'.json',job))return (await read(env,'jobs/'+id+'.json')).data;
  if(!await write(env,'projects/'+pid+'.json',{...p.data,latest_job:id},p.etag)){
    await changeJob(env,id,j=>({...j,status:'cancelled',message:'Un’altra richiesta ha già avviato il progetto'}));
    const latest=await project(env,pid);if(latest.data.latest_job)return (await read(env,'jobs/'+latest.data.latest_job+'.json')).data;
    fail('Progetto aggiornato altrove. Riprova.',409);
  }
  await updateIndex(env,'jobs',job);
  let reserved=false;
  const day='budgets/'+new Date().toISOString().slice(0,10)+'.json';
  for(let n=0;n<5;n++){
    const oldBudget=await read(env,day),ids=oldBudget?.data.ids||[];
    if(ids.includes(id)){reserved=true;break;}
    if(ids.length>=5)break;
    if(await write(env,day,{ids:[...ids,id]},oldBudget?.etag)){reserved=true;break;}
  }
  if(!reserved)return changeJob(env,id,j=>({...j,status:'failed',message:'Raggiunto il limite prudente di cinque avvii al giorno, oppure registro occupato. Nessun invio a GitHub.'}));
  let state='dispatch_unknown',message='Conferma di GitHub non disponibile. Nessun nuovo invio automatico.';
  try{
    const r=await github('/repos/'+REPOSITORY+'/actions/workflows/'+WORKFLOW+'/dispatches',token,{method:'POST',body:JSON.stringify({ref:BRANCH,inputs:{brief_path:'studio-job:'+id}})});
    if(r.status===204){state='queued';message='Richiesta accettata da GitHub. In attesa del runner.';}
    else if(r.status>=400&&r.status<500){state='failed';message='GitHub ha rifiutato l’avvio (HTTP '+r.status+'). Verifica accesso e workflow.';}
  }catch{}
  return changeJob(env,id,j=>j.run_id?null:{...j,status:state,message});
}
async function refreshRun(env,id,token){
  let row=(await read(env,'jobs/'+id+'.json'))?.data;if(!row)fail('Produzione non trovata',404);
  if(FINISHED.has(row.status)||Date.now()/1000-(row.checked||0)<15)return row;
  try{
    const r=await github('/repos/'+REPOSITORY+'/actions/workflows/'+WORKFLOW+'/runs?branch='+encodeURIComponent(BRANCH)+'&event=workflow_dispatch&per_page=30',token);
    if(!r.ok)return row;const runs=(await r.json()).workflow_runs||[],run=runs.find(r=>r.display_title==='Studio studio-job:'+id&&r.head_sha===env.STUDIO_CODE_SHA);
    row=await changeJob(env,id,j=>{
      j.checked=Date.now()/1000;
      if(run){j.run_url=run.html_url;if(run.status==='completed'&&!FINISHED.has(j.status)){j.status=j.status==='cancelling'||run.conclusion==='cancelled'?'cancelled':'failed';j.message='Il runner è terminato senza una consegna verificata. Puoi controllare la run e riprendere.';}}
      else if(!j.run_id&&Date.now()/1000-j.created>1800){j.status='interrupted';j.message='Nessun runner osservato entro 30 minuti. Verifica GitHub prima di riprendere.';}
      return j;
    });
  }catch{}
  return row;
}
async function runnerRoute(request,env,id,action){
  const c=await runner(request,env);let job=(await read(env,'jobs/'+id+'.json'))?.data;if(!job)fail('Produzione non trovata',404);
  if(job.created<Date.now()/1000-3600)fail('La richiesta di produzione è scaduta',410);
  if(action==='claim'&&request.method==='POST'){
    if(job.run_id&&(job.run_id!==String(c.run_id)||job.run_attempt!==String(c.run_attempt)))fail('Produzione già assegnata a un altro runner',409);
    // Bind the signed run identity to the exact dispatched studio input. A
    // valid OIDC token for another studio job is not enough to claim this one.
    const response=await fetch('https://api.github.com/repos/'+REPOSITORY+'/actions/runs/'+c.run_id,{redirect:'manual',headers:{Accept:'application/vnd.github+json','User-Agent':'ArtVision-private-studio'}});
    if(!response.ok)fail('Impossibile verificare la run GitHub',503);
    const run=await response.json();
    if(String(run.id)!==String(c.run_id)||String(run.run_attempt)!==String(c.run_attempt)||run.display_title!=='Studio studio-job:'+id||run.head_sha!==env.STUDIO_CODE_SHA||run.head_branch!==BRANCH||run.event!=='workflow_dispatch'||run.path!=='.github/workflows/'+WORKFLOW)fail('La run non corrisponde a questo progetto',403);
    job=await changeJob(env,id,j=>{
      if(FINISHED.has(j.status)||j.status==='cancelling')fail('Produzione non avviabile',409);
      if(j.run_id&&(j.run_id!==String(c.run_id)||j.run_attempt!==String(c.run_attempt)))fail('Produzione già presa in carico da un altro runner',409);
      return {...j,run_id:String(c.run_id),run_attempt:String(c.run_attempt),status:'running',phase:'prepare',message:'Runner GitHub avviato; verifica dei materiali'};
    });
    const p=(await project(env,job.project)).data;return reply({job,project:{id:p.id,title:p.title,artist:p.artist,template:p.template,recipe:p.recipe,files:p.files.map((f,index)=>({...f,url:'/api/runner/'+id+'/assets/'+index}))}});
  }
  if(job.run_id!==String(c.run_id)||job.run_attempt!==String(c.run_attempt))fail('Runner non assegnato alla produzione',403);
  if(action==='state'&&request.method==='GET')return reply({status:job.status});
  if(action.startsWith('assets/')&&request.method==='GET'){
    if(job.status!=='running')fail('Produzione non attiva',409);const p=(await project(env,job.project)).data,index=Number(action.slice(7)),f=p.files[index];if(!Number.isInteger(index)||!f)fail('Sorgente non trovata',404);return media(env,'blobs/'+f.sha256+'.bin',request,null,'application/octet-stream');
  }
  if(action==='event'&&request.method==='POST'){
    const e=await jsonBody(request);return reply(await changeJob(env,id,j=>{
      if(FINISHED.has(j.status))return null;if(j.status==='cancelling'){j.status='cancelled';j.message='Montaggio annullato; progetto e originali conservati';return j;}
      if(!['prepare','render','verify'].includes(e.phase)||!Number.isInteger(e.completed)||e.completed<j.completed||e.completed>j.total)fail('Avanzamento non valido');
      j.phase=e.phase;j.completed=e.completed;j.message=text(e.message,250);j.events=[...j.events,{time:Date.now()/1000,phase:j.phase,message:j.message}].slice(-60);return j;
    }));
  }
  if(action.startsWith('files/')&&request.method==='PUT'){
    if(job.status!=='running')fail('Produzione non attiva',409);const kind=action.slice(6),sha=request.headers.get('X-Studio-SHA256'),length=Number(request.headers.get('Content-Length'));
    if(!FILES[kind]||!SHA.test(sha||'')||!Number.isSafeInteger(length)||length<1||length>256*1024*1024)fail('Consegna non valida');
    const put=await env.STUDIO_STORE.put(key('results/'+id+'/'+kind+'.bin'),request.body,{sha256:sha,onlyIf:{etagDoesNotMatch:'*'},httpMetadata:{contentType:FILES[kind][1]},customMetadata:{sha256:sha,bytes:String(length)}});
    if(!put){const head=await env.STUDIO_STORE.head(key('results/'+id+'/'+kind+'.bin'));if(head?.customMetadata?.sha256!==sha||head.size!==length)fail('Un file diverso è già conservato',409);}
    return reply({ok:true});
  }
  if(action==='finish'&&request.method==='POST'){
    const body=await jsonBody(request);if(body.failed)return reply(await changeJob(env,id,j=>FINISHED.has(j.status)?null:{...j,status:j.status==='cancelling'?'cancelled':'failed',message:'Il runner non ha completato una consegna verificata. Controlla il dettaglio della run GitHub.'}));
    const proof=body.verification;
    if(!proof||proof.full_decode!==true||proof.zip_crc!==true||proof.paid_api_calls!==0||proof.published!==false||proof.artistic_approval!==false)fail('Mancano le verifiche tecniche della consegna');
    const required=['video','cover','poster','kit','project','verification'];
    for(const kind of required){const head=await env.STUDIO_STORE.head(key('results/'+id+'/'+kind+'.bin')),f=body.files?.[kind];if(!head||!f||head.customMetadata?.sha256!==f.sha256||head.size!==f.bytes)fail('Consegna incompleta o diversa dai file verificati',409);}
    if(body.files.video.sha256!==proof.sha256)fail('Il video non corrisponde al QA',409);
    return reply(await changeJob(env,id,j=>{
      if(j.status==='completed')return null;if(j.status!=='running')fail('Produzione non attiva',409);
      return {...j,status:'completed',phase:'complete',completed:j.total,message:'Video e ZIP verificati. Pronti per la visione privata.',files:Object.fromEntries(required.map(k=>[k,'/api/jobs/'+id+'/files/'+k])),verification:proof};
    }));
  }
  fail('Operazione del runner non disponibile',405);
}
export async function handleStudio(request,env){
  try{
    if(!env.STUDIO_STORE||typeof env.STUDIO_SESSION_SECRET!=='string'||env.STUDIO_SESSION_SECRET.length<32||!/^https:\/\/[^/]+$/.test(env.STUDIO_PUBLIC_ORIGIN||'')||!/^([a-f0-9]{40})$/.test(env.STUDIO_CODE_SHA||''))return reply({error:'Collegamento privato non ancora configurato'},503);
    const url=new URL(request.url),path=url.pathname;
    const staticFiles={'/studio':'studio.html','/studio/':'studio.html','/studio.css':'studio.css','/studio.js':'studio.js'};
    if(staticFiles[path]&&['GET','HEAD'].includes(request.method))return media(env,'ui/'+staticFiles[path]+'.bin',request,null,path.endsWith('.css')?'text/css':path.endsWith('.js')?'text/javascript':'text/html; charset=utf-8');
    const r=path.match(/^\/api\/runner\/([a-f0-9]{32})\/(claim|state|event|assets\/\d+|files\/[a-z]+|finish)$/);
    if(r)return await runnerRoute(request,env,r[1],r[2]);
    if(!['GET','HEAD','POST','PUT'].includes(request.method))fail('Operazione non disponibile',405);
    if(['POST','PUT'].includes(request.method)&&request.headers.get('Origin')!==env.STUDIO_PUBLIC_ORIGIN)fail('Origine non autorizzata',403);
    const owner=await session(request,env);
    if(path==='/api/session'&&request.method==='GET')return reply({authenticated:!!owner,password_required:true,login_kind:'github-token'});
    if(path==='/api/login'&&request.method==='POST'){
      const body=await jsonBody(request),token=text(body.password,255),r=await github('/user',token);if(!r.ok)fail('Accesso GitHub non riuscito',401);
      const user=await r.json();if(user.login?.toLowerCase()!=='ggianlucaa')fail('Questo studio è riservato al proprietario',403);
      const value=await seal(env,{login:'ggianlucaa',token,exp:Date.now()+8*3600000});
      return new Response('{"ok":true}',{headers:{'Content-Type':'application/json','Cache-Control':'no-store','Set-Cookie':'__Host-studio_session='+value+'; Path=/; Secure; HttpOnly; SameSite=Strict; Max-Age=28800'}});
    }
    if(!owner)fail('Accedi al tuo studio',401);
    if(path==='/api/studio'&&request.method==='GET'){
      const index=(await read(env,'index.json'))?.data||{projects:[],jobs:[]},catalog=(await read(env,'catalog.json'))?.data||{templates:[]};
      const templates=catalog.templates.map(t=>({id:t.id,name:t.name,subtitle:t.subtitle,available:true,works:t.recipe.assets.length,seconds:t.recipe.shots.reduce((n,s)=>n+s.frames/30,0),cover:'/api/templates/'+t.id+'/cover',hero:'/api/templates/'+t.id+'/hero',hero_title:t.hero_title,hero_date:t.hero_date}));
      const library=index.jobs.filter(j=>j.status==='completed').map(j=>({id:j.id,title:j.title,subtitle:j.artist,video:j.files.video,cover:j.files.cover,kit:j.files.kit,kind:'production'}));
      for(const t of catalog.templates)if(t.archived_video)library.push({id:'template-'+t.id,title:t.name,subtitle:t.subtitle,video:'/api/templates/'+t.id+'/video',cover:'/api/templates/'+t.id+'/cover',kit:'/api/templates/'+t.id+'/kit',kind:'archive'});
      return reply({...index,templates,library,engine_ready:env.STUDIO_EXECUTION_ENABLED==='true'&&templates.length>0,paid_api_calls:0,transport:'r2-actions'});
    }
    if(path==='/api/uploads'&&request.method==='PUT'){
      const type=request.headers.get('Content-Type'),size=Number(request.headers.get('Content-Length')),sha=request.headers.get('X-Studio-SHA256');
      if(!['image/jpeg','image/png'].includes(type)||!Number.isSafeInteger(size)||size<1||size>30*1024*1024||!SHA.test(sha||''))fail('Usa JPG/PNG entro 30 MiB per immagine');
      const id=uid(),exists=await env.STUDIO_STORE.head(key('blobs/'+sha+'.bin'));
      if(!exists)await env.STUDIO_STORE.put(key('blobs/'+sha+'.bin'),request.body,{sha256:sha,httpMetadata:{contentType:type}});
      await write(env,'uploads/'+id+'.json',{id,type,size,sha256:sha});return reply({id},201);
    }
    if(path==='/api/projects'&&request.method==='POST')return reply(await createProject(env,await jsonBody(request)),201);
    const t=path.match(/^\/api\/templates\/([a-z]+)\/(cover|hero|video|kit)$/);
    if(t&&['GET','HEAD'].includes(request.method))return media(env,'templates/'+t[1]+'/'+t[2]+'.bin',request,t[2]==='kit'?'kit.zip':null,t[2]==='video'?'video/mp4':t[2]==='kit'?'application/zip':'image/jpeg');
    const p=path.match(/^\/api\/projects\/([a-f0-9]{32})(?:\/(render|export)|\/shots\/(\d+))?$/);
    if(p){
      const record=(await project(env,p[1])).data;
      if(p[2]==='render'&&request.method==='POST')return reply(await dispatch(env,p[1],(await jsonBody(request)).request_id,owner.token),202);
      if(p[2]==='export'&&request.method==='GET'){
        if(record.latest_job){const job=(await read(env,'jobs/'+record.latest_job+'.json'))?.data;if(job?.status==='completed')return media(env,'results/'+job.id+'/project.bin',request,'project.zip','application/zip');}
        return reply({recipe:record.recipe,sources:record.files,note:'Gli originali restano privati nello studio; ZIP completo disponibile dopo il montaggio.'});
      }
      if(p[3]!==undefined&&['GET','HEAD'].includes(request.method)){
        const shot=record.recipe.shots[Number(p[3])];if(!shot)fail('Inquadratura non trovata',404);
        if(record.template!=='upload')return media(env,'templates/'+record.template+'/shot_'+p[3]+'.bin',request,null,'image/jpeg');
        const asset=record.recipe.assets.find(a=>a.id===shot.asset_id);return media(env,'blobs/'+asset.sha256+'.bin',request,null,asset.file.endsWith('.png')?'image/png':'image/jpeg');
      }
      if(!p[2]&&request.method==='GET')return reply(projectView(record));
    }
    const j=path.match(/^\/api\/jobs\/([a-f0-9]{32})(?:\/(cancel)|\/files\/(video|cover|poster|kit|project|verification))?$/);
    if(j){
      if(j[2]&&request.method==='POST')return reply(await changeJob(env,j[1],row=>FINISHED.has(row.status)?null:{...row,status:'cancelling',message:'Annullamento richiesto; il runner termina al prossimo controllo'}));
      if(j[3]&&['GET','HEAD'].includes(request.method)){const row=(await read(env,'jobs/'+j[1]+'.json'))?.data;if(row?.status!=='completed')fail('File non ancora pronto',404);return media(env,'results/'+j[1]+'/'+j[3]+'.bin',request,['video','cover'].includes(j[3])?null:FILES[j[3]][0],FILES[j[3]][1]);}
      if(request.method==='GET')return reply(await refreshRun(env,j[1],owner.token));
    }
    return reply({error:'Pagina non trovata'},404);
  }catch(e){return reply({error:e.status?e.message:'Operazione non riuscita. Il progetto resta conservato.'},e.status||500);}
}
