import test from 'node:test';
import assert from 'node:assert/strict';
import {eligible,validate} from './kilo-elite-adapter.mjs';
const id='openrouter/nemotron-ultra',m='nvidia/nemotron-3-ultra-550b-a55b:free';
const cat={data:[{id:m,pricing:{prompt:'0',completion:'0',request:'0'}}]};
const payload={model:m,choices:[{finish_reason:'stop',message:{content:'Ciao!'}}],usage:{cost:0}};
const checks=[
 ['catalog free',()=>eligible(cat,id)],
 ['unknown denied',()=>!eligible(cat,'toString')],
 ['catalog paid',()=>!eligible({data:[{id:m,pricing:{prompt:'0.001',completion:'0'}}]},id)],
 ['missing price',()=>!eligible({data:[{id:m,pricing:{prompt:'0'}}]},id)],
 ['duplicate denied',()=>!eligible({data:[...cat.data,...cat.data]},id)],
 ['null denied',()=>!eligible({data:[{id:m,pricing:{prompt:null,completion:'0'}}]},id)],
 ['valid completion',()=>validate(payload,id).text==='Ciao!'],
 ['wrong model',()=>!validate({...payload,model:'other'},id).text],
 ['missing cost',()=>!validate({...payload,usage:{}},id).text],
 ['paid cost',()=>!validate({...payload,usage:{cost:0.1}},id).text],
 ['truncated',()=>!validate({...payload,choices:[{finish_reason:'length',message:{content:'Ciao'}}]},id).text],
 ['empty',()=>!validate({...payload,choices:[{finish_reason:'stop',message:{content:' '}}]},id).text]
];
for(const [name,fn] of checks)test(name,()=>assert.ok(fn()));
