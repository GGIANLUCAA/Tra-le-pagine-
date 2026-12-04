import test from 'node:test';
import assert from 'node:assert/strict';
import {enrichPhoto,rankPhotos,dimensions,buildReviewQueue} from './photo-editorial-v1.mjs';
import {handlePhotos} from './photo-gallery-v1.mjs';
const sha='5969b3789b83725bbab52340371e5d5d0440d9e287496f722db1287e470b96f1';
const key='image-studio/v1/details/video/heade/frame-'+sha+'.jpg';
const idx='image-studio/v1/details-index/video-fixture.json';
const photo={id:sha,sha256:sha,technical_rank:99};
test('pilot evidence is qualitative; technical scores never become artistic rank',()=>{
 const historical='95c7f54364adafa4b07dfd4352a1c49799cb8e41621b40cdd48d05302502e47b';const x=enrichPhoto({id:historical,sha256:historical,technical_rank:99},null);assert.equal(x.editorial.state,'review');assert.equal(x.editorial_rank,null);assert.equal(x.publish_enabled,false);
 assert.equal(enrichPhoto({id:'missing',sha256:'missing',technical_rank:100},null).editorial,null);
});
test('validated review sidecar can rank but never authorize publication',()=>{
 const review={state:'approved',method:'visual-model',description:'fixture',evidence:'fixture',categories:['volti','invalid','volti'],scores:Object.fromEntries(dimensions.map(k=>[k,90])),rightsVerified:true};
 const x=enrichPhoto(photo,{schema:'artvision-photo-editorial-v1',reviews:{[sha]:review}});
 assert.equal(x.editorial_rank,90);assert.deepEqual(x.editorial.categories,['volti']);assert.equal(x.publish_enabled,false);
 assert.deepEqual(rankPhotos([x,enrichPhoto({id:'missing',sha256:'missing'},null)],'volti'),[x]);
 assert.deepEqual(rankPhotos([x],'wow'),[]);
});
test('private catalog and image endpoint; pagination cache and explicit refresh',async()=>{
 let lists=0,gets=0;
 const bucket={async list({prefix}){lists++;return {objects:[idx,key].filter(k=>k.startsWith(prefix)).map(key=>({key,uploaded:0})),truncated:false}},async get(k){gets++;if(k===idx)return {json:async()=>({items:[{key,sha256:sha,artist:'Heade',work:'Fixture work',title:'Fotogramma 1.0 s',accession:'video-fixture',output_dimensions:[720,1280],technical_rank:80}]})};if(k===key)return {body:'fixture jpg',size:11};return null}};
 const env={PHOTOS:bucket},req=(path,method='GET')=>new Request('https://example.test'+path,{method});
 assert.equal((await handlePhotos(req('/api/photos'),env,false)).status,401);assert.equal(lists+gets,0);
 assert.equal((await handlePhotos(req('/api/photos/image?id='+sha),env,false)).status,401);
 assert.equal((await handlePhotos(req('/api/photos','POST'),env,true)).status,405);
 const res=await handlePhotos(req('/api/photos'),env,true),data=await res.json();
 assert.equal(res.status,200);assert.equal(data.items.length,1);assert.equal(data.items[0].manifest_work,'Fixture work');assert.equal(data.items[0].work,'Hummingbird and Passionflowers');assert.equal(data.items[0].editorial.state,'candidate');assert.equal(data.items[0].editorial_rank,88);assert.ok(!('key' in data.items[0]));assert.equal(data.items[0].publish_enabled,false);assert.equal(res.headers.get('cache-control'),'private, no-store');
 const before=lists;assert.equal((await handlePhotos(req('/api/photos/image?id='+sha),env,true)).status,200);assert.equal(lists,before);
 assert.equal((await handlePhotos(req('/api/photos/image?id=unknown'),env,true)).status,404);
 await handlePhotos(req('/api/photos?refresh=1'),env,true);assert.ok(lists>before);
 assert.match(await (await handlePhotos(req('/foto'),env,false)).text(),/ArtVision Photo Studio/);
});

