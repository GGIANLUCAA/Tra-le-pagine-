// Regression guard: owner-only inline social copy, no public leak or download dependency.
const fs=require('node:fs');
const vm=require('node:vm');
const assert=require('node:assert/strict');
const source=fs.readFileSync('site/video-library-v2.html','utf8');
const begin=source.indexOf('// Owner-only social copy inside video details.');
const end=source.indexOf('function details(x){g.selected=x;',begin);
assert(begin>=0&&end>begin,'Inline implementation must be present');
const body=source.slice(begin,end);
new vm.Script(body,{filename:'vls-social-inline.js'});
assert(source.includes('if(g.admin&&x.available!==false)vlsSocialInline(x,root)'),'Details must hide social panel for guests');
assert(body.includes('if(!g.admin||!g.token)'),'Social fetch requires authenticated owner');
assert(body.includes("headers:{'Authorization':'Bearer '+g.token}"),'Private endpoint must be used with session token');
assert(body.includes("navigator.clipboard.writeText(field.value)"),'Owner needs inline copy control');
assert(body.includes("if(!g.admin||g.selected!==x||!section.isConnected)return"),'Async result must not leak into switched video');
assert(!body.includes('/api/metadata'),'No public API fallback for private captions');
assert(!body.includes('location.href'),'No download or publish step');
assert(!body.includes('fetch(\'/production-file'),'No private import from UI');
console.log('PASS: admin-only inline social preview, syntax valid, copy without download');
