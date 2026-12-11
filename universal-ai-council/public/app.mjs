const byId = id => document.getElementById(id);
const show = (id, value) => { byId(id).hidden = !value; };
const status = message => { byId('status').textContent = message || ''; };
const stages = { start: 'Risposte indipendenti', continue: 'Confronto', deep: 'Approfondimento', correct: 'Correzione', repeat: 'Ripetizione' };
const states = { queued: 'In coda', running: 'In corso', complete: 'Completato', stopped: 'Interrotto', failed: 'Da riprendere' };
const lastKey = 'council-last-discussion';
let installPrompt;
let recommended = [];
const modelNames = new Map();
const priority=['openrouter/nemotron-ultra','ovh/deepseek-v4-flash','ovh/gpt-oss-120b','kilo/nemotron-super','horde/qwen4-35b','ovh/qwen3-8-27b','ovh/gemma-4-26b','kilo/nemotron-lightning','kilo/muse-ember','openrouter/flint','ovh/gpt-oss-20b','cloudflare/glm-4.7-flash','ovh/laguna-xs','kilo/reflection-beam','horde/apertus-8b','ovh/olala-mini'];
const rank=id=>priority.includes(id)?priority.indexOf(id):priority.length;
const healthDate=t=>t?retryFormat.format(t):'mai registrata';
function renderHealth(data){
  const q=data.quotas;
  const list=byId('provider-quotas');list.replaceChildren();
  for(const [name,value] of Object.entries(q)){
    if(value.configured===false)continue;
    const label=name==='workspace'?'Council':name;
    list.append(create('li',label+': '+(value.kind==='local'?value.remaining+' / '+value.limit+' chiamate interne residue · reset '+healthDate(value.resetAt):'limite del fornitore non comunicato')+(value.retryAt?' · '+retryLabel(value.retryAt):'')));
  }
  const log=byId('health-events');log.replaceChildren();
  const errors=data.events.filter(e=>e.outcome!=='success');
  for(const e of errors)log.append(create('li',healthDate(e.at)+' · '+(modelNames.get(e.model)||e.model)+' · '+e.provider+' · '+(e.outcome==='blocked'?'Non inviata':'Errore')+' · '+e.code));
  if(!errors.length)log.append(create('li','Nessun errore recente registrato.'));
  byId('health-summary').textContent=data.models.filter(m=>m.health.everAnswered).length+' / '+data.models.length+' modelli hanno risposto almeno una volta dal nuovo monitoraggio.';
}
const retryFormat = new Intl.DateTimeFormat('it-IT', { dateStyle: 'short', timeStyle: 'short' });
const retryLabel = timestamp => 'Riprova dopo il ' + retryFormat.format(timestamp);
const state = { discussion: null, target: null, next: null, timer: null, busy: false, modelsLoaded: false, settings: null };

function create(tag, label, style) {
  const element = document.createElement(tag);
  if (label) element.textContent = label;
  if (style) element.className = style;
  return element;
}

async function api(path, body) {
  const url = '/api/' + path;
  const response = await fetch(url, body === undefined ? { cache: 'no-store' } : {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
  });
  const result = await response.json();
  if (!response.ok) {
    if (response.status === 401 && path !== 'login') lock();
    throw new Error(result.error || 'Errore del servizio.');
  }
  return result;
}

function view(page) {
  const panels = { start: ['start-screen', 'new'], archive: ['archive', 'history'], discussion: ['discussion', 'resume'] };
  for (const [viewName, [panel, tab]] of Object.entries(panels)) {
    show(panel, viewName === page);
    if (viewName === page) byId(tab).setAttribute('aria-current', 'page');
    else byId(tab).removeAttribute('aria-current');
  }
  byId('account-menu').open = byId('action-menu').open = false;
  if (page !== 'discussion') {
    state.target = null;
    clearTimeout(state.timer);
  }
  status('');
}

function lock() {
  view('start');
  show('workspace', false);
  show('account-menu', false);
  show('login', true);
  show('install-help', false);
  state.discussion = null;
  byId('items').replaceChildren();
  byId('rounds').replaceChildren();
  byId('provider-quotas').replaceChildren();byId('health-events').replaceChildren();byId('health-summary').textContent='';
  byId('question').textContent = '';
  byId('prompt').value = byId('note').value = '';
}