test('unverified individual artwork attribution and incomplete fidelity never yield full ranking',()=>{
 const id='cac1429311af73d88daa8f36da7e164b2c74255366b9f8ad0e4e3e8aed58315b';
 const x=enrichPhoto({id,sha256:id,artist:'Jacek Malczewski',work:'Opera specifica da verificare'},null);
 assert.equal(x.attribution_pending,true);
 assert.equal(x.editorial.attributionCandidate.work,'Melancholia');
 assert.equal(x.editorial.attributionCandidate.status,'candidate');
 assert.equal(x.editorial.scores.fidelity,null);
 assert.equal(x.editorial_rank,null);
 assert.equal(x.publish_enabled,false);
 const other='141ac481132146ebf5f4563f09ff7adb32b24f15e7d6eae64a8f0a7ea6b7176e';
 const y=enrichPhoto({id:other,sha256:other,artist:'Jacek Malczewski',work:'Opera specifica da verificare'},null);
 assert.equal(y.editorial.attributionCandidate,null);
 assert.equal(y.editorial.state,'review');
});

test('paged catalog uses bounded manifest reads and exact image lookup without global scan',async()=>{
 const objects=Array.from({length:10},(_,i)=>'image-studio/v1/details-index/video-'+i+'.json');
 const manifest=objects[0],member={key,sha256:sha,artist:'Heade',work:'Fixture work',title:'Frame',accession:'video-fixture'};
 let calls=[];
 const bucket={
  async list(p){calls.push(['list',p]);assert.equal(p.limit,8);return {objects:(p.cursor?objects.slice(8):objects.slice(0,8)).map(key=>({key})),truncated:!p.cursor,cursor:!p.cursor?'next':undefined}},
  async get(k){calls.push(['get',k]);if(k===manifest)return {size:300,json:async()=>({items:[member]})};if(objects.includes(k))return {size:30,json:async()=>({items:[]})};if(k===key)return {body:'fixture jpg',size:11};return null}
 };
 const env={PHOTOS:bucket},req=p=>new Request('https://example.test'+p);
 const res=await handlePhotos(req('/api/photos?page=1&kind=details'),env,true),data=await res.json();
 assert.equal(res.status,200);assert.equal(data.next_cursor,'next');assert.equal(data.indexed_only,true);assert.equal(data.items.length,1);assert.equal(data.items[0].manifest_ref,manifest);assert.ok(!('key' in data.items[0]));assert.ok(calls.length<=11);
 calls=[];const imagePath='/api/photos/image?id='+sha+'&manifest='+encodeURIComponent(manifest);
 assert.equal((await handlePhotos(req(imagePath),env,false)).status,401);assert.equal(calls.length,0);
 assert.equal((await handlePhotos(req(imagePath),env,true)).status,200);assert.deepEqual(calls,[['get',manifest],['get',key]]);
 calls=[];assert.equal((await handlePhotos(req('/api/photos/image?id='+'0'.repeat(64)+'&manifest='+encodeURIComponent(manifest)),env,true)).status,404);assert.deepEqual(calls,[['get',manifest]]);
 calls=[];assert.equal((await handlePhotos(req('/api/photos/image?id='+sha+'&manifest=unrelated.json'),env,true)).status,404);assert.equal(calls.length,0);
 const next=await (await handlePhotos(req('/api/photos?page=1&kind=details&cursor=next'),env,true)).json();assert.equal(next.next_cursor,null);assert.equal(next.items.length,0);
 assert.equal((await handlePhotos(req('/api/photos?page=1&kind=wrong'),env,true)).status,400);
});

test('verified visual match creates bilingual private draft but never allows publication',()=>{
 const x=enrichPhoto({id:sha,sha256:sha,work:'Opera specifica da identificare',artist:'Martin Johnson Heade'},null);
 assert.equal(x.work,'Hummingbird and Passionflowers');assert.equal(x.attribution_status,'visual_match');assert.equal(x.attribution_pending,false);assert.equal(x.editorial_rank,88);assert.equal(x.editorial.rightsVerified,false);
 assert.equal(x.social_draft.photo_sha256,sha);assert.equal(x.social_draft.publish_enabled,false);assert.equal(x.social_draft.publication_status,'HOLD');assert.ok(x.social_draft.it&&x.social_draft.en&&x.social_draft.alt_it&&x.social_draft.alt_en);
 assert.equal(x.publish_enabled,false);
 const y=enrichPhoto({id:'unmatched',sha256:'unmatched',work:'Unknown'},null);assert.equal(y.social_draft,null);
});

