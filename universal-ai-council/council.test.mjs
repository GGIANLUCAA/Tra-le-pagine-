import test from 'node:test';
import assert from 'node:assert/strict';
import { DatabaseSync } from 'node:sqlite';
import worker, { Council } from './dist/worker.mjs';

const key = 'example-owner-secret-for-test-only';
const agent = 'example-agent-secret-for-test-only';
const models = ['ovh/deepseek-v4-flash', 'ovh/qwen3-8-27b', 'ovh/laguna-xs'];
const base = 'https://council.example';

function harness() {
  const db = new DatabaseSync(':memory:');
  const storage = {
    sql: { exec(query, ...values) {
      const rows = db.prepare(query).all(...values);
      return { toArray: () => rows };
    } },
    transactionSync(fn) {
      db.exec('BEGIN');
      try { const result = fn(); db.exec('COMMIT'); return result; }
      catch (error) { db.exec('ROLLBACK'); throw error; }
    },
    setAlarm(timestamp) { this.alarm = timestamp; },
    deleteAlarm() { this.alarm = null; },
  };
  const env = { COUNCIL_KEY: key, COUNCIL_AGENT_KEY: agent };
  let object;
  const restart = () => { object = new Council({ storage }); };
  restart();
  env.COUNCIL = { getByName: () => ({ fetch: (url, options) => object.fetch(new Request(url, options)) }) };
  const request = (path, body, options = {}) => worker.fetch(new Request(base + path, {
    method: body === undefined ? 'GET' : 'POST',
    headers: options.headers || { Authorization: 'Bearer ' + agent },
    body: body === undefined ? null : JSON.stringify(body),
  }), env);
  return { request, restart, alarm: () => object.alarm(), storage, db };
}

test('accesso, sessione, isolamento, PWA e origine', async () => {
  const { request } = harness();
  assert.equal((await request('/api/discussions', undefined, { headers: {} })).status, 401);
  assert.equal((await request('/api/discussions', {}, { headers: { Origin: 'https://other.example' } })).status, 403);
  assert.equal((await request('/api/login', { key: 'wrong' })).status, 401);
  const auth = await request('/api/login', { key });
  const cookie = auth.headers.get('Set-Cookie');
  assert.match(cookie, /HttpOnly; SameSite=Strict/);
  const status = await request('/api/status', undefined, { headers: { Cookie: cookie.split(';')[0] } });
  assert.equal((await status.json()).signedIn, true);
  assert.equal((await request('/')).status, 200);
  assert.equal((await request('/icon-512.png')).headers.get('Content-Type'), 'image/png');
  assert.equal((await (await request('/manifest.webmanifest')).json()).display, 'standalone');
});

test('autorizza solo i modelli anonimi del catalogo, senza chiave di inferenza', async () => {
  const { request } = harness();
  const catalog = await request('/api/models');
  assert.equal(catalog.status, 200);
  const { models: available } = await catalog.json();
  assert.ok(models.every(model => available.some(item => item.id === model)));
  assert.equal(available.length, 11);
  const familyCounts = {};
  for (const model of available) familyCounts[model.family] = (familyCounts[model.family] || 0) + 1;
  assert.ok(Object.values(familyCounts).every(n => n <= 2));
  assert.ok(available.slice(0,3).every(m => !m.experimental));
  for (const retired of ['horde/llama-3b','horde/qwen-1-5b','ovh/llama-70b','ovh/mistral-small']) {
    assert.ok(!available.some(m => m.id === retired));
    assert.equal((await request('/api/discussions', { prompt:'A', models:[retired,models[0]] })).status, 400);
  }
  assert.equal((await request('/api/discussions', { prompt: 'A', models: ['vendor/paid', models[0]] })).status, 400);
  assert.equal((await request('/api/discussions', { prompt: 'A', models: [models[0], models[0]] })).status, 400);
  const start = await request('/api/discussions', { prompt: 'A', models });
  assert.equal(start.status, 202);
  const { id } = await start.json();
  assert.equal((await request('/api/discussions/' + id + '/action', { action: 'stop' })).status, 200);
  const item = await (await request('/api/discussions/' + id)).json();
  assert.equal(item.rounds[0].status, 'stopped');
});

