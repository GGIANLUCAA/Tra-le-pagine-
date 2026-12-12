import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
const oldVersion='dbbb7a5b-a512-43a7-a2b4-ebe4a3bd9d8f';
const planToken=process.env.COUNCIL_PLAN_TOKEN?.trim();
const writeToken=process.env.COUNCIL_WRITE_TOKEN?.trim();
if(!planToken||!writeToken)throw Error('Required existing credentials missing.');
const root='https://api.cloudflare.com/client/v4';
const emit=(stage,extra={})=>console.log('COUNCIL_RELEASE '+JSON.stringify({stage,...extra}));
const api=async(path,{method='GET',token=writeToken,body}={})=>{
  const r=await fetch(root+path,{method,headers:{Authorization:'Bearer '+token,...(typeof body==='string'?{'Content-Type':'application/json'}:{})},...(body?{body}:{}),redirect:'error',signal:AbortSignal.timeout(30000)});
  const d=await r.json().catch(()=>null);
  if(!r.ok||!d?.success)throw Error(method+' '+path.replace(/[a-f0-9]{32}/gi,'[account]')+' HTTP '+r.status+' codes '+(d?.errors??[]).map(x=>x.code).join(','));
  return d;
};
let account=process.env.COUNCIL_ACCOUNT?.trim();
if(!account){const a=await api('/accounts?per_page=5',{token:planToken});assert.equal(a.result.length,1);assert.equal(a.result_info?.total_count??1,1);account=a.result[0].id;}
assert.match(account,/^[a-f0-9]{32}$/i);
const p='/accounts/'+account, w=p+'/workers/scripts/universal-ai-council';
const [profile,sub,plans]=await Promise.all([api(p,{token:planToken}),api(p+'/workers/subdomain',{token:planToken}),api(p+'/subscriptions',{token:planToken})]);
assert.equal(profile.result.type,'standard');assert.equal(sub.result.subdomain,'600led');
const rows=plans.result;assert.ok(Array.isArray(rows));assert.equal(plans.result_info?.total_count??rows.length,rows.length);assert.ok((plans.result_info?.total_pages??1)<=1);
assert.ok(rows.every(x=>typeof x.rate_plan?.id==='string'&&!/workers?|ai.gateway/i.test(x.rate_plan.id)&&x.rate_plan.is_contract!==true&&x.rate_plan.externally_managed!==true));
const versions=async()=>{const v=(await api(w+'/versions')).result;return v.items??v.versions??v;};
const current=async()=>{const d=(await api(w+'/deployments')).result;const row=(d.deployments??d)[0];assert.equal(row.versions.length,1);assert.equal(row.versions[0].percentage,100);return row.versions[0].version_id;};
assert.equal(await current(),oldVersion,'Live version changed; no overwrite.');
assert.equal((await versions())[0].id,oldVersion,'Latest uploaded version changed; no overwrite.');
const settings=(await api(w+'/settings')).result;
const before=settings.bindings;
assert.deepEqual(before.map(x=>x.name).sort(),['COUNCIL','COUNCIL_KEY','COUNCIL_OPENROUTER_KEY']);
const store=before.find(x=>x.name==='COUNCIL');
assert.equal(store.type,'durable_object_namespace');assert.equal(store.class_name,'Council');assert.ok(store.namespace_id);
assert.equal(before.find(x=>x.name==='COUNCIL_KEY').type,'secret_text');
assert.equal(before.find(x=>x.name==='COUNCIL_OPENROUTER_KEY').type,'secret_text');
assert.equal(settings.compatibility_date,'2026-12-10');
assert.deepEqual(settings.compatibility_flags??[],[]);
assert.ok(!settings.tail_consumers?.length&&!settings.logpush);
emit('free_plan_and_existing_version_verified');
const source=await readFile(new URL('dist/worker.mjs',import.meta.url));
const app=await readFile(new URL('public/app.mjs',import.meta.url),'utf8');
const metadata={main_module:'worker.mjs',compatibility_date:settings.compatibility_date,compatibility_flags:settings.compatibility_flags??[],usage_model:settings.usage_model??'standard',annotations:{'workers/message':'Council verified anonymous Kilo Ultra and Flint routes'},bindings:[{name:'COUNCIL',type:'inherit',version_id:'latest'},{name:'COUNCIL_KEY',type:'inherit',version_id:'latest'},{name:'COUNCIL_OPENROUTER_KEY',type:'inherit',version_id:'latest'}]};
const form=new FormData();form.append('metadata',new Blob([JSON.stringify(metadata)],{type:'application/json'}));form.append('worker.mjs',new Blob([source],{type:'application/javascript+module'}),'worker.mjs');
const uploaded=(await api(w+'/versions?bindings_inherit=strict',{method:'POST',body:form})).result;
const next=uploaded.id;assert.match(next,/^[a-f0-9-]{36}$/i);assert.notEqual(next,oldVersion);
emit('version_uploaded',{version:next,sha256:createHash('sha256').update(source).digest('hex')});
assert.equal(await current(),oldVersion,'Concurrent deployment; no overwrite.');
assert.equal((await versions())[0].id,next,'Concurrent upload; no overwrite.');
const deploy=version=>api(w+'/deployments',{method:'POST',body:JSON.stringify({strategy:'percentage',versions:[{version_id:version,percentage:100}],code_update_strategy:{mode:'immediate'}})});
await deploy(next);emit('version_deployed',{version:next});
try{
  const url='https://universal-ai-council.600led.workers.dev';
  const get=path=>fetch(url+path,{redirect:'error',cache:'no-store',signal:AbortSignal.timeout(10000)});
  let checked=false;
  for(let i=0;i<4;i++){
    try{
      const [asset,status,history,control,home]=await Promise.all([get('/app.mjs?release='+Date.now()),get('/api/status'),get('/api/discussions'),get('/api/control-center'),get('/')]);
      assert.equal(control.status,401);assert.equal(home.status,200);const html=await home.text();assert.match(html,/id="home-orbit"/);assert.match(html,/id="live-orbit"/);assert.match(html,/id="control-center"/);assert.match(html,/id="access-mode"/);assert.match(html,/id="availability-note"/);assert.match(html,/id="availability-universal"/);assert.match(html,/council-puter-lab\.600led\.workers\.dev/);assert.match(html,/value="anonymous" selected/);const bootPath=html.match(/src="(\/boot-[a-f0-9]{16}\.js)"/)[1];const cssPath=html.match(/href="(\/style-[a-f0-9]{16}\.css)"/)[1];const [boot,css,fresh]=await Promise.all([get(bootPath),get(cssPath),get('/aurora')]);assert.equal(boot.status,200);assert.equal(css.status,200);assert.equal(await fresh.text(),html);const bootCode=await boot.text();const appPath=bootCode.match(/import\('(\/app-[a-f0-9]{16}\.mjs)'\)/)[1];assert.equal(await(await get(appPath)).text(),app);
      assert.equal(asset.status,200);assert.equal(await asset.text(),app);assert.equal(status.status,200);
      const st=await status.json();assert.equal(st.configured,true);assert.equal(st.signedIn,false);assert.equal(history.status,401);
      assert.equal(await current(),next);
      const now=(await api(w+'/settings')).result.bindings;
      assert.deepEqual(now.map(x=>x.name).sort(),['COUNCIL','COUNCIL_KEY','COUNCIL_OPENROUTER_KEY']);
      assert.equal(now.find(x=>x.name==='COUNCIL').namespace_id,store.namespace_id);
      assert.equal(now.find(x=>x.name==='COUNCIL_OPENROUTER_KEY').type,'secret_text');
      checked=true;break;
    }catch{if(i<3)await new Promise(r=>setTimeout(r,2000));}
  }
  assert.ok(checked,'Public assets, access or namespace verification failed.');
  emit('public_readback_pass',{version:next,historyProtected:true,sameNamespace:true,openrouterBinding:true});
  if(process.env.COUNCIL_LOGIN_KEY){
    const login=await fetch(url+'/api/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({key:process.env.COUNCIL_LOGIN_KEY}),redirect:'error',signal:AbortSignal.timeout(10000)});
    assert.equal(login.status,200);const cookie=login.headers.get('set-cookie')?.split(';')[0];assert.ok(cookie);
    const res=await fetch(url+'/api/models',{headers:{Cookie:cookie},redirect:'error',signal:AbortSignal.timeout(10000)});assert.equal(res.status,200);
    const data=await res.json();assert.ok(data.models.some(x=>x.id==='openrouter/flint'));assert.ok(data.models.some(x=>x.id==='openrouter/nemotron-ultra'));assert.ok(data.models.some(x=>x.id==='kilo/nemotron-lightning'));
    assert.equal(data.models.filter(x=>x.id==='kilo/nemotron-super').length,1);const control=await fetch(url+'/api/control-center',{headers:{Cookie:cookie},redirect:'error'});assert.equal(control.status,200);assert.equal((await control.json()).quotas.global.limit,180);const modes={};for(const mode of ['anonymous','api_key','all']){const res=await fetch(url+'/api/models?access='+mode,{headers:{Cookie:cookie},redirect:'error',signal:AbortSignal.timeout(10000)});assert.equal(res.status,200);const body=await res.json();assert.equal(body.mode,mode);modes[mode]=body.models.length;if(mode==='anonymous'){assert.ok(body.models.every(m=>m.accessMode!=='api_key'));assert.deepEqual(body.models.find(m=>m.id==='openrouter/flint').providers,['Kilo']);assert.deepEqual(body.models.find(m=>m.id==='openrouter/nemotron-ultra').providers,['Kilo']);}if(mode==='api_key')assert.ok(body.models.every(m=>m.accessMode!=='anonymous'));}emit('authenticated_catalog_pass',{count:data.models.length,modes});
  }else emit('authenticated_catalog_not_tested',{reason:'no repository login fixture'});
}catch(e){
  if(await current()===next){await deploy(oldVersion);emit('rollback_completed',{version:oldVersion});}
  throw Error('Release verification failed; see stage and rollback status.');
}
