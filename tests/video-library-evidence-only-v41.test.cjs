const fs=require('node:fs'),assert=require('node:assert/strict');
const source=fs.readFileSync('site/video-library-editorial-core.js','utf8');
const from=source.indexOf('// Empty means unverified:');
const to=source.indexOf('/* V35:',from);
assert(from>0&&to>from,'Evidence-only template must exist');
const template=Function('m','EDITORIAL_SCHEMA_VERSION',source.slice(from,to)+';return edTemplate(m);');
const actual=template({key:'ARTVISION_CARAVAGGIO_CINEMA_V6.mp4',title:'Caravaggio — video d’arte',genre:'Artisti e pittura',description:'Percorso audiovisivo nelle opere e nello stile di Caravaggio.',duration:53.3,width:1080,height:1920,size:24518000,available:true},1);
assert.equal(actual.hook,'','Do not fill generic hooks');
assert.equal(actual.hashtags,'','Do not pretend generic tags are curated');
assert.equal(actual.facebook,'');
assert.equal(actual.instagram,'');
assert.equal(actual.shortDescription,'','Reject catalog generic description');
assert.equal(actual.masterRef,'ARTVISION_CARAVAGGIO_CINEMA_V6.mp4');
assert.match(actual.technicalNotes,/53.3 secondi/);
assert.match(actual.technicalNotes,/1080 × 1920/);
assert.equal(actual.rightsStatus,'da_verificare');
assert.equal(actual.publicationStatus,'bozza');
const specific=template({key:'TEST.mp4',genre:'Arte',title:'Un quadro',description:'Una figura sola davanti al mare.',available:true},1);
assert.equal(specific.shortDescription,'Una figura sola davanti al mare.');
const offline=template({key:'gpt:TEST.mp4',genre:'Arte',title:'Offline',available:false},1);
assert.equal(offline.masterRef,'');
assert.equal(offline.technicalNotes,'');
assert(source.includes('Testo NUOVO da ricerca storico-artistica'),'Must label new research drafts');
assert(source.includes('Testo ORIGINALE recuperato dal pacchetto'),'Must distinguish genuine originals');
const data=JSON.parse(fs.readFileSync('data/editorial/artvision_social_drafts_20261123.json','utf8'));
assert.equal(data.entries.length,10);
for(const rec of data.entries) {
 assert.match(rec.key,/^[\w ().-]+\.mp4$/i);
 assert(rec.sourceEvidence.includes('https://'),'Artwork source URL required');
 for(const [p,min] of Object.entries({facebook:40,instagram:25,tiktok:12,youtube:40})){
  const words=rec[p].replace(/#[^\s]+/g,' ').trim().split(/\s+/).filter(Boolean).length;
  assert(words>=min,rec.key+' '+p+' too short');
 }
 assert.equal(new Set(['facebook','instagram','tiktok','youtube'].map(p=>rec[p])).size,4);
}
console.log('PASS V41: no synthetic generic captions; truthful metadata and provenance; ten researched source-backed drafts');
