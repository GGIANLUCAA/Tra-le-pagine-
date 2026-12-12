import test from 'node:test';
import assert from 'node:assert/strict';
import { DatabaseSync } from 'node:sqlite';
import worker, { Council, exactArithmetic, explicitArithmetic, exactStatistics, exactLogic, explicitStructuredCheck, explicitDOI, fetchDOIMetadata, explicitBiomedicalDOI, fetchBiomedicalMetadata, compareBibliographicSources, explicitPMID, fetchPubMedMetadata, openrouterFreeCompletion, workersAiFreeCompletion } from './dist/worker.mjs';

const key = 'example-owner-secret-for-test-only';
const agent = 'example-agent-secret-for-test-only';
const models = ['ovh/deepseek-v4-flash', 'horde/apertus-8b', 'ovh/gpt-oss-20b'];
const base = 'https://council.example';

function harness(extraEnv = {}) {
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
  const env = { COUNCIL_KEY: key, COUNCIL_AGENT_KEY: agent, ...extraEnv };
  let object;
  const restart = () => { object = new Council({ storage },env); };
  restart();
  env.COUNCIL = { getByName: () => ({ fetch: (url, options) => object.fetch(new Request(url, options)) }) };
  const request = (path, body, options = {}) => worker.fetch(new Request(base + path, {
    method: body === undefined ? 'GET' : 'POST',
    headers: options.headers || { Authorization: 'Bearer ' + agent },
    body: body === undefined ? null : JSON.stringify(body),
  }), env);
  return { request, restart, alarm: () => object.alarm(), completion: (...args) => object.completion(...args), storage, db };
}

