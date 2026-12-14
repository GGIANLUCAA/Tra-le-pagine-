// Optional ordinary conversational route. No production authorization is implied by installing this module.
const glmOrdinaryId='free/glm-53-flash';
const glmOrdinaryEndpoint='binding:glm-free';
const glmOrdinaryRoutes=Object.freeze({
  orca:Object.freeze({name:'OrcaRouter',model:'z-ai/glm-5.3-flash-free',free:'https://api.orcarouter.ai/api/free-package/public',catalog:'https://api.orcarouter.ai/v1/models',endpoint:'https://api.orcarouter.ai/v1/chat/completions'}),
  beat:Object.freeze({name:'BeatAPI',model:'glm-5.3-flash-free',free:'https://api.beatapi.io/v1/free-tier',catalog:'https://api.beatapi.io/v1/text/models',endpoint:'https://direct.beatapi.io/v1/chat/completions'})
});
const glmZero=v=>(typeof v==='number'&&v===0)||(typeof v==='string'&&v.trim()!==''&&Number(v)===0);
export function glmFreeCatalog(provider,f,c){
 const r=glmOrdinaryRoutes[provider];if(!r)return false;
 if(provider==='orca'){
  const d=f?.data;
  const rows=Array.isArray(d?.models)?d.models.filter(x=>x?.free_alias===r.model):[];
  const items=Array.isArray(c?.data)?c.data.filter(x=>x?.id===r.model):[];
  const tiers=Array.isArray(d?.free_tier?.tiers)?d.free_tier.tiers:[];
  const p=items[0]?.pricing;
  return f?.success===true&&d?.active===true&&rows.length===1&&rows[0].is_free_tier===true&&rows[0].base_model==='z-ai/glm-5.3-flash'&&tiers.some(t=>t.min_paid_usd===0&&t.rpm>=1&&t.rpd>=1)&&c?.success===true&&items.length===1&&items[0].endpoint_capabilities?.includes('chat_completions')&&p&&Object.hasOwn(p,'request')&&Object.values(p).every(glmZero);
 }
 const rows=Array.isArray(f?.data?.models)?f.data.models.filter(x=>x?.id===r.model):[];
 const items=Array.isArray(c?.data?.data)?c.data.data.filter(x=>x?.id===r.model):[];
 return f?.data?.enabled===true&&f.data.min_topup_quota===0&&f.data.min_topup_amount===0&&rows.length===1&&items.length===1&&items[0].family==='free'&&items[0].endpoints?.includes('openai')&&['input_usd_per_million','output_usd_per_million','request_usd'].every(k=>!Object.hasOwn(items[0],k)||glmZero(items[0][k]));
}
export async function glmOrdinaryCompletion({provider,key,system,prompt,signal,reserve,fetcher=globalThis.fetch}){
 const r=glmOrdinaryRoutes[provider];
 if(!r||typeof key!=='string'||!key.trim()||typeof system!=='string'||typeof prompt!=='string'||!prompt.trim()||system.length+prompt.length>18000||!signal||signal.aborted||typeof reserve!=='function')return {error:'GLM: configurazione o richiesta non ammessa.',skipped:true};
 const fail=(response)=>({error:'GLM: rotta gratuita non disponibile (HTTP '+response.status+').',httpStatus:response.status,retryAfter:response.headers.get('Retry-After')});
 try{
  const get=async url=>fetcher(url,{method:'GET',redirect:'error',signal:AbortSignal.any([signal,AbortSignal.timeout(10000)])});
  const f=await get(r.free);if(!f.ok)return {...fail(f),skipped:true};
  const c=await get(r.catalog);if(!c.ok)return {...fail(c),skipped:true};
  if(!glmFreeCatalog(provider,await f.json(),await c.json())||signal.aborted)return {error:'GLM: gratuità del modello non verificata.',skipped:true};
  if(!await reserve()||signal.aborted)return {error:'GLM: quota locale o pausa del fornitore.',skipped:true};
  const response=await fetcher(r.endpoint,{method:'POST',redirect:'error',headers:{Authorization:'Bearer '+key,'Content-Type':'application/json'},signal:AbortSignal.any([signal,AbortSignal.timeout(85000)]),body:JSON.stringify({model:r.model,messages:[{role:'system',content:system},{role:'user',content:prompt}],max_tokens:1600,stream:false})});
  if(!response.ok)return fail(response);
  const d=await response.json(),choice=d?.choices?.[0],answer=choice?.message?.content;
  // An absent cost field is not an independently verified invoice.
  const costs=[d?.usage?.cost,d?.usage?.total_cost,d?.cost,d?.total_cost].filter(x=>x!==undefined);
  if(costs.some(x=>!glmZero(x)))return {error:'GLM: costo inatteso o non verificabile.',unsafeCost:true};
  if(d?.model!==r.model||choice?.finish_reason!=='stop'||typeof answer!=='string'||!answer.trim())return {error:'GLM: identità o completamento non verificati.'};
  return {text:answer.trim().slice(0,8000),reportedModel:r.model,provider:r.name,freeRouteVerified:true,costVerifiedZero:costs.length>0};
 }catch{return {error:signal.aborted?'GLM: interrotto.':'GLM: connessione o timeout; nessun tentativo automatico.'};}
}
