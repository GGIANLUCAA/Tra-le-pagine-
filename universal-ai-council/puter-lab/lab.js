'use strict';
const list=[
 ['Kimi K3.1 Pro','infron:moonshotai/kimi-k3.1-pro:free','infron'],
 ['GLM 5.3','infron:z-ai/glm-5.3:free','infron'],
 ['DeepSeek V4.1 Flash','infron:deepseek/deepseek-v4.1-flash-1017:free','infron'],
 ['Qwen 3.8 27B','infron:qwen/qwen3.8-27b:free','infron'],
 ['Qwen 4 35B Uncensored','infron:qwen/qwen4-35b-a3b-uncensored:free','infron'],
 ['Gemma 4 31B','openrouter:google/gemma-4-31b-it:free','openrouter'],
 ['Nemotron Ultra','openrouter:nvidia/nemotron-3-ultra-550b-a55b:free','openrouter'],
 ['Nemotron Super VL','openrouter:nvidia/nemotron-3.5-super-vl:free','openrouter'],
 ['Nemotron Lightning','openrouter:nvidia/nemotron-3.5-lightning:free','openrouter'],
 ['Nemotron Nano Omni','openrouter:nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free','openrouter'],
 ['Flint V1.1','openrouter:recursive/flint-v1.1:free','openrouter'],
 ['Muse Ember','openrouter:meta/muse-ember-1.1:free','openrouter'],
 ['Gemma 4 26B','openrouter:google/gemma-4-26b-a4b-it:free','openrouter']
];
const zero=v=>(typeof v==='number'||typeof v==='string'&&v.trim()!=='')&&Number.isFinite(Number(v))&&Number(v)===0;
function free(rows,id,provider){
 if(!Array.isArray(rows))return false;
 const matches=rows.filter(m=>m?.puterId===id&&m.provider===provider);
 if(matches.length!==1||!id.endsWith(':free'))return false;
 const m=matches[0],c=m.costs||m.cost;
 return Boolean(c&&zero(c[m.input_cost_key||'input'])&&zero(c[m.output_cost_key||'output'])&&Object.entries(c).filter(([k])=>!['tokens','currency'].includes(k)).every(([,v])=>zero(v)));
}
const el=id=>document.getElementById(id);
let busy=false,ready=false,locked=false,results=[];
const quotaOK=a=>Number.isFinite(a?.remaining)&&a.remaining>0&&Number.isFinite(a?.monthUsageAllowance)&&a.monthUsageAllowance>0;
const status=s=>el('status').textContent=s;
const buttons=()=>{el('login').disabled=busy||!window.puter;el('refresh').disabled=busy||!window.puter?.auth?.isSignedIn();el('test').disabled=busy||!ready||locked;el('compare').disabled=busy||!ready||locked;el('export').disabled=!results.length;};
async function run(fn){if(busy)return;busy=true;buttons();try{await fn();}catch(e){status('Operazione non riuscita: '+String(e?.code||e?.error||e?.name||'errore').slice(0,100)+'. Nessun tentativo automatico. Annulla richieste di pagamento.');}finally{busy=false;buttons();}}
async function refresh(){
 ready=false;
 if(!puter.auth.isSignedIn())return;
 const a=(await puter.auth.getMonthlyUsage())?.allowanceInfo;
 if(!quotaOK(a)){status('Quota esaurita o non verificabile: test sospesi.');return;}
 el('quota').textContent='Quota residua: $'+(a.remaining/100000000).toFixed(4)+' / $'+(a.monthUsageAllowance/100000000).toFixed(4);
 const rows=await puter.ai.listModels();
 el('model').replaceChildren(...list.filter(([,id,p])=>free(rows,id,p)).map(([name,id])=>new Option(name,id)));
 ready=el('model').options.length>0;
 status(ready?'Catalogo: '+el('model').options.length+' rotte gratuite confermate.':'Nessuna rotta gratuita confermata.');
}
el('login').onclick=()=>run(async()=>{await puter.auth.signIn({attempt_temp_user_creation:false});await refresh();});
el('refresh').onclick=()=>run(refresh);
async function testOne(chosen){
 if(!ready||locked||!puter.auth.isSignedIn()||!chosen)return false;
 const [name,id,provider]=chosen;
 const a=(await puter.auth.getMonthlyUsage())?.allowanceInfo;
 if(!quotaOK(a)){ready=false;status('Quota esaurita o non verificabile. Nessuna inferenza.');return false;}
 if(!free(await puter.ai.listModels(),id,provider)){ready=false;status('Prezzo non verificabile. Nessuna inferenza.');return false;}
 status('Test reale: '+name);
 const start=Date.now();
 try{
 const r=await puter.ai.chat('Ciao, come stai? Rispondi con una breve frase in italiano.',{model:id,provider,fallback:false,normalize:true,stream:false,max_tokens:1600});
 const answer=typeof r?.message?.content==='string'?r.message.content.trim():'';
 const reported=typeof r?.model==='string'?r.model:null;
 const identity=(reported===id||reported===id.slice(id.indexOf(':')+1))&&(!r.provider||r.provider===provider)&&!r.usageDetails?.fallbackModel;
 const cost=r?.usage?.cost===0;
 const passed=answer&&identity&&cost&&r.finish_reason==='stop';
 results.push({name,requested:id,reportedModel:reported,answer:answer.slice(0,1000),costZero:cost,identity,finish:r?.finish_reason??null,latencyMs:Date.now()-start,status:passed?'pass':'hold',at:new Date().toISOString()});
 el('result').textContent=JSON.stringify(results,null,2);
 if(!cost)locked=true;
 status(passed?'Risposta verificata e costo dichiarato zero.':cost?'Identità o completamento da verificare.':'Costo zero non confermato: altri test bloccati.');
 return Boolean(passed);
 }catch(e){locked=true;throw e;}
}
el('test').onclick=()=>run(()=>testOne(list.find(([,id])=>id===el('model').value)));
el('compare').onclick=()=>run(async()=>{for(const chosen of list.slice(0,2)){if(!await testOne(chosen))break;}});
el('export').onclick=()=>{const u=URL.createObjectURL(new Blob([JSON.stringify({scope:'client-side user test; not server verified',results},null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=u;a.download='puter-council-test.json';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);};
status(window.puter?'Accedi con il tuo account Puter.':'SDK non caricato: apri la pagina in Chrome.');buttons();