async function updateSettings() {
  state.settings = await api('settings');
  byId('quota').textContent = state.settings.used + ' / ' + state.settings.limit + ' chiamate interne oggi. Le quote dei fornitori sono separate. Ripristino alle 01:00 italiane in inverno (mezzanotte UTC).';
  buttons();
}

async function loadModels() {
  byId('reload').disabled = true;
  try {
    await updateSettings();
    const previous = new Set(selected());
    const data = await api('health');
    const models = [...data.models].sort((a,b)=>rank(a.id)-rank(b.id));
    const ready = models.filter(model => model.selectable);
    const available = new Set(ready.map(model => model.id));
    const preferred = ready.filter(model => !model.experimental);
    recommended = preferred.slice(0, 3).map(model => model.id);
    if(recommended.length<2)recommended=ready.slice(0,3).map(model=>model.id);
    for (const { id, name } of models) modelNames.set(id, name);
    const kept = [...previous].filter(id => available.has(id));
    const selectedIds = new Set(kept.length >= 2 ? kept : recommended);
    renderHealth(data);
    const choices = models.map(({ id, name, retryAt, providers, health, selectable, experimental },index) => {
      const row = create('label');
      const check = document.createElement('input');
      check.type = 'checkbox';
      check.value = id;
      check.disabled = !selectable;
      check.checked = !check.disabled && selectedIds.has(id);
      const label = create('span', (index+1)+'. '+name);
      label.append(create('small',selectable?'Selezionabile':retryAt?'In pausa':'Quota interna esaurita','model-note'));
      label.append(create('small',health.everAnswered?'Ha risposto · '+health.successes+' OK / '+health.errors+' errori · ultimo OK '+healthDate(health.lastSuccess):'Nessuna risposta registrata dal nuovo monitoraggio'+(health.errors?' · '+health.errors+' errori':''),'model-note'));
      if (health.priorProbe) label.append(create('small','Collaudo reale precedente superato · '+health.priorProbe,'model-note'));
      if (retryAt) label.append(create('small', retryLabel(retryAt), 'model-note'));
      if (providers?.length>1) label.append(create('small', 'Fornitori: '+providers.join(' → '), 'model-note'));
      if (experimental) label.append(create('small', 'Solo prove non riservate · servizio esterno', 'model-note'));
      row.append(check, label);
      return row;
    });
    byId('models').replaceChildren(...choices);
    state.modelsLoaded = choices.length > 0;
    if (ready.length < 2) {
      byId('model-settings').open = true;
      status('Servono almeno due modelli gratuiti disponibili. Tocca Aggiorna modelli per riprovare.');
    }
  } catch (error) {
    byId('model-settings').open = true;
    throw error;
  } finally {
    byId('reload').disabled = false;
    buttons();
  }
}

function selected() {
  return Array.from(byId('models').querySelectorAll('input:checked'), value => value.value);
}

function activeRound() {
  return ['queued', 'running'].includes(state.discussion?.rounds.at(-1)?.status);
}

function buttons() {
  const count = selected().length;
  byId('model-count').textContent = count
    ? count + (count === 1 ? ' modello gratuito' : ' modelli gratuiti') + ' · Modifica'
    : state.busy && !state.modelsLoaded ? 'Caricamento dei modelli gratuiti…' : 'Modelli gratuiti · Apri';
  const remaining = state.settings ? Math.max(0, state.settings.limit - state.settings.used) : 0;
  byId('start-button').disabled = state.busy || count < 2 || remaining < 3;
  byId('select-all').disabled = byId('select-defaults').disabled = state.busy || !state.modelsLoaded;
  const setup = byId('setup-help');
  let message = '';
  if (state.settings && count >= 2) {
    if (remaining < 3) message = 'Servono almeno 3 chiamate disponibili. La quota riparte a mezzanotte UTC.';
    else if (count + 1 > remaining) message = 'Con la quota di oggi posso interrogare fino a ' + (remaining - 1) + ' dei modelli scelti e tenere una chiamata per la sintesi.';
  }
  setup.textContent = message;
  setup.hidden = !message;
  const active = activeRound();
  show('stop', active);
  show('continue', !active);
  byId('stop').disabled = state.busy || !state.discussion;
  byId('continue').disabled = state.busy || !state.discussion || remaining < 3;
  for (const button of byId('actions').querySelectorAll('button')) {
    button.disabled = state.busy || !state.discussion || (active && button.dataset.action !== 'correct');
  }
}