test('review queue prioritizes candidates and distributes work among source videos',()=>{
 const make=(n,group,extra={})=>({id:String(n).padStart(64,'0'),source_video:group,technical_rank:10,...extra});
 const a=make(1,'A',{editorial:{state:'candidate'}}),b=make(2,'A',{technical_rank:99}),d=make(3,'B'),e=make(4,'C',{editorial:{state:'exclude'}}),f=make(5,'D',{attribution_status:'visual_match',editorial_rank:88,social_draft:{it:'ready'}}),g=make(6,'B',{technical_rank:1});
 const rows=[a,b,d,e,f,g,a];
 const queue=buildReviewQueue(rows,24);
 assert.deepEqual(queue.map(x=>x.id),[a.id,d.id,b.id,g.id]);
 assert.ok(queue.every(x=>x.publication_status==='HOLD'));
 assert.deepEqual(buildReviewQueue(rows,2).map(x=>x.id),[a.id,d.id]);
 assert.deepEqual(buildReviewQueue(rows,0),[]);
 assert.deepEqual(buildReviewQueue(rows.reverse(),24),queue);
});

test('private per-manifest reviews override only matching photo rows without changing original manifests',async()=>{
 const id='1'.repeat(64),other='2'.repeat(64),manifest='image-studio/v1/details-index/video-test.json';
 const makeRow=sha256=>({sha256,key:'image-studio/v1/details/video/test/frame-'+sha256+'.jpg',artist:'Test',work:'Opera specifica da verificare'});
 const localKey='image-studio/v1/editorial/by-manifest/video-test.json';
 const review={state:'candidate',method:'visual-model',description:'Verified detail fixture',evidence:'Fixture visual review',categories:['dettagli'],scores:Object.fromEntries(dimensions.map(k=>[k,81]))};
 const doc={schema:'artvision-photo-editorial-v1',manifest_ref:manifest,reviews:{[id]:review,[other]:review}};
 let wrong=false;
 const bucket={async list(){return {objects:[{key:manifest}],truncated:false}},async get(k){if(k===manifest)return {size:500,json:async()=>({items:[makeRow(id)]})};if(k===localKey)return {size:500,json:async()=>({...doc,manifest_ref:wrong?'invalid':manifest})};return null}};
 const req=new Request('https://example.test/api/photos?page=1&kind=details');
 const a=await (await handlePhotos(req,{PHOTOS:bucket},true)).json();
 assert.equal(a.items.length,1);assert.equal(a.items[0].editorial_rank,81);assert.equal(a.items[0].publish_enabled,false);
 wrong=true;const b=await (await handlePhotos(req,{PHOTOS:bucket},true)).json();
 assert.equal(b.items.length,1);assert.equal(b.items[0].editorial,null);assert.ok(b.warnings.length);
});


test('catalog rejects truncated, mismatched and non-string SHA identities in both paths',async()=>{
 const manifest='image-studio/v1/details-index/video-sha-test.json';
 const digest='a'.repeat(63)+'b',good='image-studio/v1/details/video/test/frame-'+digest+'.jpg';
 const make=(key,sha256)=>({key,sha256,artist:'Test',work:'Fixture'});
 const members=[make(good,digest),make(good,digest.slice(-8)),make(good,'b'),make(good,123),make(good,'0'.repeat(64)),make(good,digest.toUpperCase())];
 const bucket={async list({prefix}){return {objects:[manifest,good].filter(key=>key.startsWith(prefix)).map(key=>({key,uploaded:0})),truncated:false}},async get(k){if(k===manifest)return {size:500,json:async()=>({items:members})};if(k===good)return {body:'fixture jpg',size:11};return null}};
 const env={PHOTOS:bucket},req=p=>new Request('https://example.test'+p);
 for(const path of ['/api/photos?page=1&kind=details','/api/photos?refresh=1']){
  const res=await handlePhotos(req(path),env,true);assert.equal(res.status,200);const data=await res.json();assert.deepEqual(data.items.map(x=>x.id),[digest]);
 }
 assert.equal((await handlePhotos(req('/api/photos/image?id=b'),env,true)).status,404);
 assert.equal((await handlePhotos(req('/api/photos/image?id='+digest+'&manifest='+encodeURIComponent(manifest)),env,true)).status,200);
});


