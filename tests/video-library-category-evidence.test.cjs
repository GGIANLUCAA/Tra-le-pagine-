/* Future imported items without evidence must not be assigned a fake genre or a generic synopsis. */
const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const page=fs.readFileSync('site/video-library-v2.html','utf8');
test('unknown categorization is explicit, not silently Altri progetti',()=>{
 assert.match(page,/return v\|\|"Da classificare";/);
 assert.match(page,/let category='Da classificare',project='Da verificare',kind='Categoria non verificata'/);
 assert.match(page,/"Provini e backstage","Da classificare","Altri progetti"/);
});
test('automated generic descriptions are not presented as verified media descriptions',()=>{
 assert.match(page,/function catalogDescription\(description,guessed\)/);
 assert.match(page,/const boilerplate=\/\^\(\?:percorso audiovisivo nelle opere/);
 assert.equal((page.match(/x\.viewDescription=catalogDescription\(x\.description,x\.guess\.description\)/g)||[]).length,2);
});
test('catalog and owner-managed categories still take precedence over filename guesses',()=>{
 assert.match(page,/x\.viewCategory=categoryLabel\(x\.category\|\|x\.guess\.category\)/);
});
