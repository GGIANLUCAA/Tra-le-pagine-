import test from 'node:test';
import assert from 'node:assert/strict';
import {estimate,budgetGate} from './cloudflare-free-budget.mjs';
const now=1000000;
const good={model:'@cf/openai/gpt-oss-120b',input:1000,output:1000,used:0,proof:{status:'default_workers_free_confirmed',sameAccount:true,checkedAt:now},now};
test('GPT estimate',()=>assert.equal(estimate(good.model,1000,1000),100));
test('Kimi estimate',()=>assert.equal(estimate('@cf/moonshotai/kimi-k2.5',1000,1000),328));
test('Nemotron estimate',()=>assert.equal(estimate('@cf/nvidia/nemotron-3-120b-a12b',1000,1000),182));
test('valid proof',()=>assert.equal(budgetGate(good).allowed,true));
for(const [name,patch] of [
['no proof',{proof:null}],['stale proof',{now:now+600001}],['wrong account',{proof:{...good.proof,sameAccount:false}}],['unknown usage',{used:null}],['over local cap',{used:7900}],['paid model',{model:'@cf/deepseek-ai/deepseek-v4-pro-0813'}],['negative output',{output:-1}],['unknown route',{model:'toString'}],['concurrent reservations',{used:7700,reserved:200}],['future proof',{proof:{...good.proof,checkedAt:now+1}}]
])test(name,()=>assert.equal(budgetGate({...good,...patch}).allowed,false));
