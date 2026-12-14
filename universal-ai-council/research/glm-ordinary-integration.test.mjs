import assert from 'node:assert/strict';
import test from 'node:test';
import {DatabaseSync} from 'node:sqlite';
import {readFile} from 'node:fs/promises';
import {pathToFileURL} from 'node:url';
import {resolve} from 'node:path';
const mod=await import(pathToFileURL(resolve(process.env.PATCHED_COUNCIL)));
const {Council,glmFreeCatalog,glmOrdinaryCompletion}=mod;
const id='free/glm-53-flash',oid='z-ai/glm-5.3-flash-free',bid='glm-5.3-flash-free';
const orcaFree={success:true,data:{active:true,models:[{free_alias:oid,base_model:'z-ai/glm-5.3-flash',is_free_tier:true}],free_tier:{tiers:[{min_paid_usd:0,rpm:10,rpd:50}]}}};
const orcaCatalog={success:true,data:[{id:oid,endpoint_capabilities:['chat_completions'],pricing:{request:'0.000000'}}]};
const beatFree={data:{enabled:true,min_topup_quota:0,min_topup_amount:0,models:[{id:bid},{id:'glm-5.3-flash'}]}};
const beatCatalog={data:{object:'list',data:[{id:bid,family:'free',endpoints:['openai']}]}};
const fakeToken='synthetic-key-for-fixture-only';
const signal=()=>new AbortController().signal;
const result=(model,text='Fixture answer',cost=0)=>({model,usage:{cost},choices:[{finish_reason:'stop',message:{content:text}}]});
const response=d=>Response.json(d);
const knownRoutes={
  orca:{free:'https://api.orcarouter.ai/api/free-package/public',catalog:'https://api.orcarouter.ai/v1/models',post:'https://api.orcarouter.ai/v1/chat/completions',id:oid,meta:[orcaFree,orcaCatalog]},
  beat:{free:'https://api.beatapi.io/v1/free-tier',catalog:'https://api.beatapi.io/v1/text/models',post:'https://direct.beatapi.io/v1/chat/completions',id:bid,meta:[beatFree,beatCatalog]}
};
function fixture(provider,{catalog,free,payload,postStatus=200,retryAfter}={}){
 const r=knownRoutes[provider],calls=[];
 return {calls,fetcher:async(url,o={})=>{
  calls.push({url,method:o.method,headers:o.headers,body:o.body?JSON.parse(o.body):null});
  if(url===r.free)return response(free??r.meta[0]);
  if(url===r.catalog)return response(catalog??r.meta[1]);
  assert.equal(url,r.post);assert.equal(o.method,'POST');
  if(postStatus!==200)return new Response('',{status:postStatus,headers:retryAfter?{'Retry-After':retryAfter}:{}});
  return response(payload??result(r.id));
 }};
}
const options=(provider,f,more={})=>({provider,key:fakeToken,system:'System fixture',prompt:'Domanda libera: come funziona un motore?',signal:signal(),reserve:()=>true,fetcher:f.fetcher,...more});
test('both exact current public free catalogue shapes accepted',()=>{assert.equal(glmFreeCatalog('orca',orcaFree,orcaCatalog),true);assert.equal(glmFreeCatalog('beat',beatFree,beatCatalog),true);});
test('paid, duplicated, inactive, wrong alias, no entitlement and changed pricing rejected',()=>{
 for(const bad of [
  {...orcaCatalog,data:[{...orcaCatalog.data[0],pricing:{request:'1'}}]},
  {...orcaCatalog,data:[{...orcaCatalog.data[0],pricing:{request:0,prompt:0.01}}]},
  {...orcaCatalog,data:[{...orcaCatalog.data[0],id:'z-ai/glm-5.3-flash'}]},
  {...orcaCatalog,data:[...orcaCatalog.data,...orcaCatalog.data]},
  {...orcaCatalog,data:[{...orcaCatalog.data[0],pricing:{}}]}
 ])assert.ok(!glmFreeCatalog('orca',orcaFree,bad));
 assert.ok(!glmFreeCatalog('orca',{...orcaFree,data:{...orcaFree.data,active:false}},orcaCatalog));
 assert.ok(!glmFreeCatalog('orca',{...orcaFree,data:{...orcaFree.data,free_tier:{tiers:[{min_paid_usd:5,rpm:10,rpd:50}]}}},orcaCatalog));
 assert.ok(!glmFreeCatalog('beat',{data:{...beatFree.data,min_topup_amount:5}},beatCatalog));
 assert.ok(!glmFreeCatalog('beat',beatFree,{data:{data:[{...beatCatalog.data.data[0],family:'glm'}]}}));
});
for(const p of ['orca','beat'])test(p+' passes dynamic text; credential only to exact free POST; no redirects',async()=>{
 const f=fixture(p),r=await glmOrdinaryCompletion(options(p,f));
 assert.equal(r.text,'Fixture answer');assert.equal(r.reportedModel,knownRoutes[p].id);assert.equal(r.costVerifiedZero,true);assert.equal(f.calls.length,3);
 assert.ok(f.calls.slice(0,2).every(c=>!c.headers?.Authorization));
 assert.equal(f.calls[2].headers.Authorization,'Bearer '+fakeToken);
 assert.deepEqual(f.calls[2].body.messages,[{role:'system',content:'System fixture'},{role:'user',content:'Domanda libera: come funziona un motore?'}]);
 assert.equal(f.calls[2].body.model,knownRoutes[p].id);
});
test('no free price, no key, exhausted local budget or aborted turn means no POST',async()=>{
 for(const p of ['orca','beat']){
  let f=fixture(p);assert.ok(!(await glmOrdinaryCompletion(options(p,f,{key:''}))).text);assert.equal(f.calls.length,0);
  f=fixture(p);assert.ok(!(await glmOrdinaryCompletion(options(p,f,{reserve:()=>false}))).text);assert.equal(f.calls.length,2);
  f=fixture(p,{catalog:{data:[]}});assert.ok(!(await glmOrdinaryCompletion(options(p,f))).text);assert.equal(f.calls.length,2);
  const a=new AbortController();a.abort();f=fixture(p);assert.ok(!(await glmOrdinaryCompletion(options(p,f,{signal:a.signal}))).text);assert.equal(f.calls.length,0);
 }
});
test('wrong identity, nonzero cost, missing text, truncation and 429 never produce reply or retry',async()=>{
 for(const payload of [result('paid-model'),result(oid,'answer',1),result(oid,''),{...result(oid),choices:[{finish_reason:'length',message:{content:'partial'}}]}]){
  const f=fixture('orca',{payload});assert.ok(!(await glmOrdinaryCompletion(options('orca',f))).text);assert.equal(f.calls.length,3);
 }
 const f=fixture('orca',{postStatus:429,retryAfter:'120'}),r=await glmOrdinaryCompletion(options('orca',f));
 assert.equal(r.httpStatus,429);assert.equal(r.retryAfter,'120');assert.equal(f.calls.length,3);
 const missing=fixture('orca',{payload:{model:oid,choices:[{finish_reason:'stop',message:{content:'text'}}]}});
 const a=await glmOrdinaryCompletion(options('orca',missing));assert.equal(a.text,'text');assert.equal(a.costVerifiedZero,false);
});
function harness(env={}){
 const db=new DatabaseSync(':memory:');
 const storage={sql:{exec(q,...v){const rows=db.prepare(q).all(...v);return {toArray:()=>rows};}},transactionSync(fn){db.exec('BEGIN');try{const r=fn();db.exec('COMMIT');return r;}catch(e){db.exec('ROLLBACK');throw e;}},setAlarm(){},deleteAlarm(){}};
 const h=new Council({storage},env);
 const request=(path,body)=>h.fetch(new Request('https://council.example'+path,{method:body===undefined?'GET':'POST',...(body===undefined?{}:{headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})}));
 return {db,h,request};
}
const env={COUNCIL_GLM_FREE_ENABLED:'verified',COUNCIL_GLM_PROVIDER:'orca',COUNCIL_ORCAROUTER_KEY:fakeToken,COUNCIL_OPENROUTER_KEY:fakeToken};
test('real Council catalog: disabled unless explicitly enabled and keyed, never in anonymous mode',async()=>{
 for(const e of [{},{COUNCIL_GLM_PROVIDER:'orca',COUNCIL_ORCAROUTER_KEY:fakeToken},{COUNCIL_GLM_FREE_ENABLED:'verified',COUNCIL_GLM_PROVIDER:'orca'}]){
  const h=harness(e);assert.ok(!h.h.catalog().some(m=>m.id===id));h.db.close();
 }
 for(const p of ['orca','beat']){
  const h=harness({...env,COUNCIL_GLM_PROVIDER:p,COUNCIL_BEATAPI_KEY:fakeToken});
  for(const mode of ['anonymous','api_key','all']){
   const {models}=await(await h.request('/api/models?access='+mode)).json();
   const found=models.filter(m=>m.id===id);assert.equal(found.length,mode==='anonymous'?0:1);
   if(found.length){assert.equal(found[0].accessMode,'api_key');assert.equal(found[0].selectable,true);}
  }
  h.db.close();
 }
});
test('real Council full two-round conversation, free arbitrary prompt and prior context, with simulated upstream responses',async t=>{
 const h=harness(env);t.after(()=>h.db.close());const posts=[];
 const orca=fixture('orca',{payload:result(oid,'Risposta GLM di collaudo')});
 const orIds=['recursive/flint-v1.1:free','nvidia/nemotron-3-ultra-550b-a55b:free','nvidia/nemotron-3.5-super-vl:free','meta/muse-ember-1.1:free','nvidia/nemotron-3.5-lightning:free'];
 t.mock.method(globalThis,'fetch',async(u,o={})=>{
  if(String(u).startsWith('https://api.orcarouter.ai/')){if(o.method==='POST')posts.push(JSON.parse(o.body));return orca.fetcher(String(u),o);}
  assert.ok(String(u).startsWith('https://openrouter.ai/api/v1/'),'Unexpected external destination');
  if(u.endsWith('/key'))return response({data:{is_free_tier:true,free_model_daily_requests:{remaining:40}}});
  if(u.endsWith('/models'))return response({data:orIds.map(id=>({id,architecture:{input_modalities:['text'],output_modalities:['text']},pricing:{prompt:'0',completion:'0',request:'0'}}))});
  const mid=JSON.parse(o.body).model;assert.ok(orIds.includes(mid));return response(result(mid,'Risposta OpenRouter di collaudo'));
 });
 const prompt='Proponi due idee per un giardino di piccole dimensioni.';
 const selected=[id,'openrouter/flint'];
 const start=await h.request('/api/discussions',{prompt,accessMode:'api_key',models:selected});assert.equal(start.status,202);
 const {id:discussion}=await start.json();await h.h.alarm();
 let d=await(await h.request('/api/discussions/'+discussion)).json();
 assert.equal(d.rounds[0].status,'complete');assert.equal(d.rounds[0].replies[id].text,'Risposta GLM di collaudo');assert.ok(d.rounds[0].summary);
 assert.equal(JSON.parse(posts[0].messages[1].content).domanda,prompt);
 assert.equal(h.h.modelAvailability(id,h.h.quotaSnapshot(),'api_key').selectable,false);
 // Only a local simulated database: simulate passage of cooldown; never reset real provider quota.
 h.db.prepare('UPDATE model_pauses SET retry_at=? WHERE id=?').run(Date.now()-1,'provider:binding:glm-free');
 const next=await h.request('/api/discussions/'+discussion+'/action',{action:'continue',note:'Approfondisci la seconda idea.',models:selected});assert.equal(next.status,202);await h.h.alarm();
 d=await(await h.request('/api/discussions/'+discussion)).json();
 assert.equal(d.rounds.length,2);assert.equal(d.rounds[1].status,'complete');assert.equal(posts.length,2);
 const second=JSON.parse(posts[1].messages[1].content);assert.equal(second.domanda,prompt);assert.equal(second.intervento,'Approfondisci la seconda idea.');assert.equal(second.turni.length,1);assert.ok(JSON.stringify(second.turni).includes('Risposta GLM di collaudo'));
 assert.equal(h.h.quotaSnapshot()['GLM Free'].used,2);
});
test('live module assets and unified login remain intact in staged patch',async()=>{
 const old=await readFile(process.env.BASELINE_COUNCIL,'utf8'),next=await readFile(process.env.PATCHED_COUNCIL,'utf8');
 const cut=s=>s.slice(s.indexOf('const assets = '));assert.equal(cut(old),cut(next));assert.ok(next.includes('env.VIDEO_LIBRARY.fetch'));
 const home=await mod.default.fetch(new Request('https://council.example/'),{});assert.equal(home.status,200);assert.ok((await home.text()).includes('council-glm-lab.600led.workers.dev'));
});
