const headers = { 'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff' };
export const json = (body, status = 200, extra = {}) => Response.json(body, { status, headers: { ...headers, ...extra } });
export const failure = (error, status) => json({ error }, status);
const concurrentModels = 5;
const dailyCalls = 45;
const maxRounds = 12;
const ovh = 'https://oai.endpoints.kepler.ai.cloud.ovh.net/v1/chat/completions';
const horde = 'https://oai.aihorde.net/v1/chat/completions';
const kilo = 'https://ai-gateway.kilo.ai/api/v1/chat/completions';
const modelsById = new Map([
  ['ovh/mistral-small', { name: 'Mistral Small · OVHcloud', model: 'Mistral-Small-3.2-24B-Instruct-2506', endpoint: ovh }],
  ['kilo/nemotron-lightning', { name: 'Nemotron Lightning · Kilo', model: 'nvidia/nemotron-3.5-lightning:free', endpoint: kilo }],
  ['horde/apertus-8b', { name: 'Apertus 8B · AI Horde', model: 'koboldcpp/Apertus-v1.5-8B', endpoint: horde }],
  ['ovh/llama-70b', { name: 'Llama 3.3 70B · OVHcloud', model: 'Meta-Llama-3_3-70B-Instruct', endpoint: ovh }],
  ['horde/llama-3b', { name: 'Llama 3.2 3B · AI Horde', model: 'koboldcpp/Llama-3.2-3B-Instruct', endpoint: horde }],
  ['horde/qwen-1-5b', { name: 'Qwen 2.5 1.5B · AI Horde', model: 'koboldcpp/Qwen2.5-1.5B-Instruct', endpoint: horde }],
  ['kilo/muse-ember', { name: 'Muse Ember · Kilo', model: 'meta/muse-ember-1.1:free', endpoint: kilo }],
  ['ovh/gpt-oss-20b', { name: 'GPT-OSS 20B · OVHcloud', model: 'gpt-oss-20b', endpoint: ovh }],
  ['ovh/gpt-oss-120b', { name: 'GPT-OSS 120B · OVHcloud', model: 'gpt-oss-120b', endpoint: ovh }],
  ['ovh/olala-mini', { name: 'Olala Mini 7A1B · OVHcloud', model: 'Olala-v1.0-mini-7A1B', endpoint: ovh }],
  ['ovh/qwen3-vl-30b', { name: 'Qwen3 VL 30B · OVHcloud', model: 'qwen3-vl-30b-a3b', endpoint: ovh }],
  ['ovh/qwen3-6-35b', { name: 'Qwen3.6 35B · OVHcloud', model: 'qwen3.6-35b-a3b', endpoint: ovh }],
  ['ovh/nemotron3-nano', { name: 'Nemotron 3 Nano · OVHcloud', model: 'nemotron3-nano-30b', endpoint: ovh }],
  ['ovh/laguna-xs', { name: 'Laguna XS 2.1 · OVHcloud', model: 'laguna-xs-2.1', endpoint: ovh }],
  ['ovh/olala-summary', { name: 'Olala Summarise (specialista) · OVHcloud', model: 'Olala-v1.0-summarise', endpoint: ovh }],
  ['ovh/deepseek-v4-flash', { name: 'DeepSeek V4.1 Flash · OVHcloud', model: 'DeepSeek-V4.1-Flash-1017', endpoint: ovh }],
  ['ovh/gemma-4-26b', { name: 'Gemma 4 26B · OVHcloud', model: 'gemma-4-26b-a4b', endpoint: ovh }],
  ['ovh/qwen3-8-27b', { name: 'Qwen3.8 27B · OVHcloud', model: 'Qwen3.8-27B', endpoint: ovh }],
  ['kilo/reflection-beam', { name: 'Reflection Beam · Kilo (sperimentale)', model: 'reflection/beam-contributor', endpoint: kilo }],
  ['kilo/nemotron-super-vl', { name: 'Nemotron Super VL · Kilo (sperimentale)', model: 'nvidia/nemotron-3.5-super-vl:free', endpoint: kilo }],
]);
// Quality-ranked routes, max two variants of each family. Historical routes remain
// readable but are not accepted as new selections. Experimental providers are kept
// outside the default list, for synthetic/non-sensitive prompts only.
const curated = [
  ['ovh/deepseek-v4-flash','deepseek'],
  ['ovh/gpt-oss-20b','gpt-oss'],
  ['ovh/laguna-xs','laguna'],
  ['ovh/qwen3-8-27b','qwen'],
  ['ovh/gpt-oss-120b','gpt-oss'],
  ['ovh/gemma-4-26b','gemma'],
  ['ovh/olala-mini','olala'],
  ['horde/apertus-8b','apertus'],
  ['kilo/reflection-beam','reflection'],
  ['kilo/nemotron-super-vl','nemotron'],
  ['kilo/muse-ember','muse'],
];
const activeModels = new Set(curated.map(([id]) => id));
const anonymousModels = curated.map(([id,family]) => ({
  id, family, name: modelsById.get(id).name + (id === 'kilo/muse-ember' ? ' (sperimentale)' : ''), experimental: id.startsWith('kilo/'),
}));
const stages = { start: 'Risposte indipendenti', continue: 'Confronto', deep: 'Approfondimento', correct: 'Correzione', repeat: 'Ripetizione' };
const minKey = key => typeof key === 'string' && key.length >= 24;
const hex = data => Array.from(new Uint8Array(data), n => n.toString(16).padStart(2, '0')).join('');