test('damaged manifest rows do not hide healthy siblings or break sorting',async()=>{
 const manifest='image-studio/v1/details-index/video-malformed.json';
 const make=(sha256,metadata={})=>({key:'image-studio/v1/details/video/test/frame-'+sha256+'.jpg',sha256,artist:'Test',work:'Fixture',...metadata});
 const a=make('a'.repeat(64),{artist:{bad:true},work:42,title:[],output_dimensions:'invalid',technical_rank:'99'}),b=make('b'.repeat(64));
 const members=[null,a,[],42,b],keys=[manifest,a.key,b.key];
 const bucket={async list({prefix}){return {objects:keys.filter(key=>key.startsWith(prefix)).map(key=>({key,uploaded:0})),truncated:false}},async get(k){if(k===manifest)return {size:500,json:async()=>({items:members})};if(keys.includes(k))return {body:'fixture jpg',size:11};return null}};
 const env={PHOTOS:bucket},req=p=>new Request('https://example.test'+p);
 for(const path of ['/api/photos?page=1&kind=details','/api/photos?refresh=1']){
  const res=await handlePhotos(req(path),env,true);assert.equal(res.status,200);const data=await res.json();assert.deepEqual(data.items.map(x=>x.id).sort(),[a.sha256,b.sha256]);const row=data.items.find(x=>x.id===a.sha256);assert.equal(row.artist,'');assert.equal(row.work,'');assert.deepEqual(row.dimensions,[]);assert.equal(row.technical_rank,null);assert.equal(row.publish_enabled,false);
 }
 assert.equal((await handlePhotos(req('/api/photos/image?id='+b.sha256+'&manifest='+encodeURIComponent(manifest)),env,true)).status,200);
});


test('gallery scrolls automatically in bounded batches without replacing existing cards',async()=>{
 const req=p=>new Request('https://example.test'+p),env={};
 const html=await (await handlePhotos(req('/foto'),env,false)).text();
 assert.doesNotMatch(html,/Mostra altre fotografie/);assert.match(html,/id="scrollSentinel"/);
 const client=await (await handlePhotos(req('/assets/photo-gallery-v1.js'),env,false)).text();
 class Element{
  constructor(){this.children=[];this.dataset={};this.hidden=false;this.value='';this.open=false;this.textContent='';this.isConnected=true;}
  get childElementCount(){return this.children.length}
  append(...a){this.children.push(...a)}
  replaceChildren(...a){this.children=a}
  setAttribute(){}
  removeAttribute(){}
 }
 const nodes=new Map(),document={getElementById(id){if(!nodes.has(id))nodes.set(id,new Element());return nodes.get(id)},createElement(){return new Element()}};
 document.getElementById('gallery').hidden=true;
 const observers=[];class IntersectionObserver{
  constructor(fn,options){this.fn=fn;this.options=options;this.targets=new Set();observers.push(this)}
  observe(target){this.targets.add(target)}unobserve(target){this.targets.delete(target)}disconnect(){this.targets.clear()}
  hit(target){if(this.targets.has(target))this.fn([{target,isIntersecting:true}])}
 }
 const rows=Array.from({length:110},(_,i)=>({id:i.toString(16).padStart(64,'0'),artist:'Fixture',work:'Work',title:'Photo '+i,type:'photo'}));
 rows.push({id:'f'.repeat(64),artist:'Fixture',work:'Work',title:'Rejected fixture',type:'photo',editorial:{state:'exclude',categories:[]}});
 for(const [i,n] of [[0,94],[1,82],[2,62]])rows[i].editorial={state:'review',categories:[],scores:{beauty:n,emotion:n,quality:n,originality:n}};
 const localStorage={getItem(){return null},setItem(){}};
 const fetch=async path=>({ok:true,status:200,json:async()=>({items:path.includes('kind=works')?rows:[],warnings:[],next_cursor:null})});
 new Function('document','IntersectionObserver','localStorage','fetch','Option','location',client)(document,IntersectionObserver,localStorage,fetch,Element,{hostname:'example.test'});
 await new Promise(resolve=>setImmediate(resolve));
 const grid=document.getElementById('grid'),sentinel=document.getElementById('scrollSentinel'),scroll=observers.find(o=>o.options.rootMargin==='360px');
 assert.equal(grid.childElementCount,48);assert.equal(sentinel.hidden,false);const first=grid.children[0];
 document.getElementById('viewer').open=true;scroll.hit(sentinel);assert.equal(grid.childElementCount,48);
 document.getElementById('viewer').open=false;document.getElementById('viewer').onclose();scroll.hit(sentinel);
 assert.equal(grid.childElementCount,96);assert.equal(grid.children[0],first);scroll.hit(sentinel);
 assert.equal(grid.childElementCount,110);assert.equal(grid.children[0],first);assert.equal(sentinel.hidden,true);assert.equal(scroll.targets.size,0);
 const original=grid.children.slice(),button=first.children[1].children.at(-1).children[0];
 button.onclick();assert.equal(grid.childElementCount,110);assert.ok(grid.children.every((x,i)=>x===original[i]));assert.equal(first.className,'tile selected');assert.equal(button.textContent,'✓ Selezionata');assert.equal(document.getElementById('selectedCount').textContent,'1 selezionate');assert.equal(document.getElementById('export').disabled,false);
 document.getElementById('clear').onclick();assert.ok(grid.children.every((x,i)=>x===original[i]));assert.equal(first.className,'tile');assert.equal(button.textContent,'Seleziona');assert.equal(document.getElementById('export').disabled,true);
 button.onclick();document.getElementById('only').onclick();assert.equal(grid.childElementCount,1);grid.children[0].children[1].children.at(-1).children[0].onclick();assert.equal(grid.childElementCount,0);document.getElementById('only').onclick();
 document.getElementById('q').value='Photo 1';document.getElementById('q').oninput();assert.equal(grid.childElementCount,21);assert.equal(sentinel.hidden,true);
 document.getElementById('q').value='';document.getElementById('q').oninput();const editorial=document.getElementById('editorial');editorial.value='exclude';editorial.oninput();assert.equal(grid.childElementCount,1);const rejected=grid.children[0].children[1].children.at(-1).children[0];assert.equal(rejected.disabled,true);rejected.onclick();assert.equal(document.getElementById('export').disabled,true);editorial.value='';editorial.oninput();assert.equal(grid.childElementCount,48);
 for(const [tier,count] of [['quality-top',1],['quality-beautiful',1],['quality-mediocre',1],['quality-bad',1],['quality-unrated',48]]){editorial.value=tier;editorial.oninput();assert.equal(grid.childElementCount,count,tier)}
});


