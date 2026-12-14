#!/usr/bin/env node
// Compare two actual crops using a local vision model; all decisions remain provisional.
import fs from 'node:fs/promises';
import path from 'node:path';
import {createHash} from 'node:crypto';
const [cache,report,out,limitArg='40']=process.argv.slice(2);
if(!cache||!report||!out)throw Error('cache, similarity report and private output required');
const limit=Number(limitArg);if(!Number.isInteger(limit)||limit<1||limit>200)throw Error('invalid limit');
const model=process.env.ARTVISION_MODEL||'qwen3-vl:4b';
if(!/^qwen3-vl:(2b|4b|8b)$/.test(model))throw Error('unsupported local model');
const host='http://127.0.0.1:11434';
const tags=await fetch(host+'/api/tags',{signal:AbortSignal.timeout(10000),redirect:'error'}).then(r=>{if(!r.ok)throw Error('local Ollama unavailable');return r.json()});
const installed=tags.models?.find(x=>x.name===model);if(!installed?.digest)throw Error('local model missing');
const version=createHash('sha256').update('pair-v1:'+installed.digest).digest('hex').slice(0,20);
const target=path.join(out,version);await fs.mkdir(target,{recursive:true,mode:0o700});
const doc=JSON.parse(await fs.readFile(report,'utf8'));
if(doc.schema!=='artvision-similarity-pilot-v1'||!Array.isArray(doc.pairs))throw Error('invalid report');
const prompt='Compare IMAGE A and IMAGE B, authentic details from already selected paintings. Are they the same focal subject with only changes of zoom, crop or framing, or independent worthwhile compositions? Multiple subjects in the same painting MUST stay distinct. An overlapping crop can still be independent when the focal subject or visual story changes. If uncertain choose uncertain. If same motif, choose A or B only if one is clearly better in emotion, balance, expressive detail and independent framing; otherwise choose tie. Do not rank artist fame or infer rights. Answer JSON: relation (same_motif/distinct/uncertain), preferred (A/B/tie), reason (Italian, visible evidence), confidence (integer 0-100).';
async function bytes(sha){
 if(!/^[a-f0-9]{64}$/.test(sha))throw Error('bad sha');
 const b=await fs.readFile(path.join(cache,sha+'.jpg'));
 if(createHash('sha256').update(b).digest('hex')!==sha)throw Error('image checksum mismatch');
 return b.toString('base64');
}
function validate(x){
 if(!x||!['same_motif','distinct','uncertain'].includes(x.relation)||!['A','B','tie'].includes(x.preferred)||!Number.isInteger(x.confidence)||x.confidence<0||x.confidence>100||typeof x.reason!=='string'||!x.reason.trim())throw Error('invalid pair result');
 return {relation:x.relation,preferred:x.relation==='same_motif'&&x.confidence>=85?x.preferred:'tie',reason:x.reason.slice(0,1000),confidence:x.confidence};
}
function isGlobalFailure(error) {
 const status=error?.status;
 return error?.name==='TimeoutError'||error?.name==='AbortError'||error instanceof TypeError||status===401||status===403||status===404||status===408||status===429||(Number.isInteger(status)&&status>=500);
}
let done=0,held=0,attempted=0,corrupt=0,globalHold=false;
for(const pair of doc.pairs){
 if(attempted>=limit)break;
 const [a,b]=[pair.a,pair.b].sort();if(a===b||![a,b].every(x=>typeof x==='string'&&/^[a-f0-9]{64}$/.test(x)))continue;
 const key=createHash('sha256').update(a+':'+b).digest('hex'),dest=path.join(target,key+'.json');
 let previous=null;
 try{previous=JSON.parse(await fs.readFile(dest,'utf8'))}catch(e){if(e.code!=='ENOENT'){corrupt++;continue}}
 if(previous&&(previous.state!=='retry'||previous.nextAt>Date.now()))continue;
 const attempts=(previous?.attempts||0)+1;
 attempted++;
 try{
  const images=await Promise.all([bytes(a),bytes(b)]);
  const r=await fetch(host+'/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},redirect:'error',signal:AbortSignal.timeout(300000),body:JSON.stringify({model,stream:false,think:false,format:'json',options:{temperature:0,num_predict:384},messages:[{role:'user',content:prompt,images}]})});
  if(!r.ok)throw Object.assign(Error('local model HTTP '+r.status),{status:r.status});
  const j=await r.json();const review=validate(JSON.parse(j.message.content));
  const tmp=dest+'.tmp';await fs.writeFile(tmp,JSON.stringify({a,b,state:'done',attempts,model,modelDigest:installed.digest,...review,provisional:true,globalComparisonComplete:false,curatedKeep:false,publish_enabled:false}),{mode:0o600});await fs.rename(tmp,dest);done++;
  }catch(e){
  if(isGlobalFailure(e)){console.error('global model failure:',e.status||e.name||'unknown');globalHold=true;break}
  try{const health=await fetch(host+'/api/tags',{signal:AbortSignal.timeout(10000),redirect:'error'});if(!health.ok)throw Error('offline');const current=(await health.json()).models?.find(x=>x.name===model);if(current?.digest!==installed.digest)throw Error('model changed')}catch{globalHold=true;break}
  const tmp=dest+'.tmp';await fs.writeFile(tmp,JSON.stringify({a,b,state:attempts>=3?'hold':'retry',attempts,nextAt:Date.now()+60000*2**attempts,provisional:true,globalComparisonComplete:false,curatedKeep:false,publish_enabled:false}),{mode:0o600});await fs.rename(tmp,dest);held++;
 }
}
console.log(JSON.stringify({done,held,attempted,corrupt,globalHold,globalComparisonComplete:false}));
if(globalHold||corrupt)process.exitCode=2;
