import test from 'node:test';
import assert from 'node:assert/strict';
import {handleArtMotion,keyInfo,zipEntries} from './artmotion-gallery-v1.mjs';
const hash='a'.repeat(64), key='artmotion/archive/renoir-meadow-v1/'+hash+'.zip';
const req=p=>new Request('https://studio.example'+p);
test('rejects denied, malformed and traversal archive keys',()=>{
 assert.equal(keyInfo(key).id,'renoir-meadow-v1');
 for(const k of ['hooch-leisure-v1','tissot-tea-v1','../x'])assert.equal(keyInfo('artmotion/archive/'+k+'/'+hash+'.zip'),null);
});
test('private routes require owner authentication before accessing storage',async()=>{
 const env={PHOTOS:{list(){throw Error('must not access')}}};
 for(const p of ['/api/artmotion','/api/artmotion/media?key='+encodeURIComponent(key)+'&part=video'])assert.equal((await handleArtMotion(req(p),env,false)).status,401);
});
test('lists verified archive paths only and excludes rejected entries',async()=>{
 const env={PHOTOS:{list:async()=>({objects:[{key,size:10,uploaded:'2026-12-03'},{key:'artmotion/archive/tissot-tea-v1/'+hash+'.zip',size:10},{key:'unrelated',size:10}],truncated:false})}};
 const r=await handleArtMotion(req('/api/artmotion'),env,true);
 assert.equal(r.status,200);assert.equal((await r.json()).items.length,1);
});
test('does not expose malformed ZIP or wrong hash',async()=>{
 const env={PHOTOS:{get:async()=>({size:3,arrayBuffer:async()=>new Uint8Array([1,2,3]).buffer})}};
 const r=await handleArtMotion(req('/api/artmotion/media?key='+encodeURIComponent(key)+'&part=video'),env,true);
 assert.equal(r.status,422);assert.throws(()=>zipEntries(new Uint8Array(30)));
});
test('read-only gallery shell contains no archive keys or credentials',async()=>{
 const r=await handleArtMotion(req('/artmotion'),{},false);
 assert.equal(r.status,200);assert.match(r.headers.get('content-security-policy'),/media-src blob:/);
 assert.doesNotMatch(await r.text(),/artmotion\/archive\//);
 assert.equal((await handleArtMotion(new Request('https://studio.example/api/artmotion',{method:'POST'}),{},true)).status,405);
});

test('plays exact pre-existing GitHub archive, never regenerates', {skip:!process.env.ARTMOTION_FIXTURE}, async()=>{
 const {readFile}=await import('node:fs/promises');
 const {createHash}=await import('node:crypto');
 const bytes=await readFile(process.env.ARTMOTION_FIXTURE);
 const digest=createHash('sha256').update(bytes).digest('hex');
 const exact='artmotion/archive/chase-10470-v1/'+digest+'.zip';
 const env={PHOTOS:{get:async k=>k===exact?{size:bytes.length,arrayBuffer:async()=>bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength)}:null}};
 for(const [part,type,hash] of [['source','image/jpeg',null],['video','video/mp4','1f873e7188be0536f9d7972fc1406abe74c52d4d11f1881b87a3154fed75ccae']]){
   const res=await handleArtMotion(req('/api/artmotion/media?key='+encodeURIComponent(exact)+'&part='+part),env,true);
   assert.equal(res.status,200);assert.equal(res.headers.get('content-type'),type);
   const payload=Buffer.from(await res.arrayBuffer());
   assert.ok(payload.length>1000);
   if(hash)assert.equal(createHash('sha256').update(payload).digest('hex'),hash);
 }
});