test('MCP negozia il protocollo e legge lo storico autenticato', async () => {
  const h = harness();
  const call = (method, params) => h.request('/mcp', { method, params, id: 1, jsonrpc: '2.0' });
  assert.equal((await (await call('initialize', { protocolVersion: '2025-03-26' })).json()).result.protocolVersion, '2025-03-26');
  assert.equal((await (await call('tools/list')).json()).result.tools.length, 3);
  assert.deepEqual(JSON.parse((await (await call('tools/call', { name: 'list_discussions' })).json()).result.content[0].text).discussions, []);
});

test('la quota locale blocca l’avvio prima di interrogare il fornitore', async () => {
  const h = harness();
  h.db.prepare('INSERT INTO quota VALUES (?, ?)').run(new Date().toISOString().slice(0, 10), 44);
  assert.equal((await h.request('/api/discussions', { prompt: 'Dati sintetici', models })).status, 429);
});

test('rispetta HTTP 429: nessun retry sul provider limitato, sintesi da una riserva distinta', async t => {
  const h = harness();
  const calls = [];
  let blocked = false;
  t.mock.method(globalThis, 'fetch', async (url, opts) => {
    const endpoint = String(url);
    const model = JSON.parse(opts.body).model;
    calls.push({ endpoint, model, afterLimit: blocked });
    if (model === 'gpt-oss-120b') {
      blocked = true;
      return new Response('', { status: 429 });
    }
    const text = model.includes('Apertus') ? 'Sintesi simulata per il test offline.' : 'Risposta simulata: ' + model;
    return Response.json({ choices: [{ message: { content: text } }] });
  });
  const start = await h.request('/api/discussions', { prompt: 'Dati sintetici', models: ['ovh/deepseek-v4-flash', 'ovh/laguna-xs'] });
  assert.equal(start.status, 202);
  const { id } = await start.json();
  await h.alarm();
  const { rounds } = await (await h.request('/api/discussions/' + id)).json();
  assert.equal(rounds[0].status, 'complete');
  assert.match(rounds[0].summary, /simulata/);
  assert.ok(calls.some(x => x.model.includes('Apertus')));
  assert.ok(!calls.some(x => x.afterLimit && x.endpoint.includes('ovh.net')));
  assert.ok(!calls.some(x => x.endpoint.includes('kilo.ai')));
});

if (process.env.COUNCIL_TEST_LIVE === '1') {
  test('IA anonime reali: risposte parallele e sintesi collettiva', { timeout: 145000 }, async () => {
    const h = harness();
    const start = await h.request('/api/discussions', {
      prompt: 'In italiano, indica una scelta pratica per proteggere un telefono dalla pioggia durante una breve passeggiata.',
      models,
    });
    assert.equal(start.status, 202);
    const { id } = await start.json();
    const path = '/api/discussions/' + id;
    const job = h.alarm();
    const running = (await (await h.request(path)).json()).rounds[0];
    assert.equal(running.status, 'running');
    await job;
    h.restart();
    const { rounds } = await (await h.request(path)).json();
    const { models: tried, replies, status, summary, error } = rounds[0];
    assert.deepEqual(tried.slice(0, models.length), models);
    assert.ok(tried.length <= 5 && models.every(model => replies[model]));
    const successes = tried.filter(model => replies[model]?.text);
    const failures = tried.filter(model => !replies[model]?.text).map(model => [model, replies[model]?.error || 'Senza risposta']);
    const backups = tried.filter(model => replies[model]?.backup);
    console.log(JSON.stringify({ risposte: successes, riserve: backups, errori: failures, sintesi: Boolean(summary) }));
    assert.ok(successes.length >= 2, 'Servono almeno due risposte reali per la sintesi');
    assert.equal(new Set(successes.map(model => replies[model].text)).size, successes.length);
    assert.equal(status, 'complete', error || 'Sintesi collettiva completata');
    assert.ok(summary?.trim());
    assert.equal((await (await h.request('/api/discussions')).json()).discussions[0].id, id);
  });
}
