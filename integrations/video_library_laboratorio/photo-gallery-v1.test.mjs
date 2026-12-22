import test from 'node:test';
import assert from 'node:assert/strict';
import {handlePhotos} from './photo-gallery-v1.mjs';

function fixture(){
  const sha='a'.repeat(64), key='image-studio/v1/details/video/test/frame-'+sha+'.jpg', idx='image-studio/v1/details-index/test.json';
  const calls={list:0,index:0,image:0}, flags={bad:false,deleted:false};
  const bucket={
    async list({prefix}){calls.list++;return {objects:prefix==='image-studio/v1/details-index/'?[{key:idx,uploaded:1}]:prefix==='image-studio/v1/details/'&&!flags.deleted?[{key}]:[],truncated:false};},
    async get(k){if(k===idx){calls.index++;if(flags.bad)throw Error('bad');return {json:async()=>({items:[{key,sha256:sha,artist:'A',work:'W',title:'T'}]})};}calls.image++;return flags.deleted?null:{body:'jpg',size:3};}
  };
  return {sha,calls,flags,get:(p,auth=true)=>handlePhotos(new Request('https://test.invalid'+p),{PHOTOS:bucket},auth)};
}
test('private routes never read R2 before authorization and invalid IDs do not scan',async()=>{
  const {sha,calls,get}=fixture();
  assert.equal((await get('/api/photos',false)).status,401);
  assert.equal((await get('/api/photos/image?id='+sha,false)).status,401);
  assert.equal((await get('/api/photos/image?id=x')).status,404);
  assert.deepEqual(calls,{list:0,index:0,image:0});
});
test('48 warm image requests use cached metadata; refresh explicitly rescans',async()=>{
  const {sha,calls,get}=fixture();
  const response=await get('/api/photos'), data=await response.json();
  assert.equal(data.items.length,1);assert.equal('key' in data.items[0],false);
  assert.equal(response.headers.get('cache-control'),'private, no-store');
  const before={...calls};
  for(let i=0;i<48;i++)assert.equal((await get('/api/photos/image?id='+sha)).status,200);
  assert.equal(calls.list,before.list);assert.equal(calls.index,before.index);assert.equal(calls.image,48);
  await get('/api/photos?refresh=1');assert.equal(calls.list,before.list*2);
});
test('deletion never serves stale image; incomplete catalogs are not cached',async()=>{
  const {sha,calls,flags,get}=fixture();
  await get('/api/photos');flags.deleted=true;
  assert.equal((await get('/api/photos/image?id='+sha)).status,404);
  flags.bad=true;
  const response=await get('/api/photos?refresh=1');
  assert.equal((await response.json()).warnings.length,1);
  const before=calls.index;flags.bad=false;
  await get('/api/photos');assert.equal(calls.index,before+1);
});
test('browser code parses',async()=>{
  const {get}=fixture();
  const js=await (await get('/assets/photo-gallery-v1.js',false)).text();
  assert.doesNotThrow(()=>new Function(js));
});

test('historical observations and unreviewed photos never acquire invented scores or publication approval',async()=>{
  const {editorialFor,CATEGORY_LABELS}=await import('./photo-editorial-pilot-v1.mjs');
  const reviewed=editorialFor('5969b3789b83725bbab52340371e5d5d0440d9e287496f722db1287e470b96f1');
  assert.equal(reviewed.status,'candidate');
  assert.ok(reviewed.categories.includes('paesaggi_natura'));
  assert.ok(reviewed.categories.every(x=>x in CATEGORY_LABELS));
  assert.equal(reviewed.publicationApproved,false);
  assert.ok(Object.values(reviewed.scores).every(x=>x===null));
  const unknown=editorialFor('f'.repeat(64));
  assert.equal(unknown.status,'unreviewed');
  assert.deepEqual(unknown.categories,[]);
  assert.equal(unknown.confidence,null);
  assert.equal(unknown.rightsStatus,'unverified');
  assert.equal(unknown.publicationApproved,false);
  const {get}=fixture();
  const data=await (await get('/api/photos')).json();
  assert.equal(data.items[0].editorial.status,'unreviewed');
  assert.equal(data.items[0].editorial.publicationApproved,false);
});
