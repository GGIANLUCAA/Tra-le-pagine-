import assert from 'node:assert/strict';
export function assess(provider, model, catalog, account) {
  if (!Array.isArray(catalog)) return 'HOLD_CATALOG';
  const row = catalog.find(r => (r.id ?? r.model_name) === model);
  if (!row) return 'HOLD_MODEL';
  if (provider === 'unorouter' && (row.is_free !== true || row.online !== true || row.input_price !== 0 || row.output_price !== 0)) return 'HOLD_PRICE_OR_STATUS';
  if (provider !== 'unorouter' && provider !== 'modelscope' && provider !== 'alibaba') return 'HOLD_PROVIDER';
  if (!account?.authorized) return 'HOLD_AUTH';
  if (!Number.isFinite(account.remaining) || account.remaining <= 0) return 'HOLD_QUOTA';
  if (account.freeOnly !== true) return 'HOLD_COST';
  return 'READY_FOR_SYNTHETIC_PROMPT';
}
const m='deepseek-ai/DeepSeek-V4-Pro-0813', u='deepseek-v4-pro:free';
const catalog=[{id:m}], free=[{model_name:u,is_free:true,online:true,input_price:0,output_price:0}], ok={authorized:true,remaining:2,freeOnly:true};
const cases=[
 ['modelscope',m,catalog,ok,'READY_FOR_SYNTHETIC_PROMPT'],
 ['modelscope',m,catalog,{},'HOLD_AUTH'],
 ['modelscope',m,catalog,{...ok,remaining:0},'HOLD_QUOTA'],
 ['modelscope',m,catalog,{...ok,freeOnly:false},'HOLD_COST'],
 ['modelscope','qwen4-max',catalog,ok,'HOLD_MODEL'],
 ['modelscope',m,null,ok,'HOLD_CATALOG'],
 ['unorouter',u,free,ok,'READY_FOR_SYNTHETIC_PROMPT'],
 ['unorouter',u,[{...free[0],output_price:1}],ok,'HOLD_PRICE_OR_STATUS'],
 ['unorouter',u,[{...free[0],online:false}],ok,'HOLD_PRICE_OR_STATUS'],
 ['unorouter',u,[{...free[0],input_price:null}],ok,'HOLD_PRICE_OR_STATUS'],
 ['alibaba',m,catalog,{...ok,remaining:NaN},'HOLD_QUOTA'],
 ['other',m,catalog,ok,'HOLD_PROVIDER']
];
for(const [p,m,c,a,expected] of cases) assert.equal(assess(p,m,c,a),expected);
console.log(`${cases.length}/${cases.length} synthetic gate tests passed; no inference or network calls`);
