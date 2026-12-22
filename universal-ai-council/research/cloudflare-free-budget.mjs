// Standalone research prototype; not connected to production or inference.
// Estimates only: real account-wide usage and enforced Free plan remain mandatory.
// Pricing source: https://developers.cloudflare.com/workers-ai/platform/pricing/ (read 2026-12-12).
// Rates: neurons per million input/output tokens. No cache discount assumed.
const rates=Object.freeze({
  "@cf/openai/gpt-oss-120b": [
    31818,
    68182
  ],
  "@cf/moonshotai/kimi-k2.5": [
    54545,
    272727
  ],
  "@cf/nvidia/nemotron-3-120b-a12b": [
    45455,
    136364
  ],
  "@cf/qwen/qwen3.8-27b": [
    40909,
    290909
  ],
  "@cf/google/gemma-4-26b-a4b-it": [
    9091,
    27273
  ]
});
export function estimate(model,input,output){const r=rates[model];if(!Object.hasOwn(rates,model)||!Number.isSafeInteger(input)||!Number.isSafeInteger(output)||input<0||output<1||input>100000||output>10000)throw new Error("Unsupported model or token estimate");return Math.ceil((input*r[0]+output*r[1])/1000000);}
export function budgetGate({model,input,output,used,reserved=0,proof,now}){if(!proof||proof.status!=="default_workers_free_confirmed"||proof.sameAccount!==true||!Number.isFinite(now)||!Number.isFinite(proof.checkedAt)||now<proof.checkedAt||now-proof.checkedAt>600000)return {allowed:false,reason:"fresh_same_account_free_plan_required"};if(!Number.isFinite(used)||used<0||!Number.isFinite(reserved)||reserved<0)return {allowed:false,reason:"usage_unknown"};let predicted;try{predicted=estimate(model,input,output);}catch{return {allowed:false,reason:"model_or_tokens_not_allowed"};}const reservation=Math.ceil(predicted*1.5);if(used+reserved+reservation>8000)return {allowed:false,reason:"local_budget_limit",reservation};return {allowed:true,reservation,estimatedNeurons:predicted};}
// Caller must obtain proof from trusted same-account billing checks and usage telemetry,
// and reserve atomically across concurrent requests. Never accept browser-supplied proof.
// This helper cannot enforce account-wide costs or certify model tier/inference success.
