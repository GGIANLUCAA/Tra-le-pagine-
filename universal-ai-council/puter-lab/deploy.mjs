import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import vm from 'node:vm';
const html=await readFile(new URL('index.html',import.meta.url),'utf8');
const js=await readFile(new URL('lab.js',import.meta.url),'utf8');
const elements={};const document={getElementById(id){return elements[id]??={disabled:false,textContent:''};}};
const ctx=vm.createContext({document,window:{},Number,Date,JSON,console});
vm.runInContext(js,ctx);
const gate=vm.runInContext('free',ctx),id='infron:z-ai/glm-5.3:free';
const fixture={puterId:id,provider:'infron',costs:{tokens:1000000,input:0,output:'0'}};
assert.equal(gate([fixture],id,'infron'),true);
assert.equal(gate([{...fixture,costs:{input:0,output:1}}],id,'infron'),false);
assert.equal(gate([{...fixture,costs:{input:0,output:0,cache:1}}],id,'infron'),false);
assert.equal(gate([{...fixture,costs:{input:0}}],id,'infron'),false);
assert.equal(gate([fixture,fixture],id,'infron'),false);
assert.equal(gate([fixture],id,'other'),false);
assert.ok(elements.test.disabled);
assert.match(js,/fallback:false/);
assert.match(html,/https:\/\/js\.puter\.com\/v2\//);
console.log('PUTER_LAB_QA passed: free price gate, missing/positive pricing, duplicates, provider pin, disabled before sign-in.');
const planToken=process.env.COUNCIL_PLAN_TOKEN?.trim(),writeToken=process.env.COUNCIL_WRITE_TOKEN?.trim();
if(!planToken||!writeToken)throw Error('Existing credentials missing.');
const root='https://api.cloudflare.com/client/v4';
async function req(path,{method='GET',token=writeToken,body,allowMissing=false}={}){
 const response=await fetch(root+path,{method,headers:{Authorization:'Bearer '+token,...(typeof body==='string'?{'Content-Type':'application/json'}:{})},...(body?{body}:{}),redirect:'error',signal:AbortSignal.timeout(20000)});
 const d=await response.json().catch(()=>null);
 if(allowMissing&&response.status===404&&d?.errors?.some(e=>e.code===10007))return null;
 if(!response.ok||!d?.success)throw Error(method+' '+path.replace(/[a-f0-9]{32}/gi,'[account]')+' HTTP '+response.status+' codes '+(d?.errors??[]).map(e=>e.code).join(','));
 return d;
}
let account=process.env.COUNCIL_ACCOUNT?.trim();
if(!account){const a=await req('/accounts?per_page=5',{token:planToken});assert.equal(a.result.length,1);assert.equal(a.result_info?.total_count??1,1);account=a.result[0].id;}
assert.match(account,/^[a-f0-9]{32}$/i);
const p='/accounts/'+account;
const [profile,sub,plans]=await Promise.all([req(p,{token:planToken}),req(p+'/workers/subdomain',{token:planToken}),req(p+'/subscriptions',{token:planToken})]);
assert.equal(profile.result.type,'standard');assert.equal(sub.result.subdomain,'600led');
const rows=plans.result;assert.ok(Array.isArray(rows));assert.equal(plans.result_info?.total_count??rows.length,rows.length);
assert.ok(rows.every(x=>typeof x.rate_plan?.id==='string'&&!/workers?|ai.gateway/i.test(x.rate_plan.id)&&x.rate_plan.is_contract!==true&&x.rate_plan.externally_managed!==true));
const target=p+'/workers/scripts/council-puter-lab';
const existing=await req(target+'/settings',{allowMissing:true});assert.equal(existing,null,'Existing lab: do not overwrite.');
const code='const html='+JSON.stringify(html)+';const js='+JSON.stringify(js)+';export default {fetch(r){const p=new URL(r.url).pathname;const headers={"Cache-Control":"no-store","X-Content-Type-Options":"nosniff","Referrer-Policy":"no-referrer","X-Robots-Tag":"noindex, nofollow","X-Frame-Options":"DENY"};if(r.method!=="GET")return new Response("Method not allowed",{status:405});if(p==="/")return new Response(html,{headers:{...headers,"Content-Type":"text/html; charset=utf-8"}});if(p==="/lab.js")return new Response(js,{headers:{...headers,"Content-Type":"text/javascript; charset=utf-8"}});return new Response("Not found",{status:404,headers});}}';
const form=new FormData();form.append('metadata',new Blob([JSON.stringify({main_module:'worker.mjs',compatibility_date:'2026-12-10',bindings:[],annotations:{'workers/message':'Isolated free-only Puter onboarding lab'}})],{type:'application/json'}));form.append('worker.mjs',new Blob([code],{type:'application/javascript+module'}),'worker.mjs');
await req(target,{method:'PUT',body:form});
await req(target+'/subdomain',{method:'POST',body:JSON.stringify({enabled:true})});
const url='https://council-puter-lab.600led.workers.dev';
let ok=false;
for(let i=0;i<4;i++){try{const [a,b]=await Promise.all([fetch(url+'/',{redirect:'error',cache:'no-store'}),fetch(url+'/lab.js',{redirect:'error',cache:'no-store'})]);if(a.ok&&b.ok&&await a.text()===html&&await b.text()===js){ok=true;break;}}catch{}if(i<3)await new Promise(r=>setTimeout(r,2000));}
assert.ok(ok,'Lab public readback failed.');
console.log('PUTER_LAB_RELEASE '+JSON.stringify({url,freePlan:true,bindings:0,publicAssetsVerified:true,productionCouncilUntouched:true,realInferenceTested:false}));
