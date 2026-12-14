#!/usr/bin/env node
// ArtVision NonStop: read-only local pilot, Node >=20, Ollama local only.
// Usage: node tools/artvision_nonstop_pilot.mjs /private/export /private/pilot-state [--watch]
// Requires local ollama pull qwen3-vl:4b (or ARTVISION_MODEL=qwen3-vl:8b).
// No private R2 adapter, similarity clustering, native review or gallery writes yet.
import fs from 'node:fs/promises';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {spawnSync} from 'node:child_process';
import {setTimeout as sleep} from 'node:timers/promises';
function normalize(x) {
 const fields=['emotion','composition','framing','autonomy','social'];
 if(!x||!fields.every(k=>Number.isInteger(x[k])&&x[k]>=0&&x[k]<=100)||!['keep','review','weak'].includes(x.verdict)||typeof x.description!=='string'||!x.description.trim()||typeof x.subject!=='string'||!x.subject.trim())throw Error('invalid model response');
 return {scores:Object.fromEntries(fields.map(k=>[k,x[k]])),verdict:x.verdict,description:x.description.slice(0,1000),subject:x.subject.slice(0,300),themes:Array.isArray(x.themes)?x.themes.filter(v=>typeof v==='string').slice(0,10):[],provisional:true,globalComparisonComplete:false,curatedKeep:false,rightsVerified:false,publish_enabled:false};
}
function due(previous,now) {return !previous||previous.state==='retry'&&previous.attempts<3&&previous.nextAt<=now;}
const [input,state,...args]=process.argv.slice(2);
const maxArg=args.find(x=>x.startsWith('--max-new='));
const maxNew=maxArg?Number(maxArg.slice(10)):Infinity;
if(maxArg&&(!Number.isInteger(maxNew)||maxNew<1||maxNew>1000))throw Error('invalid batch limit');
if(!input||!state)throw Error('input folder and private state folder required');
const root=await fs.realpath(input);
await fs.mkdir(state,{recursive:true,mode:0o700});
const out=await fs.realpath(state);
if(out===root||out.startsWith(root+path.sep))throw Error('state must be outside input');
// Linux advisory lock is released automatically even after a crash.
if(process.platform!=='linux')throw Error('pilot requires Linux with flock');
if(process.env.ARTVISION_FLOCK_HELD!==out){
 const run=spawnSync('flock',['-n','-E','75',path.join(out,'.worker-flock'),process.execPath,...process.argv.slice(1)],{stdio:'inherit',env:{...process.env,ARTVISION_FLOCK_HELD:out}});
 if(run.error)throw run.error;
 process.exit(run.status??1);
}
try{await fs.stat(path.join(out,'.worker-lock'));throw Error('legacy lock exists: reconcile old pilot before migration')}catch(e){if(e.code!=='ENOENT')throw e}
const model=process.env.ARTVISION_MODEL||'qwen3-vl:4b';
if(!/^qwen3-vl:(2b|4b|8b)$/.test(model))throw Error('only explicit local model tags permitted');
const host='http://127.0.0.1:11434';
const tags=await fetch(host+'/api/tags',{signal:AbortSignal.timeout(10000),redirect:'error'}).then(r=>{if(!r.ok)throw Error('local Ollama unavailable');return r.json()});
const installed=tags.models?.find(x=>x.name===model);
if(!installed?.digest)throw Error('local model not installed');
const version='av-pilot-v1-'+createHash('sha256').update(installed.digest).digest('hex').slice(0,16);
const dir=path.join(out,version);
await fs.mkdir(dir,{recursive:true,mode:0o700});
const prompt='You are a curator of crops from already selected, authentic paintings. Do not rank the artist, fame or the entire artwork. Judge this exact standalone crop: expressive emotion, harmonious composition, framing (awkward cuts vs intentional detail), visual autonomy and likely social appeal, each as integer 0-100. Do not assume unfamiliar or unsettling subjects are inferior. Describe only visible evidence in Italian. Return JSON with emotion, composition, framing, autonomy, social, verdict (keep/review/weak), description, subject, themes (array). A weak verdict is only a provisional review flag. Never claim this is unique or rights cleared; you have not compared the archive.';
async function* walk(folder){
 for(const e of await fs.readdir(folder,{withFileTypes:true})){
  const p=path.join(folder,e.name);
  if(e.isDirectory())yield* walk(p);
  else if(e.isFile()&&/\.(jpe?g|png|webp)$/i.test(e.name))yield p;
 }
}
async function load(p){try{return JSON.parse(await fs.readFile(p,'utf8'))}catch(e){if(e.code==='ENOENT')return null;throw e}}
async function save(p,x){const tmp=p+'.tmp';const f=await fs.open(tmp,'w',0o600);try{await f.writeFile(JSON.stringify(x));await f.sync()}finally{await f.close()}await fs.rename(tmp,p)}
async function vision(b){
 const resp=await fetch(host+'/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},redirect:'error',signal:AbortSignal.timeout(300000),body:JSON.stringify({model,stream:false,think:false,format:'json',options:{temperature:0,num_predict:384},messages:[{role:'user',content:prompt,images:[b.toString('base64')]}]})});
 if(!resp.ok)throw Object.assign(Error('local model HTTP '+resp.status),{status:resp.status});
 const j=await resp.json();return normalize(JSON.parse(j.message.content));
}
function isGlobalFailure(error) {
 const status=error?.status;
 return error?.name==='TimeoutError'||error?.name==='AbortError'||error instanceof TypeError||status===401||status===403||status===404||status===408||status===429||(Number.isInteger(status)&&status>=500);
}
async function cycle(){
 const count={new:0,reused:0,retry:0,skipped:0,attempted:0,corrupt:0};
 for await(const file of walk(root)){
  if(count.attempted>=maxNew)break;
  let bytes;try{const st=await fs.stat(file);if(st.size>20*1024*1024||!st.size){count.skipped++;continue}bytes=await fs.readFile(file)}catch{count.skipped++;continue}
  const sha=createHash('sha256').update(bytes).digest('hex'),dest=path.join(dir,sha+'.json');
  let prev;try{prev=await load(dest)}catch(e){count.corrupt++;continue}
  if(!due(prev,Date.now())){count.reused++;continue}
  const attempts=(prev?.attempts||0)+1;
  count.attempted++;
  try{const review=await vision(bytes);await save(dest,{sha256:sha,state:'done',attempts,model,modelDigest:installed.digest,reviewedAt:new Date().toISOString(),...review});count.new++}
  catch(e){
   // A global unavailable model is a cycle failure, not a bad picture.
   if(isGlobalFailure(e))throw Error('global model failure ('+(e.status||e.name||'unknown')+'); stop this cycle without penalizing photo');
   try{const health=await fetch(host+'/api/tags',{signal:AbortSignal.timeout(10000),redirect:'error'});if(!health.ok)throw Error('local model offline');const current=(await health.json()).models?.find(x=>x.name===model);if(current?.digest!==installed.digest)throw Error('model changed')}catch{throw Error('model unavailable or changed; stop this cycle without penalizing photo')}
   await save(dest,{sha256:sha,state:attempts>=3?'hold':'retry',attempts,nextAt:Date.now()+60000*2**attempts,error:String(e.message).slice(0,300),curatedKeep:false,publish_enabled:false});count.retry++}
 }
 console.log(JSON.stringify(count));
 if(count.corrupt)process.exitCode=2;
}
do{await cycle();if(args.includes('--watch'))await sleep(60000)}while(args.includes('--watch'))