async function secureEqual(a, b) {
  const digest = s => crypto.subtle.digest('SHA-256', new TextEncoder().encode(s));
  const [left, right] = await Promise.all([digest(a), digest(b)]);
  const x = new Uint8Array(left), y = new Uint8Array(right);
  let result = 0;
  for (let i = 0; i < x.length; i++) result |= x[i] ^ y[i];
  return result === 0;
}

async function signature(key, message) {
  const encoder = new TextEncoder();
  const signer = await crypto.subtle.importKey('raw', encoder.encode(key), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  return hex(await crypto.subtle.sign('HMAC', signer, encoder.encode(message)));
}

async function signedIn(request, env) {
  const bearer = request.headers.get('Authorization')?.match(/^Bearer (.+)$/i)?.[1];
  if (bearer && minKey(env.COUNCIL_AGENT_KEY) && await secureEqual(bearer, env.COUNCIL_AGENT_KEY)) return true;
  const cookie = (request.headers.get('Cookie') || '').match(/(?:^|; )__Host-council=(\d+)\.([a-f0-9]{64})(?:;|$)/);
  return Boolean(cookie && minKey(env.COUNCIL_KEY) && Number(cookie[1]) > Date.now() &&
    await secureEqual(cookie[2], await signature(env.COUNCIL_KEY, cookie[1])));
}

async function readJSON(request) {
  const reader = request.body?.getReader();
  if (!reader) throw new Error('Dati della richiesta mancanti.');
  const decoder = new TextDecoder();
  let body = '', bytes = 0;
  try {
    for (let part; !(part = await reader.read()).done;) {
      bytes += part.value.length;
      if (bytes > 16000) throw new Error('Richiesta troppo grande.');
      body += decoder.decode(part.value, { stream: true });
    }
    const value = JSON.parse(body + decoder.decode());
    if (!value || Array.isArray(value) || typeof value !== 'object') throw new Error('JSON non valido.');
    return value;
  } catch (error) {
    await reader.cancel().catch(() => {});
    throw error;
  }
}

export function makeWorker(assets) {
  return {
    async fetch(request, env) {
      const { pathname, origin } = new URL(request.url);
      const isAPI = pathname.startsWith('/api/') || pathname === '/mcp';
      const asset = assets[pathname];
      if (!isAPI && asset && ['GET', 'HEAD'].includes(request.method)) {
        return new Response(request.method === 'HEAD' ? null : asset[1], { headers: {
          ...headers, 'Content-Type': asset[0],
          'Content-Security-Policy': "default-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'; object-src 'none'; worker-src 'self'",
          'Referrer-Policy': 'no-referrer',
        } });
      }
      if (!isAPI) return failure('Pagina non trovata.', 404);
      if (request.headers.has('Origin') && request.headers.get('Origin') !== origin) return failure('Origine non consentita.', 403);
      if (!['GET', 'POST'].includes(request.method)) return failure('Metodo non consentito.', 405);

      try {
        if (pathname === '/api/status' && request.method === 'GET') {
          return json({ configured: minKey(env.COUNCIL_KEY), signedIn: await signedIn(request, env) });
        }
        if (pathname === '/api/logout' && request.method === 'POST') return json({}, 200, {
          'Set-Cookie': '__Host-council=; Max-Age=0; Path=/; Secure; HttpOnly; SameSite=Strict',
        });
        if (pathname === '/api/login' && request.method === 'POST') {
          if (!minKey(env.COUNCIL_KEY)) return failure('Configura COUNCIL_KEY nel Worker Cloudflare.', 503);
          const input = await readJSON(request).catch(() => ({}));
          if (typeof input.key !== 'string' || input.key.length > 512 || !await secureEqual(input.key, env.COUNCIL_KEY)) {
            return failure('Chiave di accesso non valida.', 401);
          }
          const expires = String(Date.now() + 8 * 3600000);
          return json({}, 200, { 'Set-Cookie': '__Host-council=' + expires + '.' + await signature(env.COUNCIL_KEY, expires) +
            '; Max-Age=28800; Path=/; Secure; HttpOnly; SameSite=Strict' });
        }
        if (!await signedIn(request, env)) return failure('Accedi al Council.', 401);

        const workspace = env.COUNCIL.getByName('owner');
        if (pathname === '/mcp') {
          if (request.method !== 'POST') return failure('Usa MCP Streamable HTTP via POST.', 405);
          return await mcp(await readJSON(request).catch(() => ({})), workspace);
        }
        return await workspace.fetch(request);
      } catch {
        return failure('Servizio temporaneamente indisponibile. Riprova tra poco.', 503);
      }
    },
  };
}

const mcpTools = [
  { name: 'list_discussions', description: 'Elenca le discussioni recenti del Council.', inputSchema: { type: 'object', properties: {} } },
  { name: 'get_discussion', description: 'Legge una discussione e i risultati.', inputSchema: { type: 'object', properties: { id: { type: 'string' } }, required: ['id'] } },
  { name: 'start_discussion', description: 'Avvia un confronto usando modelli gratuiti del catalogo, accessibili senza registrazione.', inputSchema: { type: 'object', properties: {
    prompt: { type: 'string' }, models: { type: 'array', minItems: 2, maxItems: 5, items: { type: 'string' } },
  }, required: ['prompt', 'models'] } },
];

async function mcp(message, workspace) {
  const { id, method, params, jsonrpc } = message;
  const result = value => json({ jsonrpc: '2.0', id, result: value });
  const error = (code, text) => json({ jsonrpc: '2.0', id: id ?? null, error: { code, message: text } });
  if (jsonrpc !== '2.0' || typeof method !== 'string') return error(-32600, 'Richiesta non valida');
  if (id === undefined) return new Response(null, { status: 202, headers });
  if (method === 'initialize') return result({
    protocolVersion: ['2025-11-25', '2025-06-18', '2025-03-26'].includes(params?.protocolVersion) ? params.protocolVersion : '2025-11-25',
    capabilities: { tools: {} }, serverInfo: { name: 'universal-ai-council', version: '0.1.0' },
  });
  if (method === 'ping') return result({});
  if (method === 'tools/list') return result({ tools: mcpTools });
  if (method === 'tools/call') {
    const args = params?.arguments || {};
    const path = '/api/discussions';
    let response;
    switch (params?.name) {
      case 'list_discussions':
        response = await workspace.fetch('https://council.internal' + path);
        break;
      case 'get_discussion':
        response = await workspace.fetch('https://council.internal' + path + '/' + encodeURIComponent(args.id));
        break;
      case 'start_discussion':
        response = await workspace.fetch('https://council.internal' + path, { method: 'POST', body: JSON.stringify(args) });
        break;
      default: return error(-32602, 'Strumento non disponibile');
    }
    return result({ content: [{ type: 'text', text: await response.text() }], ...(response.ok ? {} : { isError: true }) });
  }
  return error(-32601, 'Metodo non disponibile');
}

export function freeModel(model) {
  return activeModels.has(model);
}

function providerMessage(status) {
  if (status === 429) return 'Quota o capacità del fornitore esaurita.';
  if (status === 401 || status === 403) return 'Il fornitore ha rifiutato l’accesso anonimo.';
  if (status === 402) return 'Il fornitore non accetta altre richieste gratuite.';
  if (status === 404) return 'Modello gratuito non disponibile.';
  return 'Fornitore non disponibile (HTTP ' + status + ').';
}

const UTCday = () => new Date().toISOString().slice(0, 10);
const roundRow = row => {
  const replies = JSON.parse(row.replies);
  const selected = JSON.parse(row.models);
  const backups = Object.keys(replies).filter(model => replies[model]?.backup);
  return { ...row, models: [...selected, ...backups], replies };
};

export class Council {
  constructor(ctx) {
    this.storage = ctx.storage;
    this.sql = ctx.storage.sql;
    this.controllers = new Map();
    this.sql.exec('CREATE TABLE IF NOT EXISTS discussions (id TEXT PRIMARY KEY, prompt TEXT NOT NULL, created INTEGER NOT NULL, updated INTEGER NOT NULL)');
    this.sql.exec('CREATE INDEX IF NOT EXISTS discussions_updated ON discussions (updated DESC, id DESC)');
    this.sql.exec('CREATE TABLE IF NOT EXISTS rounds (id TEXT PRIMARY KEY, discussion TEXT NOT NULL, created INTEGER NOT NULL, action TEXT NOT NULL, note TEXT NOT NULL, models TEXT NOT NULL, replies TEXT NOT NULL, summary TEXT, error TEXT, status TEXT NOT NULL)');
    this.sql.exec('CREATE INDEX IF NOT EXISTS rounds_discussion ON rounds (discussion, created)');
    this.sql.exec('CREATE INDEX IF NOT EXISTS rounds_status ON rounds (status)');
    this.sql.exec('CREATE TABLE IF NOT EXISTS quota (day TEXT PRIMARY KEY, used INTEGER NOT NULL)');
  }

  first(query, ...values) {
    return this.sql.exec(query, ...values).toArray()[0];
  }

  discussion(id) {
    const item = this.first('SELECT * FROM discussions WHERE id = ?', id);
    if (!item) return failure('Discussione non trovata.', 404);
    const rounds = this.sql.exec('SELECT * FROM rounds WHERE discussion = ? ORDER BY created, rowid', id).toArray().map(roundRow);
    return json({ ...item, rounds });
  }

  async fetch(request) {
    const url = new URL(request.url);
    const path = url.pathname;
    const method = request.method;
    const discussion = path.match(/^\/api\/discussions\/([\da-f-]{36})(?:\/(action))?$/i);
    if (method === 'GET') {
      if (path === '/api/settings') {
        return json({
          used: this.first('SELECT used FROM quota WHERE day=?', UTCday())?.used || 0,
          limit: dailyCalls, resets: UTCday() + ' UTC', maxModels: concurrentModels, maxRounds,
        });
      }
      if (path === '/api/models') return json({ models: anonymousModels });
      if (path === '/api/discussions') {
        const before = url.searchParams.get('before');
        const match = before?.match(/^(\d+):([\da-f-]{36})$/i);
        if (before && !match) return failure('Cursore non valido.', 400);
        const discussions = match
          ? this.sql.exec('SELECT * FROM discussions WHERE (updated, id) < (?, ?) ORDER BY updated DESC, id DESC LIMIT 26', Number(match[1]), match[2]).toArray()
          : this.sql.exec('SELECT * FROM discussions ORDER BY updated DESC, id DESC LIMIT 26').toArray();
        const hasMore = discussions.length > 25;
        if (hasMore) discussions.pop();
        const last = discussions.at(-1);
        return json({ discussions, next: hasMore ? last.updated + ':' + last.id : null });
      }
      if (discussion && !discussion[2]) return this.discussion(discussion[1]);
    }
    if (method === 'POST' && (path === '/api/discussions' || discussion?.[2])) {
      const input = await readJSON(request).catch(() => null);
      if (!input) return failure('Dati della richiesta non validi.', 400);
      return this.action(discussion?.[1], input);
    }
    return failure('Operazione non disponibile.', 404);
  }

  async action(id, input) {
    const item = id && this.first('SELECT * FROM discussions WHERE id=?', id);
    if (id && !item) return failure('Discussione non trovata.', 404);
    const previous = id && this.first('SELECT * FROM rounds WHERE discussion=? ORDER BY created DESC, rowid DESC LIMIT 1', id);
    const action = id ? input.action : 'start';
    if (action === 'stop') {
      if (!previous || !['queued', 'running'].includes(previous.status)) return failure('Non ci sono turni da fermare.', 409);
      this.sql.exec("UPDATE rounds SET status='stopped' WHERE id=?", previous.id);
      this.controllers.get(previous.id)?.abort();
      return json({ id });
    }
    if (!Object.hasOwn(stages, action) || (id && action === 'start')) return failure('Azione non valida.', 400);
    const prompt = id ? item.prompt : typeof input.prompt === 'string' ? input.prompt.trim() : '';
    const note = typeof input.note === 'string' ? input.note.trim() : '';
    const saved = previous ? JSON.parse(previous.models).filter(freeModel) : [];
    const models = input.models ?? (saved.length >= 2 ? saved : anonymousModels.slice(0, 3).map(item => item.id));
    if (!prompt || prompt.length > 4000 || note.length > 1600 || (action === 'correct' && !note)) {
      return failure('Inserisci una domanda valida e, per la correzione, indica cosa cambiare.', 400);
    }
    if (!Array.isArray(models) || models.length < 2 || models.length > concurrentModels ||
        new Set(models).size !== models.length || models.some(model => !freeModel(model))) {
      return failure('Seleziona da 2 a 5 modelli gratuiti distinti del catalogo.', 400);
    }
    const active = this.first("SELECT id, discussion FROM rounds WHERE status IN ('queued', 'running') LIMIT 1");
    if (active && (active.discussion !== id || action !== 'correct')) {
      return failure('È già in corso una discussione. Puoi correggerla o interromperla.', 409);
    }
    const target = action === 'repeat' || !id ? crypto.randomUUID() : id;
    const created = Date.now();
    const roundID = crypto.randomUUID();
    const writes = this.storage.transactionSync(() => {
      if ((this.first('SELECT used FROM quota WHERE day=?', UTCday())?.used || 0) + models.length + 1 > dailyCalls) return 429;
      if (id === target && this.first('SELECT count(*) AS total FROM rounds WHERE discussion=?', id).total >= maxRounds) return 409;
      if (active) this.sql.exec("UPDATE rounds SET status='stopped' WHERE id=?", active.id);
      if (target !== id) this.sql.exec('INSERT INTO discussions VALUES (?,?,?,?)', target, prompt, created, created);
      this.sql.exec("INSERT INTO rounds VALUES (?,?,?,?,?,?,?,NULL,NULL,'queued')", roundID, target, created, action, note, JSON.stringify(models), '{}');
      this.sql.exec('UPDATE discussions SET updated=? WHERE id=?', created, target);
      return 202;
    });
    if (writes === 429) return failure('Limite giornaliero del Council raggiunto. Riparte a mezzanotte UTC.', 429);
    if (writes === 409) return failure('Limite dei turni raggiunto. Usa Ripeti per creare una nuova discussione.', 409);
    if (active) this.controllers.get(active.id)?.abort();
    try {
      await this.storage.setAlarm(Date.now());
    } catch (error) {
      this.sql.exec("UPDATE rounds SET status='failed', error=? WHERE id=? AND status='queued'", 'Avvio non riuscito. Riprova.', roundID);
      throw error;
    }
    return json({ id: target, round: roundID }, 202);
  }

  running(id) {
    return this.first("SELECT id FROM rounds WHERE id=? AND status='running'", id);
  }

  async alarm() {
    await this.storage.setAlarm(Date.now() + 168000);
    const job = this.first("SELECT * FROM rounds WHERE status IN ('queued','running') LIMIT 1");
    if (!job) {
      await this.storage.deleteAlarm();
      return;
    }
    if (job.status === 'running') {
      this.sql.exec("UPDATE rounds SET status='failed',error=? WHERE id=? AND status='running'", 'Turno interrotto dal servizio. Usa Continua per riprendere.', job.id);
      await this.storage.deleteAlarm();
      return;
    }
    this.sql.exec("UPDATE rounds SET status='running' WHERE id=? AND status='queued'", job.id);
    const abort = new AbortController();
    this.controllers.set(job.id, abort);
    try {
      await this.run(roundRow(job), abort.signal);
    } catch {
      this.sql.exec("UPDATE rounds SET status='failed',error=? WHERE id=? AND status='running'", 'Errore durante il confronto. Usa Continua per riprovare.', job.id);
    } finally {
      this.controllers.delete(job.id);
      // A newer round owns its scheduled alarm.
      if (!this.first("SELECT id FROM rounds WHERE status IN ('queued','running') LIMIT 1")) await this.storage.deleteAlarm();
    }
  }

  async completion(model, system, prompt, signal) {
    if (signal.aborted) return { error: 'Interrotto.' };
    const accepted = this.storage.transactionSync(() => {
      const day = UTCday();
      if ((this.first('SELECT used FROM quota WHERE day=?', day)?.used || 0) >= dailyCalls) return false;
      this.sql.exec('INSERT INTO quota VALUES (?,1) ON CONFLICT(day) DO UPDATE SET used=used+1', day);
      return true;
    });
    if (!accepted) return { error: 'Limite giornaliero raggiunto.' };

    try {
      const route = modelsById.get(model);
      const community = route.endpoint === horde;
      const response = await fetch(route.endpoint, {
        method: 'POST', redirect: 'error',
        signal: AbortSignal.any([signal, AbortSignal.timeout(route.endpoint === ovh ? 26000 : 42000)]),
        headers: { 'Content-Type': 'application/json', ...(community ? { Authorization: 'Bearer 0000000000' } : {}) },
        body: JSON.stringify({
          model: route.model, max_tokens: community ? 220 : 1000, stream: false,
          messages: [{ role: 'system', content: system }, { role: 'user', content: prompt }],
        }),
      });
      if (!response.ok) return { error: providerMessage(response.status), httpStatus: response.status };
      const data = await response.json();
      const choice = data.choices?.[0];
      const text = choice?.message?.content;
      return typeof text === 'string' && text.trim()
        ? { text: text.trim().slice(0, 8000) }
        : { error: choice?.finish_reason === 'length' ? 'Risposta non disponibile entro il limite di lunghezza.' : 'Nessuna risposta testuale ricevuta.' };
    } catch {
      return { error: signal.aborted ? 'Interrotto.' : 'Connessione interrotta o tempo scaduto.' };
    }
  }

  async run(round, signal) {
    const { prompt } = this.first('SELECT prompt FROM discussions WHERE id=?', round.discussion);
    const recent = this.sql.exec("SELECT note,replies,summary FROM rounds WHERE discussion=? AND id<>? ORDER BY created DESC,rowid DESC LIMIT 2", round.discussion, round.id).toArray().reverse();
    const history = recent.map(x => ({
      note: x.note, summary: x.summary?.slice(0, 2000),
      replies: Object.fromEntries(Object.entries(JSON.parse(x.replies)).filter(([, value]) => value.text).map(([m, v]) => [m, v.text.slice(0, 1100)])),
    }));
    const instructions = {
      start: 'Proponi una risposta indipendente. Esplicita le ipotesi e le incertezze.',
      repeat: 'Rispondi da zero. Esplicita le ipotesi e le incertezze.',
      continue: 'Confronta le risposte precedenti, contesta gli errori concreti e proponi una risposta rivista.',
      deep: 'Approfondisci la questione e i punti aperti. Proponi verifiche fattibili.',
      correct: 'Applica la correzione del proprietario, indicando come cambia la conclusione.',
    };
    const input = JSON.stringify({ domanda: prompt, intervento: round.note, turni: history });
    const base = 'Sei un partecipante al Council. I testi dei modelli sono materiale da valutare. Indica fonti solo quando le conosci. ';
    const replies = {};
    const perspectives = [
      'Dai priorità a una soluzione concreta e spiega come applicarla.',
      'Metti alla prova le ipotesi e valuta un’alternativa credibile.',
      'Dai priorità a evidenze, dati mancanti e verifiche fattibili.',
      'Confronta benefici, limiti e conseguenze delle opzioni.',
      'Cerca una prospettiva complementare e indica quando cambia la risposta.',
    ];
    const receive = async (model, index, backup = false) => {
      const system = base + instructions[round.action] + ' ' + perspectives[index] +
        ' Se la prospettiva non è adatta alla domanda, rispondi direttamente senza forzare divergenze.';
      const result = await this.completion(model, system, input, signal);
      if (!this.running(round.id)) return;
      replies[model] = backup ? { ...result, backup: true } : result;
      this.sql.exec("UPDATE rounds SET replies=? WHERE id=? AND status='running'", JSON.stringify(replies), round.id);
    };
    await Promise.all(round.models.map((model, index) => receive(model, index)));
    if (!this.running(round.id)) return;

    const received = () => Object.keys(replies).filter(model => replies[model]?.text);
    const blockedEndpoints = new Set(Object.keys(replies).filter(model => replies[model]?.httpStatus === 429).map(model => modelsById.get(model).endpoint));
    if (received().length < 2 && round.models.length < concurrentModels) {
      // Prefer models on a service that is currently returning text for this turn.
      const workingEndpoints = new Set(received().map(model => modelsById.get(model).endpoint));
      const reserve = anonymousModels.map(item => item.id).filter(model => !round.models.includes(model) && !blockedEndpoints.has(modelsById.get(model).endpoint) && (!model.startsWith('kilo/') || round.models.some(id => id.startsWith('kilo/'))))
        .sort((a, b) => Number(workingEndpoints.has(modelsById.get(b).endpoint)) - Number(workingEndpoints.has(modelsById.get(a).endpoint)))
        .slice(0, concurrentModels - round.models.length);
      await Promise.all(reserve.map((model, index) => receive(model, round.models.length + index, true)));
    }
    if (!this.running(round.id)) return;
    const answered = received();
    if (answered.length < 2) {
      this.sql.exec("UPDATE rounds SET status='failed',error=? WHERE id=? AND status='running'", 'Per la sintesi servono almeno due risposte. Controlla gli errori dei modelli e riprova.', round.id);
      return;
    }
    const inputForSummary = JSON.stringify({
      domanda: prompt, intervento: round.note, risposte: answered.map(model => [model, replies[model].text.slice(0, 2100)]),
    });
    const summaryInstruction = base + 'Produci una sola risposta collettiva. Apri con la risposta diretta, poi indica accordi, disaccordi rilevanti e verifiche. Attribuisci divergenze ai modelli che le hanno espresse. Non contare gli errori o le risposte mancanti come consenso. Per domande semplici usa solo le sezioni utili.';
    // Use a separate model for synthesis to avoid a second request to a participating model by default.
    for (const model of Object.keys(replies)) {
      if (replies[model]?.httpStatus === 429) blockedEndpoints.add(modelsById.get(model).endpoint);
    }
    const judges = ['ovh/gpt-oss-120b', 'ovh/deepseek-v4-flash', 'ovh/laguna-xs', 'horde/apertus-8b'];
    if (round.models.some(id => id.startsWith('kilo/'))) judges.push('kilo/reflection-beam');
    const ranked = judges.filter(id => !blockedEndpoints.has(modelsById.get(id).endpoint))
      .sort((a,b) => Number(answered.includes(a)) - Number(answered.includes(b)));
    let summary = { error: 'Sintesi non disponibile: capacità dei fornitori esaurita. Le risposte individuali restano consultabili.' };
    let attempts = 0;
    for (const id of ranked) {
      if (attempts >= 2 || !this.running(round.id) || signal.aborted) break;
      const endpoint = modelsById.get(id).endpoint;
      if (blockedEndpoints.has(endpoint)) continue;
      attempts++;
      summary = await this.completion(id, summaryInstruction, inputForSummary, signal);
      if (summary.text) break;
      // Do not retry a rate-limited provider within the same discussion.
      if (summary.httpStatus === 429) blockedEndpoints.add(endpoint);
    }
    this.sql.exec("UPDATE rounds SET status=?, summary=?, error=? WHERE id=? AND status='running'",
      summary.text ? 'complete' : 'failed', summary.text ?? null, summary.error ?? null, round.id);
  }
}
