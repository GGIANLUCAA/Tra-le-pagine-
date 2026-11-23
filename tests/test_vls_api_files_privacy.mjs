import assert from 'node:assert/strict';
import worker from '../integrations/video_library_laboratorio/workspace-base.mjs';

// Tests never write to R2 or use owner files.
const spill='ARTVISION_LEON_SPILLIAERT_V1_1_FULLHD.mp4';
const pending='ARTVISION_KHNOPFF_V361_ANDROID.mp4';
const keys=['PUBLIC.mp4','HIDDEN.mp4','DELETED.mp4','UNREGISTERED.mp4',spill,pending];
const objects=keys.map(key=>({key,size:8,uploaded:new Date('2026-11-22T00:00:00Z')}));
const info={
 'PUBLIC.mp4':{duration:30,width:720,height:1280},
 'HIDDEN.mp4':{duration:5},'DELETED.mp4':{duration:12},
 [spill]:{duration:72.7},[pending]:{duration:48.7}
};
const manage={'HIDDEN.mp4':{hidden:true}};
const deleted={'DELETED.mp4':{reason:'owner-deleted'}};
const records={'catalog/info.json':info,'catalog/manage.json':manage,'catalog/deleted.json':deleted};
const mediaBytes=new Uint8Array([1,2,3,4,5,6,7,8]);
const makeEnv=(overrides={})=>({VIDEOS:{
 get:async key=>key in records?{json:async()=>records[key]}:
  keys.includes(key)?{
   body:mediaBytes,size:8,httpEtag:'"fixture"',
   range:{offset:0,length:8},
   writeHttpMetadata:headers=>headers.set('content-type','video/mp4')
  }:null,
 head:async key=>keys.includes(key)?{size:8,uploaded:new Date('2026-11-22T00:00:00Z')}:null,
 list:async()=>({objects,truncated:false}),
 ...overrides
}});
const test=async (url,env=makeEnv(),headers={})=>
 worker.fetch(new Request('https://vls.example'+url,{headers}),env);

// Existing /api/files fixture must filter hidden, deleted and unregistered videos.
const normal=await test('/api/files');
assert.equal(normal.status,200);
assert.deepEqual((await normal.json()).map(x=>x.key),['PUBLIC.mp4']);
assert.equal((await test('/api/files',makeEnv({get:async()=>null}))).status,503);
assert.equal((await test('/api/files',makeEnv({get:async()=>{throw Error('R2 down')}}))).status,503);
assert.equal((await test('/api/files',makeEnv({get:async key=>({json:async()=>key==='catalog/manage.json'?[]:records[key]})}))).status,503);
assert.equal((await test('/api/files',{})).status,503);

// All guest listings must hide known private review even when an info record exists.
const catalog=await test('/api/catalog');
assert.equal(catalog.status,200);
const catalogKeys=(await catalog.json()).items.filter(x=>x.available).map(x=>x.key);
assert.deepEqual(catalogKeys,['PUBLIC.mp4']);
const metadata=await test('/api/metadata');
assert.equal(metadata.status,200);
assert.deepEqual(Object.keys(await metadata.json()),['PUBLIC.mp4']);

// Direct URL access must not bypass the catalog. No private byte may be streamed.
for(const urlPrefix of ['/media/','/download/','/watch/','/info/','/download-info/']){
 for(const key of keys.slice(1)){
  const r=await test(urlPrefix+encodeURIComponent(key));
  assert.equal(r.status,404,urlPrefix+key+' status '+r.status);
 }
 const publicVideo=await test(urlPrefix+'PUBLIC.mp4');
 assert.ok([200,206].includes(publicVideo.status),urlPrefix+publicVideo.status);
}
assert.equal((await test('/cover/'+spill.replace(/\.mp4$/,''))).status,404);
assert.equal((await test('/cover/'+pending.replace(/\.mp4$/,''))).status,404);

const partial=await test('/media/PUBLIC.mp4',makeEnv(),{Range:'bytes=0-7'});
assert.equal(partial.status,206);
assert.equal(partial.headers.get('content-range'),'bytes 0-7/8');
assert.deepEqual([...new Uint8Array(await partial.arrayBuffer())],[...mediaBytes]);

// Missing/corrupt manifests always fail closed; never leak an unregistered MP4.
for(const path of ['/api/files','/api/catalog','/api/metadata','/media/PUBLIC.mp4','/download/PUBLIC.mp4']){
 const bad=await test(path,makeEnv({get:async()=>null}));
 assert.equal(bad.status,503,path);
}
console.log('PASS VLS guest catalog, direct media, download, watch and Range privacy');