async function submit(work) {
  if (state.busy) return;
  state.busy = true;
  buttons();
  status('');
  try { await work(); }
  catch (error) { status(error.message); }
  finally { state.busy = false; buttons(); }
}

function addArchive(data, append) {
  if (!append) byId('items').replaceChildren();
  for (const item of data.discussions) {
    const node = create('li');
    const title = item.prompt.length > 140 ? item.prompt.slice(0, 137) + '…' : item.prompt;
    const link = create('button', title, 'quiet');
    link.type = 'button';
    const date = new Date(item.updated);
    const time = create('time', new Intl.DateTimeFormat('it-IT', { dateStyle: 'medium', timeStyle: 'short' }).format(date));
    time.dateTime = date.toISOString();
    link.append(time);
    link.addEventListener('click', () => submit(() => open(item.id)));
    node.append(link);
    byId('items').append(node);
  }
  if (!append && !data.discussions.length) byId('items').append(create('li', 'Nessuna discussione salvata.'));
  state.next = data.next;
  show('more', Boolean(state.next));
}


function evidenceLines(evidence) {
  if (!evidence) return [];
  const lines=[];
  const a=evidence.arithmetic;
  if(a)lines.push(a.status==='verified_expression_only'?'Calcolo: '+a.expression+' = '+a.result:'Calcolo non verificato: '+a.reason);
  const s=evidence.statistics;
  if(s) {
    if(s.status==='verified_explicit_input_only'){
      const r=s.result;
      lines.push('Statistica — quantità: '+r.count+'; somma: '+r.sum+'; media: '+r.mean+'; mediana: '+r.median+'; minimo: '+r.min+'; massimo: '+r.max+'; intervallo: '+r.range+'; moda: '+(r.modes.join(', ')||'nessun valore ripetuto'));
    } else lines.push('Statistica non verificata: '+s.reason);
  }
  const l=evidence.logic;
  if(l) {
    if(l.status==='verified_explicit_input_only'){
      const r=l.result;
      const labels={entailed:'dimostrata',contradicted:'contraddetta',undetermined:'indeterminata',inconsistent:'premesse incoerenti'};
      lines.push('Logica — '+labels[r.verdict]+'; '+r.satisfying+'/'+r.valuations+' assegnazioni compatibili con le premesse; conclusione vera: '+r.trueCount+', falsa: '+r.falseCount);
      if(r.falseExample)lines.push('Controesempio: '+Object.entries(r.falseExample).map(([k,v])=>k+'='+ (v?'vero':'falso')).join(', '));
    }else lines.push('Logica non verificata: '+l.reason);
  }

  const source=evidence.source;
  if(source){
    if(source.status==='metadata_found'){
      lines.push('Fonte bibliografica — '+source.title+'; DOI: '+source.doi+'; '+(source.year||'anno non disponibile')+'; '+(source.journal||source.publisher||'pubblicazione non indicata'));
      if(source.authors?.length)lines.push('Autori: '+source.authors.join(', '));
      lines.push('Crossref: '+source.endpoint+' · consultato il '+source.observedAt+(source.cached?' (cache)':''));
      lines.push(source.limitation);
    }else if(source.status==='pending')lines.push('Consultazione Crossref in attesa.');
    else lines.push('Fonte DOI — '+source.reason+(source.doi?' ('+source.doi+')':''));
  }

  const biomedical=evidence.biomedical;
  if(biomedical){
    if(biomedical.status==='metadata_found'){
      lines.push('Europe PMC — '+biomedical.title+'; DOI: '+biomedical.doi+'; '+(biomedical.year||'anno non disponibile'));
      const flags={retracted_publication_listed:'Pubblicazione indicizzata come ritrattata',retraction_notice_listed:'Avviso di ritrattazione indicizzato',no_explicit_flag_in_returned_types:'Nessuna segnalazione esplicita nei tipi restituiti (non è una garanzia)'};
      lines.push(flags[biomedical.retractionSignal]||'Segnalazioni non determinate');
      lines.push('Europe PMC: '+biomedical.endpoint+' · consultato il '+biomedical.observedAt+(biomedical.cached?' (cache)':''));
      lines.push(biomedical.limitation);
    }else if(biomedical.status==='pending')lines.push('Consultazione Europe PMC in attesa.');
    else lines.push('Europe PMC — '+biomedical.reason);
  }
  const comparison=evidence.sourceComparison;
  if(comparison)lines.push('Confronto Crossref / Europe PMC: titolo '+(comparison.titleAgreement?'concordante':'differente')+'; anno '+(comparison.yearAgreement===null?'non confrontabile':comparison.yearAgreement?'concordante':'differente')+'. '+comparison.limitation);

  const pubmed=evidence.pubmed;
  if(pubmed){
    if(pubmed.status==='metadata_found'){
      lines.push('PubMed — '+pubmed.title+'; PMID: '+pubmed.pmid+'; '+(pubmed.year||'anno non disponibile')+(pubmed.doi?'; DOI: '+pubmed.doi:''));
      const flags={retracted_publication_listed:'Pubblicazione indicizzata come ritrattata',retraction_notice_listed:'Avviso di ritrattazione indicizzato',no_explicit_flag_in_returned_types:'Nessuna segnalazione esplicita nei tipi restituiti (non è una garanzia)'};
      lines.push(flags[pubmed.retractionSignal]||'Segnalazioni non determinate');
      lines.push('PubMed: '+pubmed.endpoint+' · consultato il '+pubmed.observedAt+(pubmed.cached?' (cache)':''));
      lines.push(pubmed.limitation);
    }else if(pubmed.status==='pending')lines.push('Consultazione PubMed in attesa.');
    else lines.push('PubMed — '+pubmed.reason);
  }
  const pubmedComparison=evidence.pubmedComparison;
  if(pubmedComparison)lines.push('Confronto Crossref / PubMed: titolo '+(pubmedComparison.titleAgreement?'concordante':'differente')+'; anno '+(pubmedComparison.yearAgreement===null?'non confrontabile':pubmedComparison.yearAgreement?'concordante':'differente')+'. '+pubmedComparison.limitation);
  if(lines.length)lines.push('Controlli limitati ai dati, formule o metadati espliciti, non certificazione della risposta AI.');
  return lines;
}

