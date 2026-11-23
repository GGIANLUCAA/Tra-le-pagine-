import assert from 'node:assert/strict';
import {JSDOM,VirtualConsole} from '/tmp/vls-editorial-ui/node_modules/jsdom/lib/api.js';
import worker from '../integrations/video_library_laboratorio/workspace-base.mjs';

const SITE='https://video-library-studio.600led.workers.dev';
const key='PUBLIC.mp4';
const metadata={
 'PUBLIC.mp4':{duration:72.5,width:1080,height:1920,cover:'PUBLIC.jpg'},
 'HIDDEN.mp4':{duration:60},'DELETED.mp4':{duration:60}
};
const manage={'PUBLIC.mp4':{title:'The Painting & Its Mystery',description:'A documented painting film',category:'ArtVision'},'HIDDEN.mp4':{hidden:true}};
const deleted={'DELETED.mp4':{reason:'owner-deleted'}};
const records={'catalog/info.json':metadata,'catalog/manage.json':manage,'catalog/deleted.json':deleted};
const existing=new Set(['PUBLIC.mp4','HIDDEN.mp4','DELETED.mp4','PUBLIC.jpg']);
const env=(overrides={})=>({VIDEOS:{
  get:async name=>name in records?{json:async()=>records[name]}:null,
  head:async name=>existing.has(name)?{size:1256789}:null,
  ...overrides
}});
const page=async(name,e=env())=>worker.fetch(new Request(SITE+'/watch/'+encodeURIComponent(name)),e);

const response=await page(key);
assert.equal(response.status,200);
assert.match(response.headers.get('content-type'),/html/);
assert.match(response.headers.get('cache-control'),/no-store/);
const html=await response.text();
for(const expected of ['The Painting &amp; Its Mystery','id="materiali"','id="copyPrompt"','id="openGpt"','id="studio"','id="zip"','/media/PUBLIC.mp4','/download/PUBLIC.mp4','/cover/PUBLIC']){
 assert(html.includes(expected),'Watch page missing '+expected);
}
assert(!html.includes('PRIVATE_POST_UNIQUE'),'Never render private editorial text into guest HTML');

for(const privateKey of ['HIDDEN.mp4','DELETED.mp4','UNREGISTERED.mp4']){
 assert.equal((await page(privateKey)).status,404,privateKey);
}
assert.equal((await page(key,env({get:async()=>null}))).status,503);

let copied='',postCount=0,calls=[];
const errs=[],vc=new VirtualConsole();vc.on('jsdomError',e=>errs.push(e.message));
const dom=new JSDOM(html,{url:SITE+'/watch/PUBLIC.mp4',runScripts:'dangerously',pretendToBeVisual:true,virtualConsole:vc,beforeParse(w){
  w.localStorage.setItem('vlsAdmin','a'.repeat(64));
  Object.defineProperty(w.navigator,'clipboard',{value:{writeText:async x=>{copied=x}}});
  w.open=()=>null;
  w.fetch=async(url,opts={})=>{
   calls.push({url:String(url),auth:opts.headers?.Authorization});
   assert.equal(opts.headers?.Authorization,'Bearer '+'a'.repeat(64));
   if(String(url).startsWith('/api/editorial?'))return {ok:true,json:async()=>({
    generated:false,record:{shortDescription:'Film sul dipinto',facebook:'PRIVATE_POST_UNIQUE',instagram:'IG testo',tiktok:'',youtube:'',script:'Copione autentico di esempio',storyboard:'Scena iniziale',musicTitle:'Example Track',musicAuthor:'Compositore da verificare',rightsStatus:'da_verificare',publicationStatus:'bozza'},socialSources:{facebook:{kind:'saved',label:'Post salvato nel dossier — da revisionare'}},metadata:{key:'PUBLIC.mp4',version:'final',size:1256789,duration:72.5,width:1080,height:1920,available:true},
    missing:['musica da verificare'],assets:[{name:'CREDITI ORIGINALI.txt',size:200}]
   })};
   if(String(url)==='/api/social-package-link'){postCount++;return {ok:true,json:async()=>({url:SITE+'/api/social-package?key=PUBLIC.mp4&mode=light&sig=test'})}};
   throw Error('unexpected URL '+url);
  };
}});
await new Promise(r=>setTimeout(r,70));
const d=dom.window.document;
assert(d.getElementById('materiali').textContent.includes('PRIVATE_POST_UNIQUE'));
assert.equal(d.querySelectorAll('#materiali details.group').length,4,'All dossier categories should be grouped');
assert.equal(d.querySelectorAll('#materiali details.group .field').length,48,'Every supported editorial field should be available');
assert(d.getElementById('materiali').textContent.includes('Post salvato nel dossier'),'Social provenance missing');
assert(d.getElementById('technical').textContent.includes('72.5'),'Original technical metadata should be shown');

assert(d.getElementById('missing').textContent.includes('YouTube'));
assert(d.getElementById('missing').textContent.includes('musica da verificare'));
assert(d.getElementById('allegati').textContent.includes('CREDITI ORIGINALI.txt'));
assert(d.getElementById('studio').href.endsWith('/?dossier=PUBLIC.mp4'));
assert(!d.getElementById('zip').hidden);
assert(!d.getElementById('zipFull').hidden,'Owner must have an option for full MP4 ZIP');
assert(!d.getElementById('copyDossier').hidden,'Full dossier JSON should be available to owner');
d.getElementById('copyDossier').click();await new Promise(r=>setTimeout(r,20));
const exported=JSON.parse(copied);assert.equal(exported.schema,'video-library-full-dossier-v1');assert.equal(exported.record.facebook,'PRIVATE_POST_UNIQUE');assert.equal(exported.metadata.size,1256789);assert.equal(exported.assets[0].name,'CREDITI ORIGINALI.txt');assert(exported.missing.some(x=>x.startsWith('YouTube')));

d.getElementById('copyPrompt').click();
await new Promise(r=>setTimeout(r,20));
assert(copied.includes('PUBLIC.mp4')&&copied.includes('PRIVATE_POST_UNIQUE'),'GPT prompt must include correct existing dossier');
assert(copied.includes('Se testi social originali non si trovano'),'GPT prompt must specify recreation fallback');
assert(!copied.includes('licenze verificate'),'No rights fabricated');
assert.equal(postCount,0,'ZIP should not be requested automatically');
assert.equal(calls.filter(x=>x.url.startsWith('/api/editorial?')).length,1);
assert.equal(errs.length,0,'Browser runtime errors '+errs.join('; '));
dom.window.close();
console.log('PASS: watch dossier, owner-only social texts, missing fields, assets, GPT prompt and guest safety');
