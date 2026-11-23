import {test} from 'node:test';
import assert from 'node:assert/strict';
import {handleStudio,validateRunnerClaims} from '../site/production-gateway.mjs';
import {PREFIX,base,environment,seed,jwt,claims,publicKey} from './studio_cloud_fixture.mjs';

async function fixture(t,{ambiguous=false}={}){
  const env=environment();await seed(env);const original=globalThis.fetch;let posts=0,lastJob;
  globalThis.fetch=async(url,options={})=>{
    const path=String(url);assert.equal(options.redirect,'manual','Workers requests must not use unsupported redirect:error');
    if(path.endsWith('/.well-known/jwks'))return Response.json({keys:[publicKey]});
    if(path.endsWith('/user'))return Response.json({login:'GGIANLUCAA'});
    if(path.endsWith('/dispatches')){const input=JSON.parse(options.body);assert.deepEqual(Object.keys(input.inputs),['brief_path']);assert.match(input.inputs.brief_path,/^studio-job:[a-f0-9]{32}$/);posts++;lastJob=input.inputs.brief_path.replace(/^studio-job:/,'');if(ambiguous)throw Error('connection lost after POST');return new Response(null,{status:204});}
    if(/\/actions\/runs\/\d+$/.test(path))return Response.json({id:12345,run_attempt:1,display_title:'Studio studio-job:'+lastJob,head_sha:env.STUDIO_CODE_SHA,head_branch:'feature/artvision-curated-agent-skills-20261112',event:'workflow_dispatch',path:'.github/workflows/cinematic-director-v23.yml'});
    if(path.includes('/commits/'))return Response.json({sha:env.STUDIO_CODE_SHA});
    if(path.includes('/runs?'))return Response.json({workflow_runs:[]});
    return Response.json({visibility:'public'});
  };
  t.after(()=>globalThis.fetch=original);
  async function request(path,body,headers={},method=body===undefined?'GET':'POST'){
    return handleStudio(new Request(base+path,{method,headers:{Origin:base,...headers},body:body===undefined?undefined:JSON.stringify(body)}),env);
  }
  const login=await request('/api/login',{password:'local-test-token'});assert.equal(login.status,200);
  const cookie=login.headers.get('Set-Cookie').split(';')[0],auth={Cookie:cookie};
  async function create(){const response=await request('/api/projects',{template:'monet',title:'A Quiet Work'},auth);assert.equal(response.status,201);return response.json();}
  async function start(p,nonce=crypto.randomUUID()){const r=await request('/api/projects/'+p.id+'/render',{request_id:nonce},auth);assert.equal(r.status,202);return r.json();}
  return {env,request,auth,cookie,create,start,posts:()=>posts};
}
test('Cloud adapter is disabled until private storage, session secret and reviewed SHA are configured',async()=>{
  assert.equal((await handleStudio(new Request(base+'/api/studio'),{})).status,503);
});
test('Private API requires owner session; cookie is encrypted and writes reject other origins',async t=>{
  const f=await fixture(t);assert.equal((await f.request('/api/studio')).status,401);assert.ok(!f.cookie.includes('local-test-token'));
  const r=await f.request('/api/studio',undefined,f.auth);assert.equal(r.status,200);assert.equal((await r.json()).transport,'r2-actions');
  assert.equal((await f.request('/api/projects',{template:'monet',title:'No'}, {...f.auth,Origin:'https://elsewhere.example'})).status,403);
});
test('Project recipe and source references are isolated from later template changes',async t=>{
  const f=await fixture(t),p=await f.create(),catalog=JSON.parse(await (await f.env.STUDIO_STORE.get(PREFIX+'catalog.json')).text());
  catalog.templates[0].recipe.artist='Changed';await f.env.STUDIO_STORE.put(PREFIX+'catalog.json',JSON.stringify(catalog));
  const r=await f.request('/api/projects/'+p.id,undefined,f.auth);assert.equal((await r.json()).artist,'Fixture Artist');
});
test('Identical and overlapping render requests dispatch once',async t=>{
  const f=await fixture(t),p=await f.create(),nonce=crypto.randomUUID(),a=await f.start(p,nonce),b=await f.start(p,nonce),c=await f.start(p);
  assert.equal(a.id,b.id);assert.equal(a.id,c.id);assert.equal(f.posts(),1);
});
test('Ambiguous GitHub POST is preserved for reconciliation without automatic retry',async t=>{
  const f=await fixture(t,{ambiguous:true}),p=await f.create(),a=await f.start(p),b=await f.start(p);assert.equal(a.status,'dispatch_unknown');assert.equal(a.id,b.id);assert.equal(f.posts(),1);
});
test('Concurrent starts for one project acquire a single dispatch',async t=>{
  const f=await fixture(t),p=await f.create();await Promise.all([f.start(p),f.start(p)]);assert.equal(f.posts(),1);
});
test('Daily reservation limits starts to five independently of client retries',async t=>{
  const f=await fixture(t);
  for(let i=0;i<6;i++){const p=await f.create(),j=await f.start(p);assert.equal(j.status,i<5?'queued':'failed');}
  assert.equal(f.posts(),5);
});
test('Runner claims require the exact repository, actor, workflow, branch, audience and reviewed SHA',()=>{
  const env=environment();assert.doesNotThrow(()=>validateRunnerClaims(claims(),env));
  for(const patch of [{actor:'other'},{workflow_sha:'b'.repeat(40)},{sha:'b'.repeat(40)},{ref:'refs/heads/main'},{aud:'https://other'},{repository_visibility:'private'},{workflow_ref:'other.yml'},{exp:0},{event_name:'pull_request'}])assert.throws(()=>validateRunnerClaims({...claims(),...patch},env));
});
test('Signed OIDC claim accepts the assigned runner and rejects another run or signature',async t=>{
  const f=await fixture(t),p=await f.create(),j=await f.start(p),token=await jwt();
  const claim=await f.request('/api/runner/'+j.id+'/claim',{}, {Authorization:'Bearer '+token});assert.equal(claim.status,200);assert.equal((await claim.json()).project.id,p.id);
  assert.equal((await f.request('/api/runner/'+j.id+'/claim',{}, {Authorization:'Bearer '+await jwt({run_id:'999'})})).status,409);
  assert.equal((await f.request('/api/runner/'+j.id+'/state',undefined,{Authorization:'Bearer '+token.slice(0,-8)+'invalid'})).status,403);
});
test('Missing files or nonpassing QA cannot create a completed delivery',async t=>{
  const f=await fixture(t),p=await f.create(),j=await f.start(p),auth={Authorization:'Bearer '+await jwt()};
  assert.equal((await f.request('/api/runner/'+j.id+'/claim',{},auth)).status,200);
  assert.equal((await f.request('/api/runner/'+j.id+'/finish',{verification:{full_decode:false}},auth)).status,400);
  assert.equal((await f.request('/api/runner/'+j.id+'/finish',{verification:{full_decode:true,zip_crc:true,paid_api_calls:0,published:false,artistic_approval:false,sha256:'a'.repeat(64)},files:{}},auth)).status,409);
  const job=await (await f.request('/api/jobs/'+j.id,undefined,f.auth)).json();assert.equal(job.status,'running');
});
test('Cancellation is acknowledged at a real runner progress boundary',async t=>{
  const f=await fixture(t),p=await f.create(),j=await f.start(p),auth={Authorization:'Bearer '+await jwt()};
  await f.request('/api/runner/'+j.id+'/claim',{},auth);await f.request('/api/jobs/'+j.id+'/cancel',{},f.auth);
  const r=await f.request('/api/runner/'+j.id+'/event',{phase:'prepare',completed:0,message:'Preparing'},auth);assert.equal((await r.json()).status,'cancelled');
});
test('Partial media uses exact byte ranges and remains unavailable to anonymous clients',async t=>{
  const f=await fixture(t),id='c'.repeat(32);await f.env.STUDIO_STORE.put(PREFIX+'jobs/'+id+'.json',JSON.stringify({id,status:'completed'}));
  await f.env.STUDIO_STORE.put(PREFIX+'results/'+id+'/video.bin',new Uint8Array([0,1,2,3,4,5]));
  assert.equal((await f.request('/api/jobs/'+id+'/files/video')).status,401);
  const r=await f.request('/api/jobs/'+id+'/files/video',undefined,{...f.auth,Range:'bytes=2-4'});assert.equal(r.status,206);assert.equal((await f.request('/api/jobs/'+id+'/files/video',undefined,{...f.auth,Range:'bytes=999-'})).status,416);assert.equal(r.headers.get('Content-Range'),'bytes 2-4/6');assert.deepEqual([...new Uint8Array(await r.arrayBuffer())],[2,3,4]);
});

test('Runner identity for a different dispatched job cannot claim a queued project',async t=>{
  const f=await fixture(t),first=await f.start(await f.create());await f.start(await f.create());
  assert.equal((await f.request('/api/runner/'+first.id+'/claim',{}, {Authorization:'Bearer '+await jwt()})).status,403);
});

test('GitHub login refuses a redirect without forwarding the credential',async t=>{
  const f=await fixture(t),original=globalThis.fetch;let requests=0;
  globalThis.fetch=async(url,options)=>{requests++;assert.equal(String(url),'https://api.github.com/user');assert.equal(options.redirect,'manual');return new Response(null,{status:302,headers:{Location:'https://elsewhere.example'}});};
  const response=await f.request('/api/login',{password:'fixture-token'});assert.equal(response.status,401);assert.equal(response.headers.get('Set-Cookie'),null);assert.equal(requests,1);globalThis.fetch=original;
});