function render(value) {
  if (JSON.stringify(value) === JSON.stringify(state.discussion)) return;
  state.discussion = value;
  byId('question').textContent = value.prompt;
  const latest = value.rounds.at(-1);
  const responses = latest ? Object.keys(latest.replies).length : 0;
  const answered = latest ? Object.values(latest.replies).filter(reply => reply.text).length : 0;
  let phase = latest && states[latest.status];
  if (latest?.status === 'running' && responses === latest.models.length) {
    if (Object.values(latest.replies).some(reply => reply.recovering)) phase = 'Recupero delle risposte mancanti';
    else if (answered >= 2) phase = 'Preparazione della sintesi collettiva';
  }
  byId('progress').textContent = latest
    ? phase + ' · ' + answered + '/' + latest.models.length + ' risposte'
    : '';
  const progressBar = byId('progress-bar');
  progressBar.max = latest?.models.length || 1;
  progressBar.value = responses;
  progressBar.hidden = !activeRound();
  const expanded = new Map(Array.from(byId('rounds').querySelectorAll('details'), node => [node.dataset.key, node.open]));
  const sections = value.rounds.slice().reverse().map(round => {
    const panel = create('article', null, 'round');
    const heading = create('div', null, 'round-head');
    heading.append(create('h3', stages[round.action]));
    if (round !== latest) heading.append(create('p', states[round.status], 'muted'));
    panel.append(heading);
    if (round.note) panel.append(create('p', round.note, 'round-note'));
    const evidence = evidenceLines(round.evidence);
    if(evidence.length){
      const panelEvidence=create('section',null,'panel');
      panelEvidence.append(create('h3','Controlli indipendenti'),...evidence.map(line=>create('p',line,'answer')));
      panel.append(panelEvidence);
    }
    if (round.summary) {
      const summary = create('section', null, 'synthesis');
      summary.append(create('h3', 'Sintesi collettiva'), create('p', round.summary, 'answer'));
      panel.append(summary);
    }
    if (round.error) panel.append(create('p', round.error, 'failure'));
    for (const model of round.models) {
      const reply = round.replies[model];
      const details = create('details', null, 'model-response');
      details.dataset.key = round.id + '/' + model;
      details.open = expanded.get(details.dataset.key) ?? false;
      const waiting = ['queued', 'running'].includes(round.status) ? 'In attesa' : 'Senza risposta';
      const name = (modelNames.get(model) || model) + (reply?.backup ? ' · Riserva' : '') +
        (reply?.recovered ? ' · Recuperato' : '');
      const answer = create('p', reply?.text || reply?.error || waiting, reply?.error ? 'answer failure' : 'answer');
      if (reply?.provider) answer.prepend(create('span', 'Fornitore: '+reply.provider+(reply.routeFallback?' · riserva automatica':''), 'model-note'));
      if (reply?.reportedModel) answer.prepend(create('span', 'Modello dichiarato: ' + reply.reportedModel, 'model-note'));
      if (reply?.retryAt) answer.append(create('span', retryLabel(reply.retryAt), 'model-note'));
      const result = reply?.recovering && round.status === 'running'
        ? 'Nuovo tentativo'
        : reply?.text ? 'Risposta' : reply?.error ? 'Errore' : waiting;
      details.append(create('summary', name + ' · ' + result + (reply?.provider ? ' · Fornitore: '+reply.provider+(reply.routeFallback?' · riserva automatica':'') : '')), answer);
      panel.append(details);
    }
    return panel;
  });
  byId('rounds').replaceChildren(...sections);
  buttons();
}

