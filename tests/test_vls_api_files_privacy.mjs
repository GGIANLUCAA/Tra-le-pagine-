import assert from 'node:assert/strict';
import worker from '../integrations/video_library_laboratorio/workspace-base.mjs';

const objects=['PUBLIC.mp4','HIDDEN.mp4','DELETED.mp4','UNREGISTERED.mp4'].map(key=>({key,size:100}));
const info={'PUBLIC.mp4':{duration:30},'HIDDEN.mp4':{duration:5},'DELETED.mp4':{duration:12}};
const manage={'HIDDEN.mp4':{hidden:true}};
const deleted={'DELETED.mp4':{reason:'owner-deleted'}};
const records={'catalog/info.json':info,'catalog/manage.json':manage,'catalog/deleted.json':deleted};
const makeEnv=(overrides={})=>({VIDEOS:{
  get: async key=>key in records?{json:async()=>records[key]}:null,
  list: async()=>({objects,truncated:false}),
  ...overrides
}});
async function check(env){
  return worker.fetch(new Request('https://example.org/api/files'),env);
}
const normal=await check(makeEnv());
assert.equal(normal.status,200);
const listed=await normal.json();
assert.deepEqual(listed.map(x=>x.key),['PUBLIC.mp4']);
assert.equal(listed[0].url,'/media/PUBLIC.mp4');
assert.equal((await check(makeEnv({get:async()=>null}))).status,503);
assert.equal((await check(makeEnv({get:async()=>{throw Error('R2 down')}}))).status,503);
assert.equal((await check(makeEnv({get:async key=>({json:async()=>key==='catalog/manage.json'?[]:records[key]})}))).status,503);
assert.equal((await check({})).status,503);
console.log('PASS /api/files guest hides private/tombstoned/unregistered files and fails closed');
