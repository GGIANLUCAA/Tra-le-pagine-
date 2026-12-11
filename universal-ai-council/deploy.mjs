import { readFile } from 'node:fs/promises';

const account = process.env.CLOUDFLARE_ACCOUNT_ID;
const token = process.env.CLOUDFLARE_API_TOKEN;
const allowedAccount = process.env.COUNCIL_FREE_ACCOUNT_ID;
if (!/^[a-f0-9]{32}$/i.test(account || '') || !token || !allowedAccount || account !== allowedAccount) {
  throw new Error('Configura l’account Workers Free verificato e le credenziali di deploy del Council.');
}

const name = 'universal-ai-council';
const root = 'https://api.cloudflare.com/client/v4/accounts/' + account + '/workers';
const script = '/scripts/' + name;
async function request(path, method = 'GET', body) {
  const headers = { Authorization: 'Bearer ' + token };
  if (typeof body === 'string') headers['Content-Type'] = 'application/json';
  const response = await fetch(root + path, { method, headers, body, redirect: 'error', signal: AbortSignal.timeout(25000) });
  const result = await response.json();
  if (!response.ok || !result.success) throw new Error(method + ' ' + path + ' → HTTP ' + response.status +
    ': ' + (result.errors ?? []).map(error => error.code).join(', '));
  return result.result;
}

const [scripts, accountSubdomain] = await Promise.all([request('/scripts'), request('/subdomain')]);
if (!/^[a-z0-9-]+$/.test(accountSubdomain?.subdomain || '')) throw new Error('Sottodominio workers.dev assente.');
const existing = scripts.find(item => item.id === name);
if (existing && existing.migration_tag !== 'v1') throw new Error('Worker omonimo o migrazione da verificare prima di procedere.');

const metadata = {
  main_module: 'worker.mjs',
  compatibility_date: '2026-12-10',
  code_update_strategy: { mode: 'immediate' },
  keep_bindings: ['secret_text'],
  observability: { enabled: false },
  bindings: [{ type: 'durable_object_namespace', name: 'COUNCIL', class_name: 'Council' }],
  ...(!existing ? { migrations: { new_tag: 'v1', new_sqlite_classes: ['Council'] } } : {}),
};
const form = new FormData();
form.append('metadata', new Blob([JSON.stringify(metadata)], { type: 'application/json' }));
const source = await readFile(new URL('dist/worker.mjs', import.meta.url));
form.append('worker.mjs', new Blob([source], { type: 'application/javascript+module' }), 'worker.mjs');
await request(script, 'PUT', form);
await request(script + '/subdomain', 'POST', JSON.stringify({ enabled: true, previews_enabled: false }));

const url = 'https://' + name + '.' + accountSubdomain.subdomain + '.workers.dev';
for (const [path, status] of [['/', 200], ['/manifest.webmanifest', 200], ['/api/discussions', 401]]) {
  for (let attempt = 0; attempt < 4; attempt++) {
    try {
      const response = await fetch(url + path, { redirect: 'error', signal: AbortSignal.timeout(8000) });
      if (response.status !== status) throw new Error(path + ' → HTTP ' + response.status);
      break;
    } catch (error) {
      if (attempt === 3) throw error;
      await new Promise(resolve => setTimeout(resolve, 2500));
    }
  }
}
console.log('PWA e protezione dello storico verificate su ' + url);