async function poll(id) {
  clearTimeout(state.timer);
  try {
    const value = await api('discussions/' + id);
    if (state.target !== id) return;
    render(value);
    try { localStorage.setItem(lastKey, value.id); }
    catch { /* Il Council resta accessibile dallo storico. */ }
    byId('resume').disabled = !lastDiscussion();
    if (activeRound()) state.timer = setTimeout(() => poll(id), 1800);
  } catch (error) {
    if (state.target !== id) return;
    status(error.message);
    if (activeRound()) state.timer = setTimeout(() => poll(id), 4500);
  }
}

async function open(id) {
  view('discussion');
  state.target = id;
  state.discussion = null;
  byId('question').textContent = 'Caricamento…';
  byId('progress').textContent = '';
  show('progress-bar', false);
  byId('rounds').replaceChildren();
  byId('note').value = '';
  await poll(id);
  if (state.discussion) {
    window.scrollTo(0, 0);
    byId('question').focus({ preventScroll: true });
  }
}

function markdown() {
  const d = state.discussion;
  return ['# Universal AI Council', d.prompt, ...d.rounds.flatMap(round => [
    '## ' + stages[round.action] + ' · ' + states[round.status],
    round.note ? 'Intervento: ' + round.note : '',
    ...evidenceLines(round.evidence).map(line=>'Verifica: '+line),
    round.summary ? '### Sintesi collettiva\n\n' + round.summary : '',
    round.error || '',
    ...round.models.map(model => '### ' + model + '\n\n' + (round.replies[model]?.text || round.replies[model]?.error || 'Senza risposta')),
  ])].filter(Boolean).join('\n\n');
}

function download() {
  if (!state.discussion) return;
  const blob = new Blob([markdown()], { type: 'text/markdown;charset=utf-8' });
  const href = URL.createObjectURL(blob);
  const a = create('a');
  a.href = href;
  a.download = 'council-' + state.discussion.id.slice(0, 8) + '.md';
  a.click();
  setTimeout(() => URL.revokeObjectURL(href), 1000);
}

