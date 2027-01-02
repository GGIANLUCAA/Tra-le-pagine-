import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';

const source=readFileSync(new URL('../site/control-center-preview.worker.js',import.meta.url),'utf8');
const origin='https://render.example';
function worker(fetch){return runInNewContext(source.replace('export default','const WORKER =')+';WORKER;',{fetch,URL,Request,Response,Headers,Date,console});}
test('Production routes fail honestly when no backend is connected',async()=>{
  const w=worker(()=>{throw Error('must not call');});
  for(const path of ['/studio','/studio/','/studio.js','/studio.css','/api/session','/api/studio','/api/projects','/api/jobs/abc','/api/templates/monet/video']){
    const r=await w.fetch(new Request('https://studio.example'+path),{});
    assert.equal(r.status,503,path);assert.match((await r.json()).error,/non è ancora collegato/);
  }
});
test('Backend configuration requires an HTTPS origin without credentials or paths',async()=>{
  const w=worker(()=>{throw Error('must not call');});
  for(const value of ['http://render.example','https://user:secret@render.example','https://render.example/path','https://render.example/?key=x'])assert.equal((await w.fetch(new Request('https://studio.example/studio'),{STUDIO_PRODUCTION_ORIGIN:value})).status,503);
});
test('Media proxy preserves Range, cookies and streamed responses',async()=>{
  let called=0;
  const w=worker(async(request,options)=>{
    called++;assert.equal(request.url,origin+'/api/templates/monet/video');assert.equal(request.headers.get('Range'),'bytes=0-2');assert.equal(request.headers.get('Cookie'),'studio_session=private');assert.equal(options.redirect,'manual');
    return new Response(new Uint8Array([1,2,3]),{status:206,headers:{'Content-Range':'bytes 0-2/10','Content-Type':'video/mp4','Set-Cookie':'studio_session=test; Secure; HttpOnly'}});
  });
  const r=await w.fetch(new Request('https://studio.example/api/templates/monet/video',{headers:{Range:'bytes=0-2',Cookie:'studio_session=private'}}),{STUDIO_PRODUCTION_ORIGIN:origin});
  assert.equal(called,1);assert.equal(r.status,206);assert.equal(r.headers.get('Content-Range'),'bytes 0-2/10');assert.match(r.headers.get('Set-Cookie'),/Secure/);assert.match(r.headers.get('Cache-Control'),/private/);assert.deepEqual([...new Uint8Array(await r.arrayBuffer())],[1,2,3]);
});
test('Upload and render requests forward their body once to the fixed backend',async()=>{
  const w=worker(async(request)=>{
    assert.equal(request.method,'POST');assert.equal(request.headers.get('Origin'),'https://studio.example');assert.equal(new URL(request.url).origin,origin);assert.equal(request.headers.get('Authorization'),null);assert.equal(await request.text(),'original payload');
    return Response.json({id:'actual-job'},{status:202});
  });
  for(const path of ['/api/projects/upload','/api/projects/abc/render']){
    const r=await w.fetch(new Request('https://studio.example'+path,{method:'POST',headers:{Origin:'https://studio.example'},body:'original payload'}),{STUDIO_PRODUCTION_ORIGIN:origin});assert.equal(r.status,202);assert.equal((await r.json()).id,'actual-job');
  }
});
test('Existing control APIs remain read-only and do not enter the production proxy',async()=>{
  const w=worker(()=>{throw Error('must not call');});
  for(const path of ['/api/status','/api/check','/api/unlisted','/studio/other'])assert.equal((await w.fetch(new Request('https://studio.example'+path,{method:'POST'}),{STUDIO_PRODUCTION_ORIGIN:origin})).status,405);
  assert.equal((await w.fetch(new Request('https://studio.example/api/projects',{method:'DELETE'}),{STUDIO_PRODUCTION_ORIGIN:origin})).status,405);
});
test('Unavailable backend returns a visible error without creating a fake job',async()=>{
  const r=await worker(async()=>{throw Error('offline');}).fetch(new Request('https://studio.example/api/projects',{method:'POST',body:'{}'}),{STUDIO_PRODUCTION_ORIGIN:origin});
  assert.equal(r.status,502);assert.match((await r.json()).error,/non raggiungibile/);
});