test('accesso, sessione, isolamento, PWA e origine', async () => {
  const { request } = harness();
  assert.equal((await request('/api/discussions', undefined, { headers: {} })).status, 401);
  assert.equal((await request('/api/discussions', {}, { headers: { Origin: 'https://other.example' } })).status, 403);
  assert.equal((await request('/api/login', { key: 'wrong' })).status, 401);
  const auth = await request('/api/login', { key });
  const cookie = auth.headers.get('Set-Cookie');
  assert.match(cookie, /Max-Age=28800/);
  assert.match(cookie, /HttpOnly; SameSite=Strict/);
  const remembered = await request('/api/login', { key, remember: true });
  assert.match(remembered.headers.get('Set-Cookie'), /Max-Age=2592000; Path=\/; Secure; HttpOnly/);
  assert.match((await request('/api/logout', {})).headers.get('Set-Cookie'), /Max-Age=0/);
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
  assert.equal(available.length, 15);
  const counts = {};
  for (const model of available) counts[model.family] = (counts[model.family] || 0) + 1;
  assert.ok(Object.entries(counts).every(([family,n]) => n <= (family==='qwen'?3:2)));
  assert.ok(available.slice(0,3).every(m => !m.experimental));
  for (const retired of ['horde/llama-3b','horde/qwen-1-5b','horde/nanbeige43-3b','pollinations/classic','huggingface/llama2-13b','ovh/llama-70b']) {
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
  const settings = await (await h.request('/api/settings')).json();
  assert.equal(settings.limit, 180);
  h.db.prepare('INSERT INTO quota VALUES (?, ?)').run(new Date().toISOString().slice(0, 10), settings.limit - 1);
  assert.equal((await h.request('/api/discussions', { prompt: 'Dati sintetici', models })).status, 429);
  h.db.prepare('UPDATE quota SET used=?').run(settings.limit - 3);
  const catalog = await (await h.request('/api/models')).json();
  const selected = catalog.models.map(model => model.id);
  const limited = await h.request('/api/discussions', { prompt: 'Dati sintetici', models: selected });
  assert.equal(limited.status, 202);
});

test('pausa 429 persistente per provider, riserva indipendente, nessun invio sperimentale implicito', async t => {
  const h = harness();
  const calls = [];
  let limited = false;
  t.mock.method(globalThis, 'fetch', async (url, opts) => {
    const endpoint = String(url);
    const model = JSON.parse(opts.body).model;
    calls.push({ endpoint, model, afterLimit: limited });
    if (model === 'gpt-oss-120b') {
      limited = true;
      return new Response('', { status: 429, headers: { 'Retry-After':'120' } });
    }
    return Response.json({ choices: [{ message: { content: 'Test simulato: ' + model } }] });
  });
  const start = await h.request('/api/discussions', { prompt:'Dati sintetici', models:['ovh/deepseek-v4-flash','ovh/laguna-xs'] });
  assert.equal(start.status, 202);
  const {id} = await start.json();
  await h.alarm();
  h.restart();
  const {rounds} = await (await h.request('/api/discussions/' + id)).json();
  assert.equal(rounds[0].status,'complete');
  assert.match(rounds[0].summary,/Qwen4|Apertus/);
  assert.ok(!calls.some(x => x.afterLimit && x.endpoint.includes('ovh.net')));
  assert.ok(!calls.some(x => x.endpoint.includes('kilo.ai')));
  const {models:catalog} = await (await h.request('/api/models')).json();
  assert.ok(catalog.filter(x=>x.id.startsWith('ovh/')).every(x=>x.retryAt>Date.now()));
  assert.ok(!catalog.find(x=>x.id==='horde/apertus-8b').retryAt);
});

test('Qwen 3.8 usa formato user-only compatibile con il probe reale', async t => {
  const h = harness();
  t.mock.method(globalThis,'fetch',async (url,opts)=>{
    const payload=JSON.parse(opts.body);
    assert.equal(payload.messages.length,1);
    assert.equal(payload.messages[0].role,'user');
    assert.match(payload.messages[0].content,/Istruzione/);
    return Response.json({choices:[{message:{content:'Risposta simulata'}}]});
  });
  const r=await h.completion('ovh/qwen3-8-27b','Istruzione','Domanda',new AbortController().signal);
  assert.equal(r.text,'Risposta simulata');
});

test('rifiuta le risposte interrotte per limite di token', async t => {
  const h = harness();
  t.mock.method(globalThis,'fetch',async()=>Response.json({choices:[{finish_reason:'length',message:{content:'Testo incompleto'}}]}));
  const result=await h.completion('horde/apertus-8b','Istruzione','Domanda',new AbortController().signal);
  assert.equal(result.text,undefined);
  assert.equal(result.recovery,'length');
});

test('la vecchia pausa OVH si estende alle nuove rotte senza consumare quota', async () => {
  const h = harness();
  const until=Date.now()+10*86400000;
  h.db.prepare('INSERT INTO model_pauses VALUES (?,?)').run('ovh/mistral-small',until);
  h.restart();
  const {models:catalog}=await (await h.request('/api/models')).json();
  assert.ok(catalog.filter(x=>x.id.startsWith('ovh/')).every(x=>x.retryAt===until));
  const blocked=await h.request('/api/discussions',{prompt:'Test',models:['ovh/deepseek-v4-flash','ovh/gpt-oss-20b']});
  assert.equal(blocked.status,409);
  assert.equal((await (await h.request('/api/settings')).json()).used,0);
  const started=await h.request('/api/discussions',{prompt:'Test',models:['horde/apertus-8b','horde/qwen4-35b']});
  assert.equal(started.status,202);
});

if (process.env.COUNCIL_TEST_FOCUSED === '1') {
  test('IA anonime reali: tre famiglie curate, sintesi e storico', { timeout: 170000 }, async () => {
    const h = harness();
    // Reproduce the observed monthly OVH pause without making a network request there.
    h.db.prepare('INSERT INTO model_pauses VALUES (?,?)').run('ovh/mistral-small',Date.parse('2027-01-01T00:00:00Z'));
    h.restart();
    const selected = ['horde/qwen4-35b','horde/apertus-8b','kilo/reflection-beam'];
    const start = await h.request('/api/discussions', {
      prompt:'Una roulotte costa 4800 euro. Trasporto 350 euro. Riparazioni 250 euro. Se la rivendo a 6800 euro, quanto margine lordo resta? Mostra il calcolo e segnala eventuali costi esclusi.',
      models:selected,
    });
    assert.equal(start.status,202);
    const {id} = await start.json();
    await h.alarm();
    h.restart();
    const {rounds}=await (await h.request('/api/discussions/'+id)).json();
    const round=rounds[0];
    const good=Object.entries(round.replies).filter(([,r])=>r.text);
    console.log(JSON.stringify({status:round.status,risposte:good.map(([id,r])=>({id,sample:r.text.slice(0,600)})),errori:Object.entries(round.replies).filter(([,r])=>!r.text).map(([id,r])=>({id,error:r.error,retryAt:r.retryAt})),sintesi:round.summary?.slice(0,1400),errore_sintesi:round.error}));
    assert.ok(good.length>=2,'Occorrono almeno due risposte autentiche');
    assert.equal(round.status,'complete',round.error);
    assert.ok(round.summary?.trim());
  });
}

if (process.env.COUNCIL_TEST_LIVE === '1') {
  test('IA anonime reali: tutto il catalogo e sintesi collettiva', { timeout: 650000 }, async () => {
    const h = harness();
    const catalog = await (await h.request('/api/models')).json();
    const selected = catalog.models.map(model => model.id);
    const start = await h.request('/api/discussions', {
      prompt: 'In italiano, indica una scelta pratica per proteggere un telefono dalla pioggia durante una breve passeggiata.',
      models: selected,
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
    assert.deepEqual(tried, selected);
    assert.ok(selected.every(model => replies[model]));
    const successes = tried.filter(model => replies[model]?.text);
    const failures = tried.filter(model => !replies[model]?.text).map(model => [model, replies[model]?.error || 'Senza risposta']);
    const backups = tried.filter(model => replies[model]?.backup);
    const recovered = tried.filter(model => replies[model]?.recovered);
    const retried = tried.filter(model => replies[model]?.retried);
    console.log(JSON.stringify({ risposte: successes, riserve: backups, recuperati: recovered, riprovati: retried, errori: failures, sintesi: Boolean(summary) }));
    assert.ok(successes.length >= 2, 'Servono almeno due risposte reali per la sintesi');
    assert.equal(new Set(successes.map(model => replies[model].text)).size, successes.length);
    assert.equal(status, 'complete', error || 'Sintesi collettiva completata');
    assert.ok(summary?.trim());
    assert.equal((await (await h.request('/api/discussions')).json()).discussions[0].id, id);
  });

  test('IA anonime reali: recuperi OVH e accessi sperimentali', { timeout: 50000 }, async () => {
    const h = harness();
    const candidates = ['ovh/qwen3-8-27b', 'horde/apertus-8b'];
    const results = await Promise.all(candidates.map(async model => [model, await h.completion(
      model, 'Rispondi brevemente in italiano.', 'Dai due consigli per ridurre la condensa in una roulotte.',
      new AbortController().signal,
    )]));
    const outcomes = results.map(([model, reply]) => [model, reply.text ? 'risposta reale' : reply.error]);
    console.log(JSON.stringify({ recuperi: outcomes }));
    assert.ok(results.some(([, reply]) => reply.text), 'Almeno un percorso recuperato deve rispondere');
    for (const [model, reply] of results) {
      if (!reply.retryAt) continue;
      h.restart();
      const quiet = await h.completion(model, 'Rispondi in italiano.', 'Riprova.', new AbortController().signal);
      assert.equal(quiet.retryAt, reply.retryAt);
    }
  });
}


test('revisione anonima: niente identità o verdetto precedente nei prompt, storico integro', async t => {
  const h = harness();
  const calls = [];
  t.mock.method(globalThis, 'fetch', async (url, opts) => {
    const data = JSON.parse(opts.body);
    const system = data.messages[0].content;
    const prompt = data.messages.at(-1).content;
    calls.push({system,prompt,model:data.model});
    return Response.json({choices:[{message:{content: system.includes('Produci una sola risposta collettiva') ? 'VERDETTO_RICONOSCIBILE' : 'Risposta sintetica di prova'}}]});
  });
  const selected=['ovh/deepseek-v4-flash','horde/apertus-8b','ovh/gpt-oss-20b'];
  const start=await h.request('/api/discussions',{prompt:'Dati sintetici: quanto fa 17+25?',models:selected});
  assert.equal(start.status,202);
  const {id}=await start.json();
  await h.alarm();
  const path='/api/discussions/'+id;
  const before=await (await h.request(path)).json();
  assert.equal(before.rounds[0].status,'complete');
  assert.equal(before.rounds[0].summary,'VERDETTO_RICONOSCIBILE');
  assert.ok(selected.every(m=>before.rounds[0].replies[m].text));
  assert.equal((await h.request(path+'/action',{action:'continue'})).status,202);
  const offset=calls.length;
  await h.alarm();
  const later=calls.slice(offset);
  const review=later.filter(c=>c.system.includes('Confronta le risposte anonime'));
  assert.equal(review.length,3);
  for(const c of review){
    const p=JSON.parse(c.prompt);
    assert.deepEqual(Object.keys(p.turni[0].replies),['Risposta 1','Risposta 2','Risposta 3']);
    assert.ok(!('summary' in p.turni[0]));
    assert.ok(!c.prompt.includes('VERDETTO_RICONOSCIBILE'));
    assert.ok(selected.every(m=>!c.prompt.includes(m)));
    assert.match(c.system,/non assumere che la maggioranza abbia ragione/);
  }
  const judge=later.find(c=>c.system.includes('Produci una sola risposta collettiva'));
  assert.ok(judge);
  assert.match(judge.system,/non è prova di correttezza/);
  const after=await (await h.request(path)).json();
  assert.equal(after.rounds[1].status,'complete');
  assert.deepEqual(after.rounds[0],before.rounds[0]);
});


test('aritmetica esatta: precedenze, decimali, frazioni e margine',()=>{
  const examples=[
    ['6800-(4800+350+250)','1400'],
    ['360*0,75*1,10','297'],
    ['0.1+0.2','0.3'],
    ['1/3','1/3'],
    ['-1/8','-0.125'],
    ['2+3*4','14'],
    ['(2+3)*4','20'],
    ['2/3+1/3','1'],
    ['8÷(2×2)','2']
  ];
  for(const [input,expected] of examples)assert.equal(exactArithmetic(input),expected,input);
});
test('aritmetica rifiuta input ambiguo, codice, divisione zero e limiti',()=>{
  for(const input of ['1/0','1 2+3','alert(1)','2**3','1e9','2+','(2+3','9'.repeat(19),'('.repeat(18)+'1'+')'.repeat(18),'1+'.repeat(100)+'1']){
    assert.throws(()=>exactArithmetic(input),undefined,input);
  }
  assert.equal(explicitArithmetic('Una roulotte costa 4800 euro'),null);
  assert.equal(explicitArithmetic('Calcolo verificabile: 2+3\nCalcolo verificabile: 4+5').status,'not_verified');
  assert.equal(explicitArithmetic('Calcolo verificabile: 2+3','Cambio i costi'),null);
  assert.equal(explicitArithmetic('Calcolo verificabile: 2+3','Calcolo verificabile: 4+5').result,'9');
});
test('verificatore indipendente compare nella sintesi e non consuma chiamate extra',async t=>{
  const h=harness();
  const calls=[];
  t.mock.method(globalThis,'fetch',async(url,opts)=>{
    const data=JSON.parse(opts.body);
    const system=data.messages[0].content;
    const prompt=JSON.parse(data.messages.at(-1).content);
    calls.push({system,prompt});
    return Response.json({choices:[{message:{content:'Risposta simulata: 1401 euro'}}]});
  });
  const start=await h.request('/api/discussions',{prompt:'Margine lordo?\nCalcolo verificabile: 6800-(4800+350+250)',models:['ovh/deepseek-v4-flash','horde/apertus-8b','ovh/gpt-oss-20b']});
  assert.equal(start.status,202);
  const {id}=await start.json();
  await h.alarm();
  const round=(await (await h.request('/api/discussions/'+id)).json()).rounds[0];
  assert.equal(round.status,'complete');
  assert.equal(calls.length,4);
  const judge=calls.find(c=>c.system.includes('Produci una sola risposta collettiva'));
  assert.equal(judge.prompt.verifica_aritmetica.result,'1400');
  assert.ok(calls.filter(c=>c!==judge).every(c=>!c.prompt.verifica_aritmetica));
  assert.match(round.summary,/6800-\(4800\+350\+250\) = 1400/);
  assert.match(round.summary,/Non verifica la correttezza degli operandi/);
  assert.match(round.summary,/1401 euro/); // preserve model output; do not falsely certify it
});


test('statistica esatta: ordinamento numerico, moda multipla, media e mediana',()=>{
  assert.deepEqual(exactStatistics('18;2;11;7;9'),{count:5,sum:'47',mean:'9.4',median:'9',min:'2',max:'18',range:'16',modes:[]});
  assert.deepEqual(exactStatistics('-1;0,2;0.2;1;1;9'),{count:6,sum:'10.4',mean:'26/15',median:'0.6',min:'-1',max:'9',range:'10',modes:['0.2','1']});
  assert.equal(exactStatistics('0.1;0.2').mean,'0.15');
  assert.equal(exactStatistics('42').median,'42');
  for(const s of ['','1;','1,2,3','1e9','1 000;2','1234567','0.1234567',Array(13).fill('1').join(';')])assert.throws(()=>exactStatistics(s),undefined,s);
});
test('logica: implicazione, contraddizione, controesempio e premesse incoerenti',()=>{
  assert.equal(exactLogic('A -> B; A; ? B').verdict,'entailed');
  assert.equal(exactLogic('A -> B; !B; ? A').verdict,'contradicted');
  const unknown=exactLogic('A -> B; ? A');
  assert.equal(unknown.verdict,'undetermined');
  assert.deepEqual(unknown.trueExample,{A:true,B:true});
  assert.equal(unknown.falseExample.A,false);
  assert.equal(exactLogic('A; !A; ? B').verdict,'inconsistent');
  assert.equal(exactLogic('? A | !A').verdict,'entailed');
  assert.equal(exactLogic('A; B; ? A & B | C').verdict,'entailed');
  assert.equal(exactLogic('? A -> B -> A').verdict,'entailed');
  for(const s of ['A','A;;? B','? A &','? (A','? A => B','? A&B&C&D&E&F&G','? alert(1)'])assert.throws(()=>exactLogic(s),undefined,s);
});
test('verifiche esplicite: non interpretano prosa, distinguono dati non validi',()=>{
  assert.equal(explicitStructuredCheck('Calcola mediana di 1 2 3','','statistics'),null);
  assert.equal(explicitStructuredCheck('Statistica verificabile: 1;2;3','','statistics').result.median,'2');
  assert.equal(explicitStructuredCheck('Logica verificabile: A; ? A','','logic').result.verdict,'entailed');
  assert.equal(explicitStructuredCheck('Logica verificabile: A; ? A','Correggi il quesito','logic'),null);
  assert.equal(explicitStructuredCheck('Logica verificabile: A; ? A\nLogica verificabile: ? B','','logic').status,'not_verified');
  assert.equal(explicitStructuredCheck('Statistica verificabile: 1;male','','statistics').status,'not_verified');
});
test('statistica e logica entrano nel giudice ma non consumano altre chiamate',async t=>{
  const h=harness(),calls=[];
  t.mock.method(globalThis,'fetch',async(url,opts)=>{
    const data=JSON.parse(opts.body);
    const system=data.messages[0].content;
    const prompt=JSON.parse(data.messages.at(-1).content);
    calls.push({system,prompt});
    return Response.json({choices:[{message:{content:'Sintesi simulata, non certificata'}}]});
  });
  const start=await h.request('/api/discussions',{prompt:'Verifica.\nStatistica verificabile: 18;2;11;7;9\nLogica verificabile: A -> B; A; ? B',models:['ovh/deepseek-v4-flash','horde/apertus-8b','ovh/gpt-oss-20b']});
  assert.equal(start.status,202);
  const {id}=await start.json();
  await h.alarm();
  const round=(await (await h.request('/api/discussions/'+id)).json()).rounds[0];
  assert.equal(round.status,'complete');
  assert.equal(calls.length,4);
  const judge=calls.find(c=>c.system.includes('Produci una sola risposta collettiva'));
  assert.equal(judge.prompt.verifica_statistica.result.median,'9');
  assert.equal(judge.prompt.verifica_logica.result.verdict,'entailed');
  assert.ok(calls.filter(c=>c!==judge).every(c=>!c.prompt.verifica_statistica&&!c.prompt.verifica_logica));
  assert.match(round.summary,/Statistica/);
  assert.match(round.summary,/Logica proposizionale/);
  assert.match(round.summary,/non certificano l’intera risposta/);
});


test('prove indipendenti persistono quando nessuna AI risponde e dopo il riavvio',async t=>{
  const h=harness();
  t.mock.method(globalThis,'fetch',async()=>new Response('',{status:403}));
  const start=await h.request('/api/discussions',{prompt:'Calcolo verificabile: 2+3\nStatistica verificabile: 1;2;3\nLogica verificabile: A; ? A',models:['ovh/deepseek-v4-flash','horde/apertus-8b']});
  assert.equal(start.status,202);
  const {id}=await start.json();
  await h.alarm();
  h.restart();
  const r=(await (await h.request('/api/discussions/'+id)).json()).rounds[0];
  assert.equal(r.status,'failed');
  assert.equal(r.summary,null);
  assert.equal(r.evidence.arithmetic.result,'5');
  assert.equal(r.evidence.statistics.result.median,'2');
  assert.equal(r.evidence.logic.result.verdict,'entailed');
  assert.equal(h.db.prepare('SELECT count(*) AS n FROM round_evidence').get().n,1);
});
test('storico precedente senza prove resta leggibile',async()=>{
  const h=harness();
  const id='00000000-0000-4000-8000-000000000001',rid='00000000-0000-4000-8000-000000000002';
  h.db.prepare('INSERT INTO discussions VALUES (?,?,?,?)').run(id,'vecchia discussione',1,1);
  h.db.prepare("INSERT INTO rounds VALUES (?,?,?,?,?,?,?,NULL,NULL,'failed')").run(rid,id,1,'start','','[]','{}');
  h.restart();
  const r=(await (await h.request('/api/discussions/'+id)).json()).rounds[0];
  assert.equal(r.evidence,null);
  assert.equal(r.id,rid);
});


test('registro qualità storico: fonte, campione limitato, nessuna classifica implicita',async()=>{
  const h=harness();
  const denied=await h.request('/api/quality',undefined,{headers:{}});
  assert.equal(denied.status,401);
  const response=await h.request('/api/quality');
  assert.equal(response.status,200);
  const report=await response.json();
  assert.equal(report.scope,'historical_single_benchmark');
  assert.equal(report.review,'incomplete');
  assert.equal(report.judge,null);
  assert.deepEqual(report.rows.map(r=>r.correct),[5,2,0]);
  assert.ok(report.rows.every(r=>r.total===5&&r.source.endsWith('/48774349040')));
  assert.equal(report.rows[2].format,'invalid_json');
  assert.ok(report.rows.every(r=>typeof r.active==='boolean'));
});


test('DOI esplicito, rifiuto URL arbitrari e identificativi multipli',()=>{
  assert.equal(explicitDOI('Cerca un articolo'),null);
  assert.equal(explicitDOI('Fonte DOI verificabile: 10.1038/171737A0').doi,'10.1038/171737a0');
  for(const s of ['https://localhost/a','10.1234/../../secrets','10.1234/a?x=1','10.1234/a#fragment','10.1234/a%2f','10.1234/a b'])
    assert.equal(explicitDOI('Fonte DOI verificabile: '+s).status,'not_verified');
  assert.equal(explicitDOI('Fonte DOI verificabile: 10.1038/171737a0\nFonte DOI verificabile: 10.1234/b').status,'not_verified');
  assert.equal(explicitDOI('Fonte DOI verificabile: 10.1038/171737a0','Cambia argomento'),null);
});
test('Crossref: risultato identificato, limite esplicito e nessun redirect',async t=>{
  const doi='10.1038/171737a0';
  t.mock.method(globalThis,'fetch',async(url,opts)=>{
    assert.equal(url,'https://api.crossref.org/works/'+encodeURIComponent(doi));
    assert.equal(opts.redirect,'manual');
    assert.equal(opts.method,'GET');
    return Response.json({message:{DOI:doi,title:['Titolo di prova'],author:[{given:'Ada',family:'Test'}],published:{'date-parts':[[1953]]},publisher:'Editore di prova','container-title':['Rivista di prova'],type:'journal-article'}});
  });
  const result=await fetchDOIMetadata(doi,new AbortController().signal);
  assert.equal(result.status,'metadata_found');
  assert.equal(result.title,'Titolo di prova');
  assert.equal(result.year,1953);
  assert.deepEqual(result.authors,['Ada Test']);
  assert.match(result.limitation,/affermazioni non verificati/);
});
test('Crossref: 404 limitato al registro, DOI diverso, errore e redirect',async t=>{
  let reply=()=>new Response('',{status:404});
  t.mock.method(globalThis,'fetch',async()=>reply());
  const doi='10.1038/171737a0',signal=new AbortController().signal;
  assert.equal((await fetchDOIMetadata(doi,signal)).status,'not_found_in_crossref');
  reply=()=>Response.json({message:{DOI:'10.1234/wrong',title:['Test']}});
  assert.equal((await fetchDOIMetadata(doi,signal)).status,'not_verified');
  reply=()=>new Response('',{status:302,headers:{Location:'https://example.com/'}});
  assert.equal((await fetchDOIMetadata(doi,signal)).status,'not_verified');
  reply=()=>new Response('x'.repeat(524289));
  assert.equal((await fetchDOIMetadata(doi,signal)).status,'not_verified');
});
test('metadati DOI persistono, cache e giudice, senza ulteriori chiamate AI',async t=>{
  const h=harness(),calls=[];
  t.mock.method(globalThis,'fetch',async(url,opts)=>{
    if(String(url).startsWith('https://api.crossref.org/')){
      calls.push({type:'source'});
      return Response.json({message:{DOI:'10.1038/171737a0',title:['Prova bibliografica']}});
    }
    const data=JSON.parse(opts.body);
    calls.push({type:'ai',system:data.messages[0].content,input:JSON.parse(data.messages.at(-1).content)});
    return Response.json({choices:[{message:{content:'Sintesi simulata'}}]});
  });
  const p='Fonte DOI verificabile: 10.1038/171737a0';
  const start=await h.request('/api/discussions',{prompt:p,models:['ovh/deepseek-v4-flash','horde/apertus-8b']});
  assert.equal(start.status,202);
  const {id}=await start.json();
  await h.alarm();h.restart();
  const path='/api/discussions/'+id;
  let r=(await (await h.request(path)).json()).rounds[0];
  assert.equal(r.evidence.source.status,'metadata_found');
  assert.equal(calls.filter(c=>c.type==='ai').length,3);
  const judge=calls.find(c=>c.system?.includes('Produci una sola risposta collettiva'));
  assert.equal(judge.input.metadati_fonte.title,'Prova bibliografica');
  assert.equal((await h.request(path+'/action',{action:'continue'})).status,202);
  await h.alarm();
  r=(await (await h.request(path)).json()).rounds[1];
  assert.equal(r.evidence.source.cached,true);
  assert.equal(calls.filter(c=>c.type==='source').length,1);
});
test('Crossref 429: pausa persistente anche per DOI diverso, prove ancora accessibili',async t=>{
  const h=harness();let sources=0;
  t.mock.method(globalThis,'fetch',async(url)=>{
    if(String(url).startsWith('https://api.crossref.org/')){sources++;return new Response('',{status:429});}
    return new Response('',{status:403});
  });
  const models=['ovh/deepseek-v4-flash','horde/apertus-8b'];
  const s=await h.request('/api/discussions',{prompt:'Fonte DOI verificabile: 10.1038/171737a0\nCalcolo verificabile: 2+3',models});
  const {id}=await s.json();
  await h.alarm();h.restart();
  let r=(await (await h.request('/api/discussions/'+id)).json()).rounds[0];
  assert.equal(r.status,'failed');
  assert.equal(r.evidence.source.httpStatus,429);
  assert.equal(r.evidence.arithmetic.result,'5');
  const next=await h.request('/api/discussions',{prompt:'Fonte DOI verificabile: 10.1234/other',models});
  const id2=(await next.json()).id;
  await h.alarm();
  r=(await (await h.request('/api/discussions/'+id2)).json()).rounds[0];
  assert.match(r.evidence.source.reason,/in pausa/);
  assert.equal(sources,1);
});
if(process.env.COUNCIL_CROSSREF_LIVE==='1'){
  test('Crossref pubblico: recupero reale di un DOI noto, senza AI',{timeout:15000},async()=>{
    const r=await fetchDOIMetadata('10.1038/171737a0',new AbortController().signal);
    console.log('CROSSREF_REAL '+JSON.stringify(r));
    assert.equal(r.status,'metadata_found');
    assert.match(r.title,/nucleic acids/i);
    assert.equal(r.year,1953);
  });
}


test('Europe PMC: DOI esplicito, endpoint fisso, metadati e segnalazione circoscritta',async t=>{
  const doi='10.1038/171737a0';
  assert.equal(explicitBiomedicalDOI('Fonte biomedica verificabile: '+doi).doi,doi);
  assert.equal(explicitBiomedicalDOI('Fonte biomedica verificabile: https://localhost/').status,'not_verified');
  assert.equal(explicitBiomedicalDOI('Fonte biomedica verificabile: '+doi+'\nFonte biomedica verificabile: '+doi).status,'not_verified');
  t.mock.method(globalThis,'fetch',async(u,o)=>{
    const url=new URL(u);
    assert.equal(url.origin,'https://www.ebi.ac.uk');
    assert.equal(url.searchParams.get('query'),'DOI:"'+doi+'"');
    assert.equal(o.redirect,'manual');
    return Response.json({hitCount:1,resultList:{result:[{doi,title:'Titolo',pubYear:'1953',pubTypeList:{pubType:['Retracted Publication']}}]}});
  });
  const result=await fetchBiomedicalMetadata(doi,new AbortController().signal);
  assert.equal(result.status,'metadata_found');
  assert.equal(result.retractionSignal,'retracted_publication_listed');
  assert.equal(result.year,1953);
});
test('Europe PMC: non confonde avviso, assenza di flag e record mancante',async t=>{
  let payload={hitCount:1,resultList:{result:[{doi:'10.1038/171737a0',title:'Titolo',pubTypeList:{pubType:['Retraction of Publication']}}]}};
  t.mock.method(globalThis,'fetch',async()=>Response.json(payload));
  const run=()=>fetchBiomedicalMetadata('10.1038/171737a0',new AbortController().signal);
  assert.equal((await run()).retractionSignal,'retraction_notice_listed');
  delete payload.resultList.result[0].pubTypeList;
  assert.equal((await run()).retractionSignal,'no_explicit_flag_in_returned_types');
  payload={hitCount:0,resultList:{result:[]}};
  assert.equal((await run()).status,'not_found_in_europe_pmc');
  payload={hitCount:1,resultList:{result:[{doi:'10.1234/other',title:'Altro'}]}};
  assert.equal((await run()).status,'not_verified');
});
test('confronto limitato al medesimo DOI, titolo normalizzato e anno',()=>{
  const a={status:'metadata_found',doi:'10.1038/171737a0',title:'Titolo: Esempio.',year:1953};
  const b={...a,title:'titolo esempio'};
  assert.equal(compareBibliographicSources(a,b).titleAgreement,true);
  assert.equal(compareBibliographicSources(a,b).yearAgreement,true);
  assert.equal(compareBibliographicSources(a,{...b,year:null}).yearAgreement,null);
  assert.equal(compareBibliographicSources(a,{...b,year:1954}).yearAgreement,false);
  assert.equal(compareBibliographicSources(a,{...b,doi:'10.1234/other'}),null);
});
test('doppia fonte persistente, cache separata, nessuna chiamata AI extra',async t=>{
  const h=harness(),calls=[];
  const doi='10.1038/171737a0';
  t.mock.method(globalThis,'fetch',async(u,o)=>{
    if(String(u).startsWith('https://api.crossref.org/')){
      calls.push({type:'crossref'});
      return Response.json({message:{DOI:doi,title:['Titolo: Esempio.'],published:{'date-parts':[[1953]]}}});
    }
    if(String(u).startsWith('https://www.ebi.ac.uk/')){
      calls.push({type:'europepmc'});
      return Response.json({hitCount:1,resultList:{result:[{doi,title:'titolo esempio',pubYear:'1953'}]}});
    }
    const p=JSON.parse(o.body);
    calls.push({type:'ai',system:p.messages[0].content,input:JSON.parse(p.messages.at(-1).content)});
    return Response.json({choices:[{message:{content:'Sintesi simulata'}}]});
  });
  const prompt='Fonte DOI verificabile: '+doi+'\nFonte biomedica verificabile: '+doi;
  const start=await h.request('/api/discussions',{prompt,models:['ovh/deepseek-v4-flash','horde/apertus-8b']});
  assert.equal(start.status,202);
  const {id}=await start.json();
  await h.alarm();h.restart();
  const path='/api/discussions/'+id;
  let r=(await (await h.request(path)).json()).rounds[0];
  assert.equal(r.evidence.sourceComparison.titleAgreement,true);
  assert.equal(calls.filter(c=>c.type==='ai').length,3);
  assert.equal(calls.find(c=>c.system?.includes('Produci una sola risposta collettiva')).input.confronto_fonti.yearAgreement,true);
  assert.equal((await h.request(path+'/action',{action:'continue'})).status,202);
  await h.alarm();
  r=(await (await h.request(path)).json()).rounds[1];
  assert.equal(r.evidence.biomedical.cached,true);
  assert.equal(calls.filter(c=>c.type==='europepmc').length,1);
  assert.equal(calls.filter(c=>c.type==='crossref').length,1);
});
test('Europe PMC 429: pausa indipendente e prove conservate',async t=>{
  const h=harness();let sources=0;
  t.mock.method(globalThis,'fetch',async u=>{
    if(String(u).startsWith('https://www.ebi.ac.uk/')){sources++;return new Response('',{status:429});}
    return new Response('',{status:403});
  });
  const models=['ovh/deepseek-v4-flash','horde/apertus-8b'];
  for(const doi of ['10.1038/171737a0','10.1234/other']){
    const s=await h.request('/api/discussions',{prompt:'Fonte biomedica verificabile: '+doi+'\nCalcolo verificabile: 2+3',models});
    const {id}=await s.json();
    await h.alarm();h.restart();
    const r=(await (await h.request('/api/discussions/'+id)).json()).rounds[0];
    assert.equal(r.evidence.arithmetic.result,'5');
    assert.equal(r.evidence.biomedical.status,'not_verified');
  }
  assert.equal(sources,1);
});
if(process.env.COUNCIL_EPMC_LIVE==='1'){
  test('Europe PMC pubblico: confronto DOI noto e segnalazione reale',{timeout:25000},async()=>{
    const signal=new AbortController().signal;
    const a=await fetchBiomedicalMetadata('10.1038/171737a0',signal);
    console.log('EPMC_REAL '+JSON.stringify(a));
    assert.equal(a.status,'metadata_found');
    assert.equal(a.year,1953);
    const b=await fetchBiomedicalMetadata('10.1016/s0140-6736(97)11096-0',signal);
    console.log('EPMC_RETRACTED_REAL '+JSON.stringify(b));
    assert.equal(b.status,'metadata_found');
    assert.equal(b.retractionSignal,'retracted_publication_listed');
  });
}


test('PubMed: PMID esplicito, solo endpoint ufficiale, ritrattazione indicizzata',async t=>{
  const id='9500320';
  assert.equal(explicitPMID('Fonte PMID verificabile: '+id).pmid,id);
  assert.equal(explicitPMID('Fonte PMID verificabile: https://localhost/').status,'not_verified');
  assert.equal(explicitPMID('Fonte PMID verificabile: 1\nFonte PMID verificabile: 2').status,'not_verified');
  t.mock.method(globalThis,'fetch',async(u,o)=>{
    const url=new URL(u);
    assert.equal(url.origin,'https://eutils.ncbi.nlm.nih.gov');
    assert.equal(url.searchParams.get('id'),id);
    assert.equal(o.redirect,'manual');
    return Response.json({result:{[id]:{uid:id,title:'Titolo di prova',pubdate:'1998 Feb 28',pubtype:['Journal Article','Retracted Publication'],articleids:[{idtype:'doi',value:'10.1234/example'}]}}});
  });
  const result=await fetchPubMedMetadata(id,new AbortController().signal);
  assert.equal(result.status,'metadata_found');
  assert.equal(result.retractionSignal,'retracted_publication_listed');
  assert.equal(result.year,1998);
  assert.equal(result.doi,'10.1234/example');
});
test('PubMed: nessuna falsa conferma per PMID diverso o record mancante',async t=>{
  let payload={result:{'9500320':{uid:'1',title:'Titolo'}}};
  t.mock.method(globalThis,'fetch',async()=>Response.json(payload));
  const run=()=>fetchPubMedMetadata('9500320',new AbortController().signal);
  assert.equal((await run()).status,'not_verified');
  payload={result:{}};
  assert.equal((await run()).status,'not_verified');
  payload={result:{'9500320':{uid:'9500320',title:'Titolo',pubtype:[]}}};
  assert.equal((await run()).retractionSignal,'no_explicit_flag_in_returned_types');
});
test('PubMed: prova persistente e cache senza ulteriori chiamate AI',async t=>{
  const h=harness(),calls=[];
  t.mock.method(globalThis,'fetch',async(u,o)=>{
    if(String(u).startsWith('https://eutils.ncbi.nlm.nih.gov/')){
      calls.push({type:'pubmed'});
      return Response.json({result:{'9500320':{uid:'9500320',title:'Titolo',pubtype:['Retracted Publication']}}});
    }
    const p=JSON.parse(o.body);
    calls.push({type:'ai',system:p.messages[0].content,input:JSON.parse(p.messages.at(-1).content)});
    return Response.json({choices:[{message:{content:'Sintesi simulata'}}]});
  });
  const s=await h.request('/api/discussions',{prompt:'Fonte PMID verificabile: 9500320',models:['ovh/deepseek-v4-flash','horde/apertus-8b']});
  assert.equal(s.status,202);
  const {id}=await s.json(),path='/api/discussions/'+id;
  await h.alarm();h.restart();
  let r=(await (await h.request(path)).json()).rounds[0];
  assert.equal(r.evidence.pubmed.retractionSignal,'retracted_publication_listed');
  assert.equal(calls.filter(c=>c.type==='ai').length,3);
  assert.equal(calls.find(c=>c.system?.includes('Produci una sola risposta collettiva')).input.metadati_pubmed.pmid,'9500320');
  assert.equal((await h.request(path+'/action',{action:'continue'})).status,202);
  await h.alarm();
  r=(await (await h.request(path)).json()).rounds[1];
  assert.equal(r.evidence.pubmed.cached,true);
  assert.equal(calls.filter(c=>c.type==='pubmed').length,1);
});
test('PubMed 429: sospensione persistente e controllo aritmetico conservato',async t=>{
  const h=harness();let sources=0;
  t.mock.method(globalThis,'fetch',async u=>{
    if(String(u).startsWith('https://eutils.ncbi.nlm.nih.gov/')){sources++;return new Response('',{status:429});}
    return new Response('',{status:403});
  });
  for(const id of ['9500320','13054692']){
    const s=await h.request('/api/discussions',{prompt:'Fonte PMID verificabile: '+id+'\nCalcolo verificabile: 2+3',models:['ovh/deepseek-v4-flash','horde/apertus-8b']});
    const result=await s.json();
    await h.alarm();h.restart();
    const r=(await (await h.request('/api/discussions/'+result.id)).json()).rounds[0];
    assert.equal(r.evidence.arithmetic.result,'5');
    assert.equal(r.evidence.pubmed.status,'not_verified');
  }
  assert.equal(sources,1);
});


test('recupera due posti mancanti con cinque AI selezionate senza riusare il provider in pausa', async t=>{
  const h=harness();
  const calls=[];
  t.mock.method(globalThis,'fetch',async(url,opts)=>{
    const endpoint=String(url);
    if(endpoint.endsWith('/models'))return Response.json({data:[{id:'recursive/flint-v1.1:free',pricing:{prompt:'0',completion:'0'}},{id:'nvidia/nemotron-3-ultra-550b-a55b:free',pricing:{prompt:'0',completion:'0'}}]});
    const payload=JSON.parse(opts.body);
    calls.push({endpoint,model:payload.model});
    if(endpoint.includes('ovh.net'))return new Response('',{status:429,headers:{'Retry-After':'120'}});
    return Response.json({model:payload.model,usage:{cost:0},choices:[{message:{content:'Risposta sintetica: '+payload.model},finish_reason:'stop'}]});
  });
  const selected=['ovh/deepseek-v4-flash','ovh/laguna-xs','horde/apertus-8b','horde/qwen4-35b','kilo/reflection-beam'];
  const start=await h.request('/api/discussions',{prompt:'Domanda sintetica.',models:selected});
  assert.equal(start.status,202);
  const {id}=await start.json();
  await h.alarm();
  h.restart();
  const {rounds}=await(await h.request('/api/discussions/'+id)).json();
  const round=rounds[0],good=Object.entries(round.replies).filter(([,r])=>r.text);
  assert.equal(good.length,5);
  assert.equal(good.filter(([,r])=>r.backup).length,2);
  assert.equal(round.status,'complete');
  assert.equal(new Set(round.models).size,round.models.length);
  assert.equal(round.models.length,7);
  assert.ok(calls.filter(c=>c.endpoint.includes('ovh.net')).length<=2);
  const {models:catalog}=await(await h.request('/api/models')).json();
  assert.equal(new Set(good.map(([id])=>catalog.find(m=>m.id===id).family)).size,5);
  console.log('RECOVERY_TEST selected=5 answered=5 backups=2');
});

test('riserva una chiamata al giudice anche quando mancano risposte',async t=>{
  const h=harness();
  const selected=['ovh/deepseek-v4-flash','horde/apertus-8b','ovh/laguna-xs'];
  h.db.prepare('INSERT INTO quota VALUES (?,?)').run(new Date().toISOString().slice(0,10),177);
  let calls=0;
  t.mock.method(globalThis,'fetch',async()=>{calls++;return Response.json({choices:[{message:{content:'Risposta sintetica'}}]});});
  const start=await h.request('/api/discussions',{prompt:'Test quota.',models:selected});
  assert.equal(start.status,202);
  await h.alarm();
  const {id}=await start.json();
  const {rounds}=await(await h.request('/api/discussions/'+id)).json();
  assert.equal(rounds[0].status,'complete');
  assert.equal(calls,3);
  assert.equal((await(await h.request('/api/settings')).json()).used,180);
  assert.equal(Object.values(rounds[0].replies).filter(r=>r.backup).length,0);
});

const flintFixture='recursive/flint-v1.1:free';
const freeCatalog=()=>({data:[{id:flintFixture,architecture:{input_modalities:['text'],output_modalities:['text']},pricing:{prompt:'0',completion:'0',request:'0'}}]});
test('OpenRouter opzionale: catalogo e selezione dipendono dalla chiave',async()=>{
  for(const enabled of [false,true]){
    const h=harness(enabled?{COUNCIL_OPENROUTER_KEY:'synthetic-fixture-key'}:{});
    const {models}=await(await h.request('/api/models')).json();
    assert.ok(models.some(m=>m.id==='openrouter/flint'));
    const keyed=(await(await h.request('/api/models?access=api_key')).json()).models;
    assert.equal(keyed.some(m=>m.id==='openrouter/flint'),enabled);
    const r=await h.request('/api/discussions',{prompt:'Test sintetico',accessMode:'all',models:['openrouter/flint','horde/apertus-8b']});
    assert.equal(r.status,202);
  }
});
test('OpenRouter: prezzi e identità verificati, POST vincolato a zero, costo effettivo controllato',async t=>{
  const calls=[];
  t.mock.method(globalThis,'fetch',async(url,opts)=>{
    calls.push({url:String(url),opts});
    if(String(url).endsWith('/key'))return Response.json({data:{is_free_tier:true,free_model_daily_requests:{remaining:20}}});
    if(String(url).endsWith('/models'))return Response.json(freeCatalog());
    return Response.json({model:flintFixture,usage:{cost:0},choices:[{message:{content:'1400'},finish_reason:'stop'}]});
  });
  const result=await openrouterFreeCompletion('synthetic-key','Test','Calcola',new AbortController().signal,()=>true);
  assert.equal(result.text,'1400');
  assert.equal(result.costVerifiedZero,true);
  assert.equal(calls.length,3);
  const post=JSON.parse(calls[2].opts.body);
  assert.equal(post.model,flintFixture);
  assert.deepEqual(post.provider.max_price,{prompt:0,completion:0,request:0});
  assert.equal(calls[2].opts.redirect,'manual');
});
test('OpenRouter: nessuna inferenza con piano, prezzo o quota non confermati',async t=>{
  for(const mode of ['paid','price','missingPrice','quota']){
    let posts=0,reserved=0;
    const mock=t.mock.method(globalThis,'fetch',async(url,opts)=>{
      if(opts.method==='POST')posts++;
      if(String(url).endsWith('/key'))return Response.json({data:{is_free_tier:mode!=='paid',free_model_daily_requests:{remaining:20}}});
      const c=freeCatalog();
      if(mode==='price')c.data[0].pricing.request='0.001';
      if(mode==='missingPrice')delete c.data[0].pricing.completion;
      return Response.json(c);
    });
    const result=await openrouterFreeCompletion('synthetic-key','Test','Test',new AbortController().signal,()=>{reserved++;return false;});
    assert.ok(result.error);
    assert.equal(posts,0);
    assert.equal(reserved,mode==='quota'?1:0);
    mock.mock.restore();
  }
});
test('OpenRouter: rifiuta output con costo mancante, costo positivo, modello diverso o troncamento',async t=>{
  for(const mode of ['missing','cost','model','length']){
    const mock=t.mock.method(globalThis,'fetch',async(url)=>{
      if(String(url).endsWith('/key'))return Response.json({data:{is_free_tier:true,free_model_daily_requests:{remaining:20}}});
      if(String(url).endsWith('/models'))return Response.json(freeCatalog());
      return Response.json({model:mode==='model'?'other':flintFixture,usage:mode==='missing'?{}:{cost:mode==='cost'?0.01:0},choices:[{message:{content:'Answer'},finish_reason:mode==='length'?'length':'stop'}]});
    });
    const r=await openrouterFreeCompletion('synthetic-key','Test','Test',new AbortController().signal,()=>true);
    assert.ok(r.error);
    assert.equal(r.text,undefined);
    mock.mock.restore();
  }
});
test('OpenRouter: quota locale e pausa 429 persistono senza aggiramento',async t=>{
  const h=harness({COUNCIL_OPENROUTER_KEY:'synthetic-key'});
  let posts=0;
  t.mock.method(globalThis,'fetch',async(url,opts)=>{
    if(String(url).endsWith('/key'))return Response.json({data:{is_free_tier:true,free_model_daily_requests:{remaining:20}}});
    if(String(url).endsWith('/models'))return Response.json(freeCatalog());
    posts++;
    return new Response('',{status:429,headers:{'Retry-After':'7200'}});
  });
  const sig=new AbortController().signal;
  const r=await h.completion('openrouter/flint','Test','Test',sig);
  assert.equal(r.httpStatus,429);
  h.restart();
  assert.equal((await h.completion('openrouter/flint','Test','Test',sig)).retryAt,r.retryAt);
  assert.equal(posts,1);
  h.db.prepare('DELETE FROM model_pauses').run();
  h.db.prepare('UPDATE openrouter_quota SET used=45').run();
  assert.match((await h.completion('openrouter/flint','Test','Test',sig)).error,/quota locale/);
  assert.equal(posts,1);
});

test('Workers AI: hidden unless explicit free-plan enablement and binding are both present',async()=>{
  for(const env of [{},{COUNCIL_AI:{run(){throw Error('not called');}}},{COUNCIL_WORKERS_AI_ENABLED:'free-verified'},{COUNCIL_WORKERS_AI_ENABLED:'free-verified',COUNCIL_AI:{run(){throw Error('not called');}}}]){
    const h=harness(env);
    const enabled=Boolean(env.COUNCIL_WORKERS_AI_ENABLED&&env.COUNCIL_AI);
    const {models}=await(await h.request('/api/models')).json();
    assert.equal(models.some(m=>m.id==='cloudflare/glm-4.7-flash'),enabled);
    const r=await h.request('/api/discussions',{prompt:'Test sintetico',accessMode:'all',models:['cloudflare/glm-4.7-flash','horde/apertus-8b']});
    assert.equal(r.status,enabled?202:400);
  }
});
test('Workers AI: allowlisted model, bounded output, no gateway or paid fallback',async()=>{
  let calls=0;
  const binding={async run(model,input){
    calls++;
    assert.equal(model,'@cf/zai-org/glm-4.7-flash');
    assert.equal(input.max_tokens,512);
    assert.equal(input.stream,false);
    assert.equal(input.gateway,undefined);
    return {choices:[{message:{content:'1400'},finish_reason:'stop'}]};
  }};
  const sig=new AbortController().signal;
  assert.equal((await workersAiFreeCompletion(binding,'Test','Calcola',sig,()=>true)).text,'1400');
  assert.ok((await workersAiFreeCompletion(binding,'Test','Calcola',sig,()=>false)).error);
  assert.ok((await workersAiFreeCompletion(binding,'Test','a'.repeat(18001),sig,()=>true)).error);
  assert.equal(calls,1);
});
test('Workers AI: rejects empty, truncated and mismatched responses',async()=>{
  for(const output of [{response:''},{choices:[{message:{content:'partial'},finish_reason:'length'}]},{model:'other',response:'answer'}]){
    const r=await workersAiFreeCompletion({run:async()=>output},'Test','Test',new AbortController().signal,()=>true);
    assert.ok(r.error);
    assert.equal(r.text,undefined);
  }
});
test('Workers AI: binding error pauses provider, daily cap survives restart',async()=>{
  let calls=0;
  const h=harness({COUNCIL_WORKERS_AI_ENABLED:'free-verified',COUNCIL_AI:{run:async()=>{calls++;throw Error('synthetic quota');}}});
  const sig=new AbortController().signal;
  const r=await h.completion('cloudflare/glm-4.7-flash','Test','Test',sig);
  assert.ok(r.retryAt>Date.now());
  h.restart();
  assert.equal((await h.completion('cloudflare/glm-4.7-flash','Test','Test',sig)).retryAt,r.retryAt);
  assert.equal(calls,1);
  h.db.prepare('DELETE FROM model_pauses').run();
  h.db.prepare('UPDATE workers_ai_quota SET used=20').run();
  assert.match((await h.completion('cloudflare/glm-4.7-flash','Test','Test',sig)).error,/quota locale/);
  assert.equal(calls,1);
});

test('Nemotron Ultra shares OpenRouter cap and requires exact free model',async t=>{
  const id='nvidia/nemotron-3-ultra-550b-a55b:free';
  const h=harness({COUNCIL_OPENROUTER_KEY:'synthetic-key'});
  let calls=0;
  t.mock.method(globalThis,'fetch',async(url,opts)=>{
    if(String(url).endsWith('/key'))return Response.json({data:{is_free_tier:true,free_model_daily_requests:{remaining:20}}});
    if(String(url).endsWith('/models'))return Response.json({data:[{id,architecture:{input_modalities:['text'],output_modalities:['text']},pricing:{prompt:'0',completion:'0',request:'0'}}]});
    calls++;
    const p=JSON.parse(opts.body);
    assert.equal(p.model,id);
    assert.equal(p.max_tokens,4096);
    assert.deepEqual(p.provider.max_price,{prompt:0,completion:0,request:0});
    return Response.json({model:id,usage:{cost:0},choices:[{message:{content:'Synthetic answer'},finish_reason:'stop'}]});
  });
  const catalog=await(await h.request('/api/models')).json();
  assert.ok(catalog.models.some(m=>m.id==='openrouter/nemotron-ultra'));
  const signal=new AbortController().signal;
  assert.equal((await h.completion('openrouter/nemotron-ultra','Test','Test',signal)).reportedModel,id);
  assert.equal(h.db.prepare('SELECT used FROM openrouter_quota').get().used,1);
  h.db.prepare('UPDATE openrouter_quota SET used=45').run();
  assert.match((await h.completion('openrouter/nemotron-ultra','Test','Test',signal)).error,/quota locale/);
  assert.equal(calls,1);
});
test('OpenRouter remaining quota must be known and positive, paid models denied',async t=>{
  for(const remaining of [undefined,0]){
    let posts=0;
    const mock=t.mock.method(globalThis,'fetch',async(url,opts)=>{
      if(opts.method==='POST')posts++;
      return Response.json({data:{is_free_tier:true,free_model_daily_requests:{remaining}}});
    });
    const signal=new AbortController().signal;
    assert.match((await openrouterFreeCompletion('synthetic-key','Test','Test',signal,()=>true)).error,/quota gratuita/);
    assert.match((await openrouterFreeCompletion('synthetic-key','Test','Test',signal,()=>true,'paid/model')).error,/non autorizzato/);
    assert.equal(posts,0);
    mock.mock.restore();
  }
});


test('same-model fallback: one existing tile, exact OpenRouter model, paused Kilo respected',async t=>{
  const h=harness({COUNCIL_OPENROUTER_KEY:'synthetic-key'});
  const model='kilo/nemotron-super',id='nvidia/nemotron-3.5-super-vl:free';
  let primary=0,secondary=0;
  t.mock.method(globalThis,'fetch',async(u,o)=>{
    const url=String(u);
    if(url.endsWith('/key'))return Response.json({data:{is_free_tier:true,free_model_daily_requests:{remaining:20}}});
    if(url.endsWith('/models'))return Response.json({data:[{id,architecture:{input_modalities:['text'],output_modalities:['text']},pricing:{prompt:'0',completion:'0',request:'0'}}]});
    if(url.includes('openrouter.ai')){
      secondary++;assert.equal(JSON.parse(o.body).model,id);
      return Response.json({model:id,usage:{cost:0},choices:[{message:{content:'1362'},finish_reason:'stop'}]});
    }
    primary++;return new Response('',{status:429,headers:{'Retry-After':'7200'}});
  });
  const sig=new AbortController().signal;
  const first=await h.completion(model,'Test','Test',sig);
  assert.equal(first.text,'1362');assert.equal(first.provider,'OpenRouter');assert.equal(first.routeFallback,true);
  assert.equal(first.reportedModel,id);assert.equal(primary,1);assert.equal(secondary,1);
  h.restart();
  const catalog=(await(await h.request('/api/models')).json()).models;
  assert.equal(catalog.filter(x=>x.id===model).length,1);
  assert.deepEqual(catalog.find(x=>x.id===model).providers,['Kilo','OpenRouter']);
  assert.equal(catalog.find(x=>x.id===model).retryAt,null);
  assert.equal((await h.completion(model,'Test','Test',sig)).text,'1362');
  assert.equal(primary,1);assert.equal(secondary,2);
  assert.equal(h.db.prepare('SELECT used FROM quota').get().used,3);
  assert.equal(h.db.prepare('SELECT used FROM openrouter_quota').get().used,2);
});

test('same-model fallback: never call paused OpenRouter or unverified Gemma route',async t=>{
  const h=harness({COUNCIL_OPENROUTER_KEY:'synthetic-key'});
  let calls=0;
  t.mock.method(globalThis,'fetch',async(url)=>{
    assert.ok(!String(url).includes('openrouter.ai'));calls++;
    return new Response('',{status:429,headers:{'Retry-After':'7200'}});
  });
  h.db.prepare('INSERT INTO model_pauses VALUES (?,?)').run('provider:https://openrouter.ai/api/v1/chat/completions',Date.now()+3600000);
  const sig=new AbortController().signal;
  assert.ok((await h.completion('kilo/muse-ember','Test','Test',sig)).error);
  assert.ok((await h.completion('ovh/gemma-4-26b','Test','Test',sig)).error);
  assert.equal(calls,2);
  assert.ok((await(await h.request('/api/models')).json()).models.find(x=>x.id==='kilo/muse-ember').retryAt>Date.now());
});

test('Lightning restored under stable historical ID, only when OpenRouter configured',async t=>{
  const id='nvidia/nemotron-3.5-lightning:free',model='kilo/nemotron-lightning';
  const h=harness({COUNCIL_OPENROUTER_KEY:'synthetic-key'});
  t.mock.method(globalThis,'fetch',async(u,o)=>{
    const url=String(u);assert.ok(url.includes('openrouter.ai'));
    if(url.endsWith('/key'))return Response.json({data:{is_free_tier:true,free_model_daily_requests:{remaining:20}}});
    if(url.endsWith('/models'))return Response.json({data:[{id,architecture:{input_modalities:['text'],output_modalities:['text']},pricing:{prompt:'0',completion:'0',request:'0'}}]});
    assert.equal(JSON.parse(o.body).model,id);
    return Response.json({model:id,usage:{cost:0},choices:[{message:{content:'Synthetic answer'},finish_reason:'stop'}]});
  });
  assert.equal((await(await h.request('/api/models')).json()).models.filter(x=>x.id===model).length,1);
  assert.equal((await(await harness().request('/api/models')).json()).models.some(x=>x.id===model),false);
  assert.equal((await h.completion(model,'Test','Test',new AbortController().signal)).reportedModel,id);
});

test('control center: private, historical and measured success separated, logs redact contents, quotas and pause persist',async t=>{
  const h=harness({COUNCIL_OPENROUTER_KEY:'synthetic-key'});
  assert.equal((await h.request('/api/control-center',undefined,{headers:{}})).status,401);
  const model='ovh/deepseek-v4-flash',sig=new AbortController().signal;
  let call=0;
  t.mock.method(globalThis,'fetch',async(u,o)=>{
    if(String(u).endsWith('/key'))return Response.json({data:{is_free_tier:true,free_model_daily_requests:{remaining:7}}});
    call++;
    return call===1?Response.json({choices:[{message:{content:'PRIVATE RESPONSE'}}]}):new Response('PRIVATE UPSTREAM BODY',{status:429,headers:{'Retry-After':'120'}});
  });
  await h.completion(model,'PRIVATE SYSTEM','PRIVATE QUESTION',sig);
  await h.completion(model,'PRIVATE SYSTEM','PRIVATE QUESTION',sig);
  h.restart();
  const data=await(await h.request('/api/control-center?live=1')).json();
  assert.equal(data.remoteOpenRouter.remaining,7);
  const m=data.models.find(x=>x.id===model);
  assert.equal(m.successes,1);assert.equal(m.failures,1);assert.equal(m.everWorked,true);assert.equal(m.selectable,false);
  assert.equal(data.quotas.global.used,2);
  assert.equal(data.models.find(x=>x.id==='openrouter/nemotron-ultra').verifiedRun,48839197990);
  assert.equal(data.models.find(x=>x.id==='horde/llama-3b').selectable,false);
  assert.equal(data.events.length,2);assert.equal(data.events[0].category,'HTTP 429');
  assert.doesNotMatch(JSON.stringify(data),/PRIVATE|synthetic-key/);
  h.db.prepare('INSERT INTO openrouter_quota VALUES (?,?)').run(new Date().toISOString().slice(0,10),45);
  const models=(await(await h.request('/api/models')).json()).models;
  assert.equal(models.find(x=>x.id==='openrouter/nemotron-ultra').selectable,false);
});


test('control center: blocked requests are not inference failures and survive restart',async t=>{
  const h=harness({COUNCIL_OPENROUTER_KEY:'synthetic-key'});
  let sent=0;
  t.mock.method(globalThis,'fetch',async(u,o)=>{
    if(String(u).endsWith('/key'))return Response.json({data:{is_free_tier:true,free_model_daily_requests:{remaining:0}}});
    sent++;return new Response('',{status:429,headers:{'Retry-After':'120'}});
  });
  const sig=new AbortController().signal, model='ovh/deepseek-v4-flash';
  await h.completion(model,'Test','Test',sig);
  await h.completion(model,'Test','Test',sig);
  await h.completion('openrouter/flint','Test','Test',sig);
  h.restart();
  const data=await(await h.request('/api/control-center')).json();
  assert.equal(sent,1);
  const ovh=data.models.find(m=>m.id===model);
  assert.equal(ovh.failures,1);assert.equal(ovh.blocked,1);
  const flint=data.models.find(m=>m.id==='openrouter/flint');
  assert.equal(flint.failures,0);assert.equal(flint.blocked,1);
  assert.deepEqual(data.events.map(e=>e.outcome),['blocked','blocked','error']);
});


test('Horde Qwen verified alias: one model, counted attempts, no fallback on provider limit',async t=>{
  const h=harness(), model='horde/qwen4-35b',alias='koboldcpp/Qwen4-35B-A3B';
  let sent=[],status=404,reported=alias;
  t.mock.method(globalThis,'fetch',async(u,o)=>{
    const requested=JSON.parse(o.body).model;sent.push(requested);
    if(requested!==alias)return new Response('',{status});
    return Response.json({model:reported,choices:[{message:{content:'703'},finish_reason:'stop'}]});
  });
  const sig=new AbortController().signal;
  const result=await h.completion(model,'Test','Test',sig);
  assert.equal(result.text,'703');assert.equal(result.reportedModel,alias);
  assert.equal(result.routeFallback,true);assert.equal(result.provider,'AI Horde');
  assert.deepEqual(sent,['Qwen/Qwen4-35B-A3B',alias]);
  assert.equal(h.db.prepare('SELECT used FROM quota').get().used,2);
  assert.equal((await(await h.request('/api/models')).json()).models.filter(x=>x.id===model).length,1);
  reported='different-model';
  assert.equal((await h.completion(model,'Test','Test',sig)).text,undefined);
  status=429;sent=[];
  assert.ok((await h.completion(model,'Test','Test',sig)).error);
  assert.deepEqual(sent,['Qwen/Qwen4-35B-A3B']);
  h.restart();sent=[];
  assert.ok((await h.completion(model,'Test','Test',sig)).error);
  assert.equal(sent.length,0);
});

test('without explicit selection all available models in the permitted mode are selected',async()=>{
  for(const mode of ['anonymous','api_key','all']){
    const h=harness({COUNCIL_OPENROUTER_KEY:'synthetic-key'});
    const catalog=(await(await h.request('/api/models?access='+mode)).json()).models.filter(m=>m.selectable);
    const response=await h.request('/api/discussions',{prompt:'Synthetic default selection',...(mode==='anonymous'?{}:{accessMode:mode})});
    assert.equal(response.status,202);
    const {id}=await response.json();
    const data=await(await h.request('/api/discussions/'+id)).json();
    assert.equal(data.rounds[0].accessMode,mode);
    assert.deepEqual(new Set(data.rounds[0].models),new Set(catalog.map(m=>m.id)));
  }
});

test('live agent state is persisted before provider returns and final duration is measured',async t=>{
  const h=harness();
  let unblock,entered;
  const gate=new Promise(r=>unblock=r), called=new Promise(r=>entered=r);
  t.mock.method(globalThis,'fetch',async()=>{entered();await gate;return Response.json({choices:[{message:{content:'Synthetic reply'}}]});});
  const response=await h.request('/api/discussions',{prompt:'Synthetic live state',models:['ovh/deepseek-v4-flash','horde/apertus-8b']});
  assert.equal(response.status,202);
  const {id}=await response.json();const work=h.alarm();
  try{
    await called;
    const d=await(await h.request('/api/discussions/'+id)).json();
    assert.ok(Object.values(d.rounds[0].replies).some(r=>r.running===true&&!r.text&&Number.isFinite(r.startedAt)));
  }finally{unblock();await work;}
  const result=await(await h.request('/api/discussions/'+id)).json();
  assert.ok(Object.values(result.rounds[0].replies).every(r=>r.text&&!r.running&&Number.isFinite(r.elapsedMs)));
});

test('Cloudflare runtime compatibility: redirect error unsupported; manual rejection preserves zero-cost guard',async t=>{
  const paths=[];
  t.mock.method(globalThis,'fetch',async(url,opts)=>{
    assert.equal(opts.redirect,'manual');
    paths.push(new URL(url).pathname);
    if(url.endsWith('/key'))return Response.json({data:{is_free_tier:true,free_model_daily_requests:{remaining:5}}});
    if(url.endsWith('/models'))return new Response('',{status:302,headers:{Location:'https://example.invalid'}});
    assert.fail('Unexpected inference after redirect');
  });
  const result=await openrouterFreeCompletion('synthetic-key','Test','Test',new AbortController().signal,()=>{assert.fail('No quota reservation');});
  assert.equal(result.httpStatus,302);
  assert.equal(paths.length,2);
  assert.equal(result.skipped,true);
});

test('strict access: anonymous default persists through restart, recovery, synthesis and continuation',async t=>{
  const h=harness({COUNCIL_OPENROUTER_KEY:'synthetic-key',COUNCIL_WORKERS_AI_ENABLED:'free-verified',COUNCIL_AI:{run(){throw Error('forbidden binding');}}});
  const calls=[];
  t.mock.method(globalThis,'fetch',async(u,o)=>{
    calls.push(String(u));assert.ok(!String(u).includes('openrouter.ai'));
    if(String(u).endsWith('/models'))return Response.json({data:[{id:'recursive/flint-v1.1:free',pricing:{prompt:'0',completion:'0'}},{id:'nvidia/nemotron-3-ultra-550b-a55b:free',pricing:{prompt:'0',completion:'0'}}]});
    const m=JSON.parse(o.body).model;
    if(m==='recursive/flint-v1.1:free'||m==='nvidia/nemotron-3-ultra-550b-a55b:free')return Response.json({model:m,usage:{cost:0},choices:[{message:{content:'Synthetic answer'},finish_reason:'stop'}]});
    if(m==='nvidia/nemotron-3.5-super-vl:free')return new Response('',{status:404});
    return Response.json({choices:[{message:{content:'Synthetic answer'},finish_reason:'stop'}]});
  });
  const a=await(await h.request('/api/models?access=anonymous')).json();
  assert.equal(a.models.length,15);assert.deepEqual(a.models.find(m=>m.id==='openrouter/flint').providers,['Kilo']);
  assert.deepEqual(a.models.find(m=>m.id==='kilo/nemotron-super').providers,['Kilo']);
  assert.equal((await h.request('/api/discussions',{prompt:'Test',models:['kilo/nemotron-lightning','horde/apertus-8b']})).status,400);
  const started=await h.request('/api/discussions',{prompt:'Test',models:['ovh/deepseek-v4-flash','horde/apertus-8b','kilo/nemotron-super']});
  assert.equal(started.status,202);const {id}=await started.json();h.restart();await h.alarm();
  let d=await(await h.request('/api/discussions/'+id)).json();
  assert.equal(d.rounds[0].accessMode,'anonymous');assert.equal(d.rounds[0].status,'complete');
  assert.equal((await h.request('/api/discussions/'+id+'/action',{action:'continue',accessMode:'all'})).status,400);
  assert.equal((await h.request('/api/discussions/'+id+'/action',{action:'continue'})).status,202);
  h.restart();await h.alarm();d=await(await h.request('/api/discussions/'+id)).json();
  assert.equal(d.rounds[1].accessMode,'anonymous');assert.equal(d.rounds[1].status,'complete');
  assert.ok(calls.length>4);assert.equal(calls.filter(u=>u.includes('openrouter.ai')).length,0);
});
test('strict access: keyed mode uses only authorised routes including hybrid and synthesis',async t=>{
  const h=harness({COUNCIL_OPENROUTER_KEY:'synthetic-key'});
  const calls=[];
  const ids=['recursive/flint-v1.1:free','nvidia/nemotron-3-ultra-550b-a55b:free','nvidia/nemotron-3.5-super-vl:free','meta/muse-ember-1.1:free','nvidia/nemotron-3.5-lightning:free'];
  t.mock.method(globalThis,'fetch',async(u,o)=>{
    const url=String(u);calls.push(url);assert.ok(url.includes('openrouter.ai'));
    if(url.endsWith('/key'))return Response.json({data:{is_free_tier:true,free_model_daily_requests:{remaining:20}}});
    if(url.endsWith('/models'))return Response.json({data:ids.map(id=>({id,architecture:{input_modalities:['text'],output_modalities:['text']},pricing:{prompt:'0',completion:'0',request:'0'}}))});
    const model=JSON.parse(o.body).model;return Response.json({model,usage:{cost:0},choices:[{message:{content:'Synthetic answer'},finish_reason:'stop'}]});
  });
  const a=await(await h.request('/api/models?access=api_key')).json();
  assert.equal(a.models.length,5);assert.deepEqual(a.models.find(m=>m.id==='kilo/nemotron-super').providers,['OpenRouter']);
  assert.equal((await h.request('/api/discussions',{prompt:'Test',accessMode:'api_key',models:['openrouter/flint','horde/apertus-8b']})).status,400);
  const started=await h.request('/api/discussions',{prompt:'Test',accessMode:'api_key',models:['openrouter/flint','kilo/nemotron-super']});
  assert.equal(started.status,202);const {id}=await started.json();h.restart();await h.alarm();
  const d=await(await h.request('/api/discussions/'+id)).json();
  assert.equal(d.rounds[0].accessMode,'api_key');assert.equal(d.rounds[0].status,'complete');
  assert.equal(d.rounds[0].replies['kilo/nemotron-super'].provider,'OpenRouter');
  assert.ok(calls.length>=9);
});

test('greeting audit: nine distinct models and thirteen observed routes; mode-aware, historical, no inference',async()=>{
 const h=harness({COUNCIL_OPENROUTER_KEY:'synthetic-key'});
 for(const [mode,expected] of [['anonymous',8],['api_key',5],['all',9]]){
  const {models}=await(await h.request('/api/models?access='+mode)).json();
  const tested=models.filter(m=>m.greetingTests.length);
  assert.equal(tested.length,expected);
  assert.equal(tested.flatMap(m=>m.greetingTests).length,mode==='all'?13:mode==='anonymous'?8:5);
  assert.ok(tested.every(m=>m.greetingTests.every(r=>(r.run===48878947411||r.run===48898209673||r.run===48899929770)&&(mode==='all'||r.mode===mode))));
 }
 assert.equal((await(await h.request('/api/settings')).json()).used,0);
});

test('Qwen Flash Next: exact identity, stop, anonymous mode and shared provider pause',async t=>{
 const h=harness();let calls=0;let exact=true;
 t.mock.method(globalThis,'fetch',async(u,o)=>{
  calls++;assert.match(String(u),/oai\.aihorde\.net/);
  assert.equal(JSON.parse(o.body).model,'Qwen/Qwen3.8-Flash-Next');
  return Response.json({model:exact?'Qwen/Qwen3.8-Flash-Next':'wrong',choices:[{message:{content:'Synthetic test'},finish_reason:'stop'}]});
 });
 const sig=new AbortController().signal;
 const result=await h.completion('horde/qwen-38-flash','Test','Test',sig,0,false,'anonymous');
 assert.equal(result.reportedModel,'Qwen/Qwen3.8-Flash-Next');assert.ok(result.text);
 exact=false;assert.ok(!(await h.completion('horde/qwen-38-flash','Test','Test',sig,0,false,'anonymous')).text);
 h.db.prepare('INSERT INTO model_pauses VALUES (?,?)').run('provider:https://oai.aihorde.net/v1/chat/completions',Date.now()+60000);
 assert.ok((await h.completion('horde/qwen-38-flash','Test','Test',sig,0,false,'anonymous')).skipped);assert.equal(calls,2);
});

test('keyed group schedules all five without self-inflicted provider concurrency errors',async t=>{
 const h=harness({COUNCIL_OPENROUTER_KEY:'synthetic-key'});
 const ids=['recursive/flint-v1.1:free','nvidia/nemotron-3-ultra-550b-a55b:free','nvidia/nemotron-3.5-super-vl:free','meta/muse-ember-1.1:free','nvidia/nemotron-3.5-lightning:free'];
 let active=0,peak=0;const actual=[];
 t.mock.method(globalThis,'fetch',async(u,o)=>{
   assert.match(String(u),/openrouter\.ai/);
   if(u.endsWith('/key'))return Response.json({data:{is_free_tier:true,free_model_daily_requests:{remaining:20}}});
   if(u.endsWith('/models'))return Response.json({data:ids.map(id=>({id,architecture:{input_modalities:['text'],output_modalities:['text']},pricing:{prompt:'0',completion:'0',request:'0'}}))});
   const model=JSON.parse(o.body).model;actual.push(model);active++;peak=Math.max(peak,active);
   await new Promise(resolve=>setTimeout(resolve,10));active--;
   return Response.json({model,usage:{cost:0},choices:[{message:{content:'Synthetic answer'},finish_reason:'stop'}]});
 });
 const {models}=await(await h.request('/api/models?access=api_key')).json();
 const start=await h.request('/api/discussions',{prompt:'Test',accessMode:'api_key',models:models.map(m=>m.id)});
 assert.equal(start.status,202);const {id}=await start.json();await h.alarm();
 const round=(await(await h.request('/api/discussions/'+id)).json()).rounds[0];
 assert.equal(round.status,'complete');assert.equal(Object.values(round.replies).filter(r=>r.text).length,5);
 assert.equal(peak,2);assert.equal(actual.length,6);
 assert.ok(Object.values(round.replies).every(r=>!r.retried&&!r.recovered));
 assert.equal((await(await h.request('/api/settings')).json()).used,6);
});

test('anonymous Kilo elite: no personal credential, exact price and identity, quota and shared pause',async t=>{
 const h=harness({COUNCIL_OPENROUTER_KEY:'synthetic-key'}), id='openrouter/flint', mid='recursive/flint-v1.1:free',sig=new AbortController().signal;
 let posts=0,price='0',returned=mid,cost=0,limit=false;
 t.mock.method(globalThis,'fetch',async(u,o)=>{
  assert.match(String(u),/ai-gateway\.kilo\.ai/);assert.ok(!o.headers?.Authorization);
  if(u.endsWith('/models'))return Response.json({data:[{id:mid,pricing:{prompt:price,completion:'0'}}]});
  posts++;assert.equal(JSON.parse(o.body).model,mid);
  if(limit)return new Response('',{status:429,headers:{'Retry-After':'7200'}});
  return Response.json({model:returned,usage:{cost},choices:[{message:{content:'Ciao!'},finish_reason:'stop'}]});
 });
 let result=await h.completion(id,'Test','Test',sig,0,false,'anonymous');assert.equal(result.provider,'Kilo');assert.equal(result.costVerifiedZero,true);
 price='0.1';assert.equal((await h.completion(id,'Test','Test',sig,0,false,'anonymous')).skipped,true);assert.equal(posts,1);
 price='0';returned='wrong';assert.ok(!(await h.completion(id,'Test','Test',sig,0,false,'anonymous')).text);
 returned=mid;cost=1;assert.ok(!(await h.completion(id,'Test','Test',sig,0,false,'anonymous')).text);
 cost=0;limit=true;assert.equal((await h.completion(id,'Test','Test',sig,0,false,'anonymous')).httpStatus,429);
 h.restart();assert.ok((await h.completion(id,'Test','Test',sig,0,false,'anonymous')).skipped);
 assert.equal(posts,4);const catalog=(await(await h.request('/api/models?access=anonymous')).json()).models;assert.equal(catalog.find(m=>m.id===id).selectable,false);assert.equal(catalog.find(m=>m.id==='kilo/nemotron-super').selectable,false);
});