async function unlock() {
  show('login', false);
  show('workspace', true);
  show('account-menu', true);
  view('start');
  show('install', !matchMedia('(display-mode: standalone)').matches);
  byId('resume').disabled = !lastDiscussion();
  await loadModels();
}

function lastDiscussion() {
  try {
    const id = localStorage.getItem(lastKey);
    return /^[0-9a-f-]{36}$/i.test(id || '') ? id : null;
  } catch { return null; }
}

window.addEventListener('beforeinstallprompt', event => {
  event.preventDefault();
  installPrompt = event;
});
window.addEventListener('appinstalled', () => {
  show('install', false);
  show('install-help', false);
});

byId('install').addEventListener('click', async () => {
  byId('account-menu').open = false;
  if (!installPrompt) {
    show('install-help', byId('install-help').hidden);
    return;
  }
  const prompt = installPrompt;
  installPrompt = null;
  try { await prompt.prompt(); }
  catch { show('install-help', true); }
});
byId('resume').addEventListener('click', () => {
  const id = lastDiscussion();
  if (id) submit(() => open(id));
});

byId('login').addEventListener('submit', event => {
  event.preventDefault();
  submit(async () => {
    const input = byId('key');
    try { await api('login', { key: input.value, remember: byId('remember').checked }); }
    finally { input.value = ''; }
    await unlock();
  });
});
byId('logout').addEventListener('click', () => submit(async () => { await api('logout', {}); lock(); }));
byId('new').addEventListener('click', () => submit(async () => {
  view('start');
  await loadModels();
}));
byId('history').addEventListener('click', () => submit(async () => { view('archive'); addArchive(await api('discussions'), false); }));
byId('more').addEventListener('click', () => submit(async () => addArchive(await api('discussions?before=' + encodeURIComponent(state.next)), true)));
byId('start').addEventListener('submit', event => {
  event.preventDefault();
  submit(async () => {
    const result = await api('discussions', { prompt: byId('prompt').value, models: selected() });
    byId('prompt').value = '';
    await open(result.id);
  });
});
function selectModels(ids) {
  for (const input of byId('models').querySelectorAll('input')) {
    input.checked = !input.disabled && (!ids || ids.includes(input.value));
  }
  status('');
  buttons();
}

byId('select-all').addEventListener('click', () => selectModels());
byId('select-defaults').addEventListener('click', () => selectModels(recommended));
byId('models').addEventListener('change', () => { status(''); buttons(); });
byId('reload').addEventListener('click', () => submit(loadModels));
function runAction(action) {
  if (!action || !state.discussion) return;
  submit(async () => {
    const result = await api('discussions/' + state.discussion.id + '/action', { action, note: byId('note').value });
    await open(result.id);
  });
}

byId('continue').addEventListener('click', () => runAction('continue'));
byId('stop').addEventListener('click', () => runAction('stop'));
byId('actions').addEventListener('click', event => runAction(event.target.dataset.action));
document.addEventListener('click', event => {
  for (const id of ['account-menu', 'action-menu']) {
    const menu = byId(id);
    if (menu.open && !menu.contains(event.target)) menu.open = false;
  }
});
byId('export').addEventListener('click', download);
byId('share').addEventListener('click', () => {
  if (!state.discussion) return;
  submit(async () => {
    if (navigator.share) {
      try { await navigator.share({ title: 'Universal AI Council', text: markdown() }); }
      catch (error) { if (error.name !== 'AbortError') download(); }
    } else if (navigator.clipboard) {
      try { await navigator.clipboard.writeText(markdown()); status('Risultato copiato.'); }
      catch { download(); }
    } else download();
  });
});
document.addEventListener('visibilitychange', () => {
  if (!document.hidden && state.target) poll(state.target);
});
if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js').catch(() => {});

submit(async () => {
  const result = await api('status');
  byId('enter').disabled = !result.configured;
  if (result.signedIn) await unlock();
  else {
    lock();
    if (!result.configured) status('Accesso da configurare con COUNCIL_KEY nel Worker Cloudflare.');
  }
});
