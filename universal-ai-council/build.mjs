import { mkdir, readFile, writeFile } from 'node:fs/promises';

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
const source = await readFile(new URL('council.mjs', root), 'utf8');
const footer = `
const assets = ${JSON.stringify(Object.fromEntries(entries))};
for (const asset of Object.values(assets)) {
  if (asset[0] === 'image/png') asset[1] = Uint8Array.from(atob(asset[1]), byte => byte.charCodeAt(0));
}
export default makeWorker(assets);
`;
await mkdir(new URL('dist/', root), { recursive: true });
await writeFile(new URL('dist/worker.mjs', root), source + footer);
