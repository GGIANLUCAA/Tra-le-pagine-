import {openrouterFreeCompletion} from './council.mjs';
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
const root='https://universal-ai-council.600led.workers.dev';
const emit=(data)=>console.log('COUNCIL_ACCEPT '+JSON.stringify(data));
const hash=s=>createHash('sha256').update(s).digest('hex');
try{
  const [app,status,history]=await Promise.all(['/app.mjs','/api/status','/api/discussions'].map(p=>fetch(root+p,{redirect:'error',cache:'no-store',signal:AbortSignal.timeout(12000)})));
  const body=await app.text(),s=await status.json();
  emit({stage:'production_readback',appHTTP:app.status,statusHTTP:status.status,historyHTTP:history.status,configured:s.configured===true,signedIn:s.signedIn===true,assetMatchesStaging:hash(body)===hash(await readFile(new URL('public/app.mjs',import.meta.url),'utf8'))});
}catch{emit({stage:'production_readback',status:'hold_network'});}
const token=process.env.COUNCIL_TEST_KEY?.trim();
if(!token){emit({stage:'openrouter',status:'missing_secret'});process.exit(0);}
const zero=v=>(typeof v==='string'&&v.trim()!==''&&Number.isFinite(Number(v))&&Number(v)===0)||(typeof v==='number'&&v===0);
const get=async path=>{
  const r=await fetch('https://openrouter.ai/api/v1'+path,{headers:{Authorization:'Bearer '+token},redirect:'error',signal:AbortSignal.timeout(12000)});
  return {http:r.status,data:await r.json().catch(()=>null)};
};
try{
  const k=await get('/key'),q=k.data?.data?.free_model_daily_requests;
  const eligibleAccount=k.http===200&&k.data?.data?.is_free_tier===true&&Number.isInteger(q?.remaining)&&q.remaining>0;
  emit({stage:'account',http:k.http,freeTier:k.data?.data?.is_free_tier===true,remaining:Number.isInteger(q?.remaining)?q.remaining:null,eligibleAccount});
  if(!eligibleAccount)process.exit(0);
  const c=await get('/models');
  if(c.http!==200||!Array.isArray(c.data?.data)){emit({stage:'catalog',status:'hold'});process.exit(0);}
  const free=c.data.data.filter(m=>m.id?.endsWith(':free')&&m.architecture?.input_modalities?.includes('text')&&m.architecture?.output_modalities?.includes('text')&&zero(m.pricing?.prompt)&&zero(m.pricing?.completion)&&Object.values(m.pricing).every(zero)).map(m=>m.id);
  emit({stage:'catalog',count:free.length,alternatives:free.filter(id=>/qwen|gpt-oss|gemma|nemotron|deepseek|muse|glm|kimi|flint/i.test(id))});
  let attempts=0;
  for(const model of (process.env.COUNCIL_RECOVERY_TEST==='1'?['nvidia/nemotron-3.5-lightning:free','nvidia/nemotron-3.5-super-vl:free','meta/muse-ember-1.1:free','google/gemma-4-26b-a4b-it:free']:['recursive/flint-v1.1:free','nvidia/nemotron-3-ultra-550b-a55b:free'])){
    if(!free.includes(model)){emit({stage:'live',model,status:'hold_catalog'});continue;}
    const start=Date.now();
    const result=await openrouterFreeCompletion(token,'Follow the user instructions. Respond with the integer only.','Calculate 83 * 17 - 49. Reply only with the integer.',AbortSignal.timeout(90000),()=>++attempts<=Math.min(q.remaining,process.env.COUNCIL_RECOVERY_TEST==='1'?4:2),model);
    const correct=/^1362[.!]?$/.test(result.text?.trim()||'');
    emit({stage:'live',model,correct,latencyMs:Date.now()-start,identity:result.reportedModel===model,zeroCost:result.costVerifiedZero===true,status:correct&&result.costVerifiedZero&&result.reportedModel===model?'pass':'hold',error:result.error??null,http:result.httpStatus??null});
    if([401,402,403,429].includes(result.httpStatus))break;
  }
}catch{emit({stage:'openrouter',status:'hold_network_or_schema'});}