test('invalid global editorial schema cannot be promoted by valid local sidecar',async()=>{
 const manifest='image-studio/v1/details-index/video-schema-guard.json',local='image-studio/v1/editorial/by-manifest/video-schema-guard.json',global='image-studio/v1/editorial/photo-studio-v1.json';
 const ids=['a','b','c'].map(x=>x.repeat(64)),members=ids.map(sha256=>({sha256,key:'image-studio/v1/details/video/test/frame-'+sha256+'.jpg',artist:'Fixture',work:'Fixture'}));
 const review={state:'candidate',method:'visual-model',description:'Fixture only',evidence:'Fixture only',categories:['dettagli'],scores:Object.fromEntries(dimensions.map(k=>[k,81]))};
 let globalSchema='invalid-schema';
 const bucket={async list(){return {objects:[{key:manifest}],truncated:false}},async get(k){if(k===manifest)return {size:500,json:async()=>({items:members})};if(k===global)return {size:500,json:async()=>({schema:globalSchema,reviews:{[ids[0]]:review,[ids[2]]:review}})};if(k===local)return {size:500,json:async()=>({schema:'artvision-photo-editorial-v1',manifest_ref:manifest,reviews:{[ids[1]]:review}})};return null}};
 const req=new Request('https://example.test/api/photos?page=1&kind=details');
 let d=await (await handlePhotos(req,{PHOTOS:bucket},true)).json();
 assert.equal(d.items.length,3);assert.equal(d.items.find(x=>x.id===ids[0]).editorial,null);assert.equal(d.items.find(x=>x.id===ids[2]).editorial,null);assert.equal(d.items.find(x=>x.id===ids[1]).editorial_rank,81);assert.ok(d.warnings.length);assert.ok(d.items.every(x=>x.publish_enabled===false));
 globalSchema='artvision-photo-editorial-v1';d=await (await handlePhotos(req,{PHOTOS:bucket},true)).json();assert.ok(d.items.every(x=>x.editorial_rank===81));assert.deepEqual(d.warnings,[]);
});


