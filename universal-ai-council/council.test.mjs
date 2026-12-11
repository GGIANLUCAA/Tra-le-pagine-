import test from 'node:test';
import assert from 'node:assert/strict';
import { DatabaseSync } from 'node:sqlite';
import worker, { Council } from './dist/worker.mjs';

const key = 'example-owner-secret-for-test-only';
const agent = 'example-agent-secret-for-test-only';
const models = ['vendor/model-a:free', 'vendor/model-b:free'];
const base = 'https://council.example';
const providerURL = 'https://openrouter.ai/api/v1/chat/completions';
const realFetch = globalThis.fetch;

function harness(apiKey = 'test') {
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
  const env = { COUNCIL_KEY: key, COUNCIL_AGENT_KEY: agent, OPENROUTER_API_KEY: apiKey };
  let object;
  const restart = () => { object = new Council({ storage }, env); };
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

test('ammette esclusivamente varianti gratuite e rifiuta avvio senza chiave', async () => {
  assert.equal((await harness(null).request('/api/discussions', { prompt: 'A', models })).status, 503);
  const { request } = harness();
  assert.equal((await request('/api/discussions', { prompt: 'A', models: ['vendor/paid', models[0]] })).status, 400);
  assert.equal((await request('/api/discussions', { prompt: 'A', models: [models[0], models[0]] })).status, 400);
});

test('risposte parallele, stato in tempo reale, sintesi, archivio e nuovo turno', async () => {
  const h = harness();
  const pending = [];
  const messages = [];
  globalThis.fetch = (url, options) => {
    assert.equal(url, providerURL);
    const body = JSON.parse(options.body);
    assert.deepEqual(body.provider, { max_price: { prompt: 0, completion: 0, request: 0 }, allow_fallbacks: false });
    assert.ok(models.includes(body.model));
    messages.push(body.messages);
    return new Promise(resolve => pending.push(text => resolve(Response.json({ choices: [{ message: { content: text } }] }))));
  };
  try {
    const kickoff = await h.request('/api/discussions', { prompt: 'Confronto sintetico', models });
    assert.equal(kickoff.status, 202);
    const { id } = await kickoff.json();
    const path = '/api/discussions/' + id;
    const job = h.alarm();
    await new Promise(resolve => setImmediate(resolve));
    assert.equal(pending.length, 2);
    assert.notEqual(messages[0][0].content, messages[1][0].content);
    assert.equal(messages[0][1].content, messages[1][1].content);
    pending[0]('Prima risposta');
    await new Promise(resolve => setImmediate(resolve));
    const progress = (await (await h.request(path)).json()).rounds[0];
    assert.equal(progress.status, 'running');
    assert.equal(Object.keys(progress.replies).length, 1);
    pending[1]('Seconda risposta');
    await new Promise(resolve => setImmediate(resolve));
    assert.equal(pending.length, 3);
    assert.deepEqual(JSON.parse(messages[2][1].content).risposte, [[models[0], 'Prima risposta'], [models[1], 'Seconda risposta']]);
    pending[2]('Sintesi');
    await job;
    h.restart();
    const completed = (await (await h.request(path)).json()).rounds[0];
    assert.equal(completed.status, 'complete');
    assert.equal(completed.summary, 'Sintesi');
    assert.equal((await (await h.request('/api/discussions')).json()).discussions[0].id, id);
    assert.equal((await (await h.request('/api/settings')).json()).used, 3);
    const next = await h.request(path + '/action', { action: 'deep', note: 'Verifica i punti deboli' });
    assert.equal(next.status, 202);
    assert.equal((await h.request(path + '/action', { action: 'stop' })).status, 200);
    const retry = await (await h.request(path + '/action', { action: 'repeat' })).json();
    assert.notEqual(retry.id, id);
  } finally { globalThis.fetch = realFetch; }
});

test('correzione in corsa conserva il turno interrotto e gli errori individuali', async () => {
  const h = harness();
  let requests = 0;
  let secondRound = false;
  globalThis.fetch = (url, options) => {
    requests++;
    if (secondRound) return Promise.resolve(new Response(null, { status: 429 }));
    return new Promise((resolve, reject) => {
      options.signal.addEventListener('abort', () => reject(new Error('aborted')), { once: true });
    });
  };
  try {
    const { id } = await (await h.request('/api/discussions', { prompt: 'Dati sintetici', models })).json();
    const path = '/api/discussions/' + id;
    const running = h.alarm();
    await new Promise(resolve => setImmediate(resolve));
    const correction = await h.request(path + '/action', { action: 'correct', note: 'Aggiungi il fatto mancante.' });
    assert.equal(correction.status, 202);
    await running;
    assert.ok(h.storage.alarm);
    secondRound = true;
    await h.alarm();
    const { rounds } = await (await h.request(path)).json();
    assert.equal(rounds[0].status, 'stopped');
    assert.equal(rounds[1].status, 'failed');
    assert.match(rounds[1].replies[models[0]].error, /Quota/);
    assert.equal(requests, 4);
  } finally { globalThis.fetch = realFetch; }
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

if (process.env.COUNCIL_TEST_LIVE === '1') {
  const credential = process.env.OPENROUTER_API_KEY || process.env.OPENROUTER2;
  test('OpenRouter reale: 3 risposte gratuite e sintesi', { skip: !credential && 'Nessuna chiave OpenRouter disponibile nel runner' }, async () => {
    const h = harness(credential);
    const catalog = await h.request('/api/models');
    assert.equal(catalog.status, 200);
    const { models: available } = await catalog.json();
    const distinct = new Map();
    for (const { id } of available) {
      const publisher = id.split('/')[0];
      if (!distinct.has(publisher)) distinct.set(publisher, id);
    }
    const selected = [...distinct.values()].slice(0, 3);
    assert.equal(selected.length, 3, 'Servono tre famiglie di modelli gratuiti disponibili');
    const start = await h.request('/api/discussions', {
      prompt: 'In italiano, indica una scelta pratica per proteggere un telefono dalla pioggia durante una breve passeggiata.',
      models: selected,
    });
    assert.equal(start.status, 202);
    const { id } = await start.json();
    await h.alarm();
    const { rounds } = await (await h.request('/api/discussions/' + id)).json();
    const { replies, status, summary, error } = rounds[0];
    const failures = selected.filter(model => !replies[model]?.text).map(model => replies[model]?.error || 'Senza risposta');
    assert.deepEqual(failures, [], 'Esito dei tre modelli');
    assert.equal(status, 'complete', error || 'Sintesi collettiva completata');
    assert.ok(summary?.trim());
  });
}
