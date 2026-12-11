import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';

const root = new URL('./', import.meta.url);
const types = {
  'index.html': 'text/html;charset=utf-8',
  'style.css': 'text/css;charset=utf-8',
  'app.mjs': 'application/javascript;charset=utf-8',
  'manifest.webmanifest': 'application/manifest+json',
  'sw.js': 'application/javascript;charset=utf-8',
  'icon-192.png': 'image/png',
  'icon-512.png': 'image/png',
};
const entries = await Promise.all(Object.entries(types).map(async ([name, type]) => {
  const data = await readFile(new URL('public/' + name, root), type === 'image/png' ? 'base64' : 'utf8');
  return [name === 'index.html' ? '/' : '/' + name, [type, data]];
}));
const assets=Object.fromEntries(entries);
const version=createHash('sha256').update(assets['/app.mjs'][1]).update(assets['/style.css'][1]).update(assets['/'][1]).digest('hex').slice(0,16);
const appPath='/app-'+version+'.mjs',cssPath='/style-'+version+'.css',bootPath='/boot-'+version+'.js';
assets[appPath]=assets['/app.mjs'];
assets[cssPath]=assets['/style.css'];
const boot=`
(function(){
 var root=document.documentElement;root.dataset.boot='loading';
 function fail(){
  if(root.dataset.boot==='ready'||root.dataset.boot==='failed')return;
  root.dataset.boot='failed';
  var p=document.getElementById('status');if(!p)return;
  var a=document.createElement('a');a.textContent='Riapri il sito';a.href='/aurora?fresh='+Date.now();
  p.replaceChildren('Impossibile completare l’apertura. ',a);
 }
 setTimeout(fail,20000);
 import('${appPath}').catch(fail);
})();
`;
assets[bootPath]=['application/javascript;charset=utf-8',boot];
assets['/boot.js']=assets[bootPath];
assets['/'][1]=assets['/'][1].replace('/style.css',cssPath).replace('/boot.js',bootPath);
assets['/aurora']=assets['/'];
const source = await readFile(new URL('council.mjs', root), 'utf8');
const footer = `
const assets = ${JSON.stringify(assets)};
for (const asset of Object.values(assets)) {
  if (asset[0] === 'image/png') asset[1] = Uint8Array.from(atob(asset[1]), byte => byte.charCodeAt(0));
}
export default makeWorker(assets);
`;
await mkdir(new URL('dist/', root), { recursive: true });
await writeFile(new URL('dist/worker.mjs', root), source + footer);