test('gallery remembers only accepted access and forgets it on denial or logout',async()=>{
 const req=p=>new Request('https://example.test'+p),env={};
 const client=await (await handlePhotos(req('/assets/photo-gallery-v1.js'),env,false)).text();
 class Element{
  constructor(){this.children=[];this.dataset={};this.hidden=false;this.value='';this.open=false;this.textContent='';this.isConnected=true;}
  get childElementCount(){return this.children.length} append(...a){this.children.push(...a)} replaceChildren(...a){this.children=a} setAttribute(){} removeAttribute(){}
 }
 const store=new Map(),storage={getItem:k=>store.get(k)??null,setItem:(k,v)=>store.set(k,v),removeItem:k=>store.delete(k)};
 class IO{observe(){}unobserve(){}disconnect(){}}
 const boot=()=>{const nodes=new Map(),document={getElementById(id){if(!nodes.has(id))nodes.set(id,new Element());return nodes.get(id)},createElement(){return new Element()}};const $=id=>document.getElementById(id);$('gallery').hidden=true;const fetch=async(p,o)=>{const ok=o.headers.Authorization==='Bearer accepted-fixture';return {ok,status:ok?200:401,json:async()=>({items:[],warnings:[],next_cursor:null})}};new Function('document','IntersectionObserver','localStorage','fetch','Option','location',client)(document,IO,storage,fetch,Element,{hostname:'example.test'});return $};
 const settle=()=>new Promise(resolve=>setImmediate(resolve));let $=boot();await settle();assert.equal(store.has('vlsAdmin'),false);assert.equal($('gallery').hidden,true);
 $('key').value='wrong-fixture';$('login').onsubmit({preventDefault(){}});await settle();assert.equal(store.has('vlsAdmin'),false);
 $('key').value='accepted-fixture';$('login').onsubmit({preventDefault(){}});await settle();assert.equal(store.get('vlsAdmin'),'accepted-fixture');assert.equal($('gallery').hidden,false);
 $=boot();await settle();assert.equal($('gallery').hidden,false);$('logout').onclick();assert.equal(store.has('vlsAdmin'),false);assert.equal($('gallery').hidden,true);
 store.set('vlsAdmin','revoked-fixture');$=boot();await settle();assert.equal(store.has('vlsAdmin'),false);assert.equal($('gate').hidden,false);
});

test('link access is confined to the exact gallery preview host and read-only routes',async()=>{
 const preview='https://photo-studio-review-preview-video-library-studio.600led.workers.dev',other='https://video-library-studio.600led.workers.dev';
 const manifest='image-studio/v1/details-index/video-link-access.json',id='e'.repeat(64),key='image-studio/v1/details/video/test/frame-'+id+'.jpg';
 const bucket={async list({prefix}){return {objects:[manifest,key].filter(k=>k.startsWith(prefix)).map(key=>({key,uploaded:0})),truncated:false}},async get(k){if(k===manifest)return {size:300,json:async()=>({items:[{key,sha256:id,artist:'Fixture',work:'Fixture'}]})};if(k===key)return {body:'fixture jpg',size:11};return null}};
 const env={PHOTOS:bucket},get=(host,path,method='GET')=>handlePhotos(new Request(host+path,{method}),env,false);
 const r=await get(preview,'/api/photos?page=1&kind=details');assert.equal(r.status,200);const d=await r.json();assert.equal(d.items[0].id,id);assert.equal(d.items[0].publish_enabled,false);assert.ok(!('key' in d.items[0]));
 const img='/api/photos/image?id='+id+'&manifest='+encodeURIComponent(manifest);assert.equal((await get(preview,img)).status,200);assert.equal((await get(other,img)).status,401);
 assert.equal((await get(preview,'/api/photos','POST')).status,405);assert.equal((await get(preview,'/api/admin')).status,404);
 assert.equal((await get(other,'/api/photos')).status,401);assert.equal((await get(preview+'.example.org','/api/photos')).status,401);
 assert.match(await (await get(preview,'/foto')).text(),/noindex,nofollow,noarchive/);
});
