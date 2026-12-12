// Recover a tab that retained the old HTML after a deployment.
if(!document.getElementById('home-orbit')||!document.getElementById('theme-toggle')||!document.getElementById('rail-models')||!document.getElementById('access-mode')||!document.getElementById('availability-note')){
 const url=new URL(location.href);
 if(url.pathname!=='/aurora'){
   location.replace('/aurora?fresh='+Date.now());
   throw new Error('Aggiornamento della pagina precedente.');
 }
 const target=document.getElementById('status');
 if(target){const link=document.createElement('a');link.href='/?fresh='+Date.now();link.textContent='Ricarica il Council';target.replaceChildren('Pagina non aggiornata. ',link);}
 throw new Error('HTML non compatibile.');
}
const byId = id => document.getElementById(id);
const show = (id, value) => { byId(id).hidden = !value; };
const status = message => { byId('status').textContent = message || ''; };
const stages = { start: 'Risposte indipendenti', continue: 'Confronto', deep: 'Approfondimento', correct: 'Correzione', repeat: 'Ripetizione' };
const states = { queued: 'In coda', running: 'In corso', complete: 'Completato', stopped: 'Interrotto', failed: 'Da riprendere' };
const lastKey = 'council-last-discussion';
let installPrompt;
let recommended = [];
let selectMode='all';
let wantedModels=new Set();
const modelNames = new Map();
const accessLabels={anonymous:'Senza API personali',api_key:'API gratuite autorizzate',all:'Universale'};
let catalogModels=[];
let orbitSignature='';
let liveSignature='';
let displayTheme='light';
const retryFormat = new Intl.DateTimeFormat('it-IT', { dateStyle: 'short', timeStyle: 'short' });
const retryLabel = timestamp => 'Riprova dopo il ' + retryFormat.format(timestamp);
const state = { discussion: null, target: null, next: null, timer: null, busy: false, modelsLoaded: false, settings: null };

function create(tag, label, style) {
  const element = document.createElement(tag);
  if (label) element.textContent = label;
  if (style) element.className = style;
  return element;
}


const families=[
 ['nemotron','N','emerald'],['deepseek','D','blue'],['gpt-oss','G','violet'],['qwen','Q','purple'],['gemma','G','cyan'],['flint','F','orange'],['muse','M','rose'],['reflection','R','blue'],['laguna','L','cyan'],['apertus','A','emerald'],['olala','O','orange'],['glm','Z','blue']
];
function identity(id){return families.find(f=>id.includes(f[0]))||['','AI','violet'];}
function modelLabel(id){return (modelNames.get(id)||id).split(' · ')[0];}
function emblem(id){
 const [family,letter,tone]=identity(id), el=create('span',null,'agent-emblem tone-'+tone);
 const ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg');
 svg.setAttribute('viewBox','0 0 32 32');svg.setAttribute('aria-hidden','true');
 const marks={
 nemotron:'M6 22Q9 5 26 6Q23 24 6 22M7 25Q17 14 24 9M12 19L13 12M18 14L21 17',
 deepseek:'M6 17Q5 7 15 7Q25 7 26 17Q23 25 14 25Q6 24 8 17Q10 10 18 12Q24 16 18 20Q13 23 11 17',
 'gpt-oss':'M16 4L26 10L26 22L16 28L6 22L6 10ZM16 4V16L26 22M6 10L16 16L26 10M16 16V28',
 qwen:'M16 3L21 11L29 16L21 21L16 29L11 21L3 16L11 11ZM16 3V16L29 16M3 16H16V29',
 gemma:'M16 4L22 8V15L16 19L10 15V8ZM9 16L15 20V27L9 30L3 26V20ZM23 16L29 20V26L23 30L17 27V20Z',
 flint:'M18 3Q27 11 23 19Q20 28 11 27Q4 24 7 17Q9 13 13 10Q11 19 16 19Q23 16 18 3',
 muse:'M16 27Q2 21 5 11Q12 11 16 23Q12 9 16 3Q20 9 16 23Q21 11 27 11Q30 21 16 27Z',
 reflection:'M5 22L24 7L28 21L5 22ZM11 23L12 6L23 21',
 laguna:'M4 13Q10 6 16 13T28 13M4 21Q10 14 16 21T28 21',
 apertus:'M5 26L16 5L27 26M10 19H22M16 5V13',
 olala:'M16 4C24 4 28 10 28 16S24 28 16 28S4 22 4 16S8 4 16 4ZM10 15L14 19L22 11',
 glm:'M16 3L20 12L29 16L20 20L16 29L12 20L3 16L12 12Z'
 };
 if(marks[family]){
 const p=document.createElementNS(ns,'path');p.setAttribute('d',marks[family]);p.setAttribute('stroke','currentColor');p.setAttribute('stroke-width','2.1');p.setAttribute('stroke-linecap','round');p.setAttribute('stroke-linejoin','round');p.setAttribute('fill','none');svg.append(p);el.append(svg);
 }else el.textContent=letter;
 el.setAttribute('aria-hidden','true');return el;
}
function orbitCore(){
 const shell=create('div',null,'orbit-core');shell.setAttribute('aria-hidden','true');
 shell.append(create('div',null,'orbit-halo'),create('div',null,'orbit-ring ring-a'),create('div',null,'orbit-ring ring-b'),create('div','∞','orbit-sphere'));
 return shell;
}
function stageOf(round,id){
 if(!round)return 'selected';
 const r=round.replies?.[id];
 if(r?.running&&['queued','running'].includes(round.status))return 'running';
 if(r?.text)return 'done';
 if(r?.error)return 'error';
 return ['queued','running'].includes(round.status)?'queued':'stopped';
}
const agentStatus={selected:'Selezionata',running:'Elaborazione…',done:'Risposta ricevuta',error:'Non riuscita',queued:'In coda',stopped:'Non completata'};
function renderOrbit(target,ids,round=null){
 const active=Boolean(round&&['queued','running'].includes(round.status));
 const key=JSON.stringify([ids,round?.status,ids.map(id=>[stageOf(round,id),round?.replies?.[id]?.elapsedMs])]);
 if(target==='home-orbit'&&key===orbitSignature)return;
 if(target==='live-orbit'&&key===liveSignature)return;
 if(target==='home-orbit')orbitSignature=key;else liveSignature=key;
 const container=byId(target);container.classList.toggle('is-working',active);
 const map=create('div',null,'orbit-map');
 const links=document.createElementNS('http://www.w3.org/2000/svg','svg');
 links.setAttribute('viewBox','0 0 600 320');links.setAttribute('preserveAspectRatio','none');links.setAttribute('aria-hidden','true');links.setAttribute('class','orbit-links');
 const positions=[[300,22],[105,83],[495,83],[105,180],[495,180],[300,276]];
 for(let i=0;i<Math.min(ids.length,6);i++){
  const [x,y]=positions[i];const line=document.createElementNS(links.namespaceURI,'path');
  line.setAttribute('d','M300 155 Q '+((300+x)/2)+' '+(y+12)+' '+x+' '+y);
  line.setAttribute('class','link-'+stageOf(round,ids[i]));links.append(line);
 }
 map.append(links,orbitCore());
 for(const [i,id] of ids.slice(0,6).entries()){
  const phase=stageOf(round,id), tile=create('div',null,'orbit-agent agent-slot-'+i+' agent-'+phase);
  const info=create('div',null,'agent-info');
  info.append(create('strong',modelLabel(id)),create('small',agentStatus[phase]));
  tile.append(emblem(id),info,create('span',null,'agent-light'));map.append(tile);
 }
 const done=round?ids.filter(id=>stageOf(round,id)==='done').length:0;
 const running=round?ids.filter(id=>stageOf(round,id)==='running').length:0;
 const queued=round?ids.filter(id=>stageOf(round,id)==='queued').length:0;
 const failed=round?ids.filter(id=>stageOf(round,id)==='error').length:0;
 const footer=create('div',null,'orbit-caption');
 const title=active?(running?'Analisi simultanea in corso…':queued?'Preparazione degli agenti…':round.status==='running'?'Il Consiglio sta elaborando…':'In coda…'):round?(round.summary?'Sintesi del Consiglio pronta':'Turno concluso'):'Il tuo Consiglio AI';
 footer.append(create('strong',title),create('p',round?done+' risposte ricevute · '+running+' in elaborazione · '+queued+' in coda'+(failed?' · '+failed+' non riuscite':''):ids.length+' modelli selezionati'));
 const extra=create('div',null,'orbit-extra');
 for(const id of ids.slice(6)){
  const chip=create('span',null,'extra-agent agent-'+stageOf(round,id));
  chip.append(emblem(id),create('span',modelLabel(id)),create('span',null,'agent-light'));extra.append(chip);
 }
 container.replaceChildren(map,footer,extra);
}
function refreshHome(){
 const ids=selected();
 renderOrbit('home-orbit',ids);
 const rail=byId('rail-models');rail.replaceChildren(...ids.map(id=>{
  const item=create('div',null,'rail-agent');item.append(emblem(id),create('span',modelLabel(id)),create('span','✓','rail-check'));return item;
 }));
 if(!ids.length)rail.append(create('p','Seleziona i modelli','muted'));
 const q=state.settings;if(q){byId('rail-quota').textContent=q.used+' / '+q.limit;byId('rail-progress').max=q.limit;byId('rail-progress').value=q.used;}
}
function applyTheme(theme){
 displayTheme=theme;document.documentElement.dataset.theme=theme;
 byId('theme-toggle').textContent=theme==='dark'?'☀':'☾';
 try{localStorage.setItem('council-theme',theme);}catch{}
}
try{displayTheme=localStorage.getItem('council-theme')==='dark'?'dark':'light';}catch{}
applyTheme(displayTheme);
byId('theme-toggle').addEventListener('click',()=>applyTheme(displayTheme==='dark'?'light':'dark'));
byId('rail-manage').addEventListener('click',()=>submit(async()=>{view('start');await loadModels();byId('model-settings').open=true;byId('model-settings').scrollIntoView({block:'start'});}));

async function api(path, body) {
  const url = '/api/' + path;
  const controller=new AbortController();
  const timer=setTimeout(()=>controller.abort(),body===undefined?15000:25000);
  let response,result;
  try{response = await fetch(url, body === undefined ? { cache: 'no-store',signal:controller.signal } : {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),signal:controller.signal,
  });
  result = await response.json();
  }catch(e){if(controller.signal.aborted)throw new Error('Connessione troppo lenta. Riprova.');throw new Error('Connessione al Council non riuscita. Riprova.');}finally{clearTimeout(timer);}
  if (!response.ok) {
    if (response.status === 401 && path !== 'login') lock();
    throw new Error(result.error || 'Errore del servizio.');
  }
  return result;
}

function view(page) {
  const panels = { control: ['control-center', 'models-tab'], start: ['start-screen', 'new'], archive: ['archive', 'history'], discussion: ['discussion', 'resume'] };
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
  selectMode='all';wantedModels.clear();
  byId('items').replaceChildren();
  controlData=null;
  for(const id of ['control-models','control-events','control-quotas'])byId(id).replaceChildren();
  byId('rounds').replaceChildren();
  byId('question').textContent = '';
  byId('prompt').value = byId('note').value = '';
  byId('access-mode').value='anonymous';byId('model-search').value='';byId('models').replaceChildren();state.modelsLoaded=false;selectMode='all';wantedModels=new Set();catalogModels=[];
}

async function updateSettings() {
  state.settings = await api('settings');
  byId('quota').textContent = state.settings.used + ' / ' + state.settings.limit + ' richieste Council oggi · Reset 00:00 UTC.';
  buttons();
}

async function loadModels() {
  byId('reload').disabled = true;
  try {
    await updateSettings();
    const previous = new Set(wantedModels);
    const mode=byId('access-mode').value;
    const { models } = await api('models?access='+encodeURIComponent(mode));
    catalogModels=models;
    models.sort((a,b)=>(a.priority??999)-(b.priority??999));
    const ready = models.filter(model => !model.retryAt && model.selectable!==false);
    const available = new Set(ready.map(model => model.id));
    const preferred = ready.filter(model => !model.experimental);
    recommended = (preferred.length>=2?preferred:ready).slice(0,3).map(model=>model.id);
    for (const { id, name } of models) modelNames.set(id, name);
    const kept = [...previous].filter(id => available.has(id));
    const selectedIds = new Set(selectMode==='all'?ready.map(m=>m.id):selectMode==='top'?ready.slice(0,5).map(m=>m.id):selectMode==='recommended'?recommended:selectMode==='verified'?ready.filter(m=>m.greetingTests?.length).map(m=>m.id):kept);
    const choices = models.map(({ id, name, retryAt, providers, priority, selectable, reason, accessMode, greetingTests }) => {
      const row = create('label');
      const check = document.createElement('input');
      check.type = 'checkbox';
      check.value = id;
      check.disabled = Boolean(retryAt)||selectable===false;
      check.checked = !check.disabled && selectedIds.has(id);
      const label = create('span', (priority?'#'+priority+' · ':'')+name);
      label.append(create('small',accessMode==='both'&&mode==='all'?(providers?.length===1?'Entrambe le modalità · rotta '+providers[0]:'Anonimo + riserva API gratuita'):accessLabels[mode==='all'?accessMode:mode]||'Accesso gratuito','model-note'));
      if(greetingTests?.length)label.append(create('small','✓ Test saluto · '+greetingTests.map(t=>new Intl.DateTimeFormat('it-IT',{day:'2-digit',month:'2-digit',timeZone:'Europe/Rome'}).format(new Date(t.at))+' '+t.provider+' '+(t.latencyMs/1000).toFixed(2).replace('.',',')+' s').join(' / ')+' · esito storico','model-note'));
      if(selectable===false&&!retryAt)label.append(create('small',reason,'model-note'));
      if (retryAt) label.append(create('small', retryLabel(retryAt), 'model-note'));
      if (providers?.length>1) label.append(create('small', 'Fornitori: '+providers.join(' → '), 'model-note'));
      if (models.find(model => model.id === id)?.experimental) label.append(create('small', 'Solo prove non riservate · servizio esterno', 'model-note'));
      row.append(emblem(id),label,check);
      return row;
    });
    byId('models').replaceChildren(...choices);
    byId('access-note').textContent=mode==='anonymous'?'Nessuna chiave personale usata, nemmeno per riserve e sintesi.':mode==='api_key'?'Solo rotte gratuite con credenziali autorizzate. Nessun fallback anonimo.':'Entrambi i tipi di accesso; le riserve gratuite sono consentite.';
    filterModels();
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

function filterModels(){
  const query=byId('model-search').value.trim().toLocaleLowerCase('it');
  for(const row of byId('models').querySelectorAll('label'))row.hidden=!row.textContent.toLocaleLowerCase('it').includes(query);
}
function selected() {
  return Array.from(byId('models').querySelectorAll('input:checked'), value => value.value);
}

function activeRound() {
  return ['queued', 'running'].includes(state.discussion?.rounds.at(-1)?.status);
}

function buttons() {
  refreshHome();
  const count = selected().length;
  const available=byId('models').querySelectorAll('input:not(:disabled)').length;
  const total=catalogModels.length;
  const blocked=Math.max(0,total-available);
  byId('model-count').textContent = total
    ? count+' selezionati · '+available+'/'+total+' disponibili · Modifica'
    : state.busy && !state.modelsLoaded ? 'Caricamento dei modelli gratuiti…' : 'Modelli gratuiti · Apri';
  byId('availability-note').hidden=!total||!blocked;
  if(total&&blocked){
    const paused=catalogModels.filter(m=>m.retryAt&&m.selectable===false);
    byId('availability-detail').textContent=blocked+' modelli non selezionabili in questa modalità.'+(paused.length?' '+paused.length+' in pausa per i limiti dei fornitori.':'')+' Apri Modifica per i dettagli e gli orari.';
    byId('availability-universal').hidden=byId('access-mode').value==='all';
  }
  const remaining = state.settings ? Math.max(0, state.settings.limit - state.settings.used) : 0;
  byId('start-button').disabled = state.busy || count < 2 || remaining < 3;
  byId('access-mode').disabled=state.busy;
  byId('select-all').disabled = byId('select-verified').disabled = byId('select-defaults').disabled = byId('select-top').disabled = byId('select-none').disabled = state.busy || !state.modelsLoaded;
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
  byId('discussion-access').textContent=latest?'Modalità: '+(accessLabels[latest.accessMode]||'Universale')+' · invariata nei turni successivi':'';
  const responses = latest ? latest.models.filter(id=>{const r=latest.replies[id];return r&&!r.running&&(r.text||r.error);}).length : 0;
  const answered = latest ? latest.models.filter(id=>latest.replies[id]?.text).length : 0;
  if(latest)renderOrbit('live-orbit',[...new Set([...latest.models,...Object.keys(latest.replies)])],latest);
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
  progressBar.value = answered;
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
    for (const model of [...new Set([...round.models,...Object.keys(round.replies)])]) {
      const reply = round.replies[model];
      const details = create('details', null, 'model-response');
      details.dataset.key = round.id + '/' + model;
      details.open = expanded.get(details.dataset.key) ?? false;
      const waiting = ['queued', 'running'].includes(round.status) ? (reply?.running?'Elaborazione…':'In coda') : 'Senza risposta';
      const name = (modelNames.get(model) || model) + (reply?.backup ? ' · Riserva' : '') +
        (reply?.recovered ? ' · Recuperato' : '');
      const answer = create('p', reply?.text || reply?.error || waiting, reply?.error ? 'answer failure' : 'answer');
      if (reply?.provider) answer.append(create('span', 'Fornitore: '+reply.provider+(reply.routeFallback?' · riserva automatica':''), 'model-note response-meta'));
      if (reply?.reportedModel) answer.append(create('span', 'Modello dichiarato: ' + reply.reportedModel, 'model-note response-meta'));
      if (reply?.retryAt) answer.append(create('span', retryLabel(reply.retryAt), 'model-note'));
      const result = reply?.recovering && round.status === 'running'
        ? 'Nuovo tentativo'
        : reply?.text ? 'Risposta' : reply?.error ? 'Errore' : waiting;
      const head=create('summary',null,'response-heading');head.append(emblem(model));const labels=create('span',null,'response-labels');labels.append(create('strong',name),create('small',result+(reply?.routeFallback?' · Recuperata':'')+(Number.isFinite(reply?.elapsedMs)?' · '+(reply.elapsedMs/1000).toFixed(1)+' s':'')));head.append(labels,create('span',null,'agent-light'));details.classList.add('agent-'+stageOf(round,model));details.append(head,answer);
      panel.append(details);
    }
    const synthesis=panel.querySelector('.synthesis');if(synthesis)panel.append(synthesis);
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
    const wasActive=activeRound();
    render(value);
    if(wasActive&&!activeRound())updateSettings().catch(()=>{});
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
    ...[...new Set([...round.models,...Object.keys(round.replies)])].map(model => '### ' + model + '\n\n' + (round.replies[model]?.text || round.replies[model]?.error || 'Senza risposta')),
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

let controlData=null;
const controlTime=t=>t?retryFormat.format(t):'Non registrato';
async function loadControl(live=false){
  controlData=await api('control-center'+(live?'?live=1':''));
  renderControl();
}
function renderControl(){
  if(!controlData)return;
  const {models,quotas,events,scope,remoteOpenRouter}=controlData;
  const quota=byId('control-quotas');
  quota.replaceChildren(create('h3','Quote condivise'));
  for(const [name,q] of Object.entries(quotas)){
    if(name==='Workers AI'&&!models.some(m=>m.active&&m.providers.includes(name)))continue;
    const label=name==='global'?'Council totale':name;
    const line=create('p',label+': '+q.used+'/'+q.limit+' chiamate interne · '+Math.max(0,q.limit-q.used)+' rimaste');
    const bar=create('progress');bar.max=q.limit;bar.value=q.used;bar.setAttribute('aria-label',label);
    quota.append(line,bar);
  }
  quota.append(create('p','OVHcloud, AI Horde e Kilo: quote esterne variabili o sconosciute. Non sono limiti separati per modello. Reset quote interne: 00:00 UTC. Una domanda collettiva usa più chiamate.','muted'));
  quota.append(create('p',remoteOpenRouter?.remaining!=null?'OpenRouter, quota esterna rilevata: '+remoteOpenRouter.remaining+' richieste rimaste · '+controlTime(remoteOpenRouter.checkedAt):'Quota esterna OpenRouter: non verificata in questa sessione.','muted'));
  const search=byId('control-search').value.toLowerCase().trim(), filter=byId('control-filter').value,sort=byId('control-sort').value;
  const reliability=m=>m.successes+m.failures?m.successes/(m.successes+m.failures):-1;
  const rows=models.filter(m=>(m.name+' '+m.providers.join(' ')).toLowerCase().includes(search)&&(filter==='all'||filter==='ready'&&m.selectable||filter==='worked'&&m.everWorked||filter==='blocked'&&!m.selectable));
  if(sort==='reliability')rows.sort((a,b)=>reliability(b)-reliability(a)||b.successes-a.successes||a.priority-b.priority);
  if(sort==='recent')rows.sort((a,b)=>(b.lastSuccess||0)-(a.lastSuccess||0)||a.priority-b.priority);
  byId('control-count').textContent=rows.length+' visibili · '+models.filter(m=>m.selectable).length+' selezionabili · '+models.filter(m=>m.everWorked).length+' con successo osservato';
  byId('control-models').replaceChildren(...rows.map(m=>{
    const card=create('article',null,'panel control-card');
    const title=create('h3',(m.priority<19?'#'+m.priority+' · ':'Non classificato · ')+m.name);
    const availability=create('p',(m.selectable?'● Selezionabile · ':'● Non selezionabile · ')+m.reason,m.selectable?'control-ok':'failure');
    card.append(title,availability,create('p','Fornitori: '+m.providers.join(' → '),'muted'),
      create('p',m.everWorked?'✓ Almeno un successo documentato':'Nessun successo documentato','muted'),
      create('p',m.successes+' successi / '+m.failures+' errori / '+(m.blocked??0)+' bloccate prima dell’invio · '+(reliability(m)<0?'Affidabilità non misurata':Math.round(reliability(m)*100)+'% esiti positivi'),'muted'),
      create('p','Ultimo successo: '+controlTime(m.lastSuccess)+' · Ultimo errore: '+controlTime(m.lastError),'muted'));
    for(const provider of m.providers){const q=quotas[provider];card.append(create('p',provider+': '+(q?Math.max(0,q.limit-q.used)+' chiamate locali residue (condivise)':'limite esterno non noto'),'muted'));}
    if(m.retryAt)card.append(create('p',retryLabel(m.retryAt),'failure'));
    if(m.verifiedRun){const a=create('a','Evidenza del test gratuito');a.href='https://github.com/GGIANLUCAA/Tra-le-pagine-/actions/runs/'+m.verifiedRun;a.target='_blank';a.rel='noopener noreferrer';card.append(a);}
    if(m.benchmark)card.append(create('p','Benchmark storico: '+m.benchmark.correct+'/'+m.benchmark.total+' · '+m.benchmark.format,'muted'));
    return card;
  }));
  const ef=byId('control-events-filter').value;
  const ev=events.filter(e=>ef==='all'||e.outcome===ef);
  byId('control-events').replaceChildren(...(ev.length?ev.map(e=>{
    const card=create('article',null,'panel control-card');
    card.append(create('h3',(e.outcome==='ok'?'✓ ':e.outcome==='error'?'! ':e.outcome==='blocked'?'⏸ ':'– ')+e.category),
      create('p',(models.find(m=>m.id===e.model)?.name||e.model)+' · '+e.provider),
      create('p',controlTime(e.ts)+' · '+e.latency+' ms'+(e.retry_at?' · '+retryLabel(e.retry_at):''),'muted'));
    return card;
  }):[create('p','Nessun evento corrispondente registrato.','muted')]));
  byId('control-scope').textContent=scope+' Le priorità sono stime editoriali, non una graduatoria scientifica. Non vengono salvati prompt, risposte o segreti nei log.';
}
byId('control-tab').addEventListener('click',()=>submit(async()=>{view('control');await loadControl();window.scrollTo(0,0);}));
byId('models-tab').addEventListener('click',()=>submit(async()=>{view('start');await loadModels();byId('model-settings').open=true;byId('model-settings').scrollIntoView({block:'start',behavior:'smooth'});}));
for(const [id,max] of [['control-top',5],['control-all',Infinity]])byId(id).addEventListener('click',()=>submit(async()=>{view('start');await loadModels();selectModels(Array.from(byId('models').querySelectorAll('input:not(:disabled)')).slice(0,max).map(x=>x.value),max===Infinity?'all':'top');byId('model-settings').open=true;window.scrollTo(0,0);}));
byId('control-refresh').addEventListener('click',()=>submit(()=>loadControl(true)));
for(const id of ['control-search','control-filter','control-sort','control-events-filter'])byId(id).addEventListener(id==='control-search'?'input':'change',renderControl);
byId('control-export').addEventListener('click',()=>{
  if(!controlData)return;
  const url=URL.createObjectURL(new Blob([JSON.stringify(controlData,null,2)],{type:'application/json'}));
  const a=create('a');a.href=url;a.download='council-diagnostics-'+new Date().toISOString().slice(0,10)+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
});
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
    const result = await api('discussions', { prompt: byId('prompt').value, models: selected(),accessMode:byId('access-mode').value });
    byId('prompt').value = '';
    await open(result.id);
  });
});
function selectModels(ids, mode=ids?'manual':'all') {
  selectMode=mode;wantedModels=new Set(ids||[]);
  for (const input of byId('models').querySelectorAll('input')) {
    input.checked = !input.disabled && (!ids || ids.includes(input.value));
  }
  status('');
  buttons();
}

byId('select-all').addEventListener('click', () => selectModels());
byId('select-verified').addEventListener('click',()=>selectModels(catalogModels.filter(m=>m.greetingTests?.length&&!m.retryAt&&m.selectable!==false).map(m=>m.id),'verified'));
byId('select-none').addEventListener('click',()=>selectModels([]));
byId('select-top').addEventListener('click',()=>selectModels(Array.from(byId('models').querySelectorAll('input:not(:disabled)')).slice(0,5).map(x=>x.value),'top'));
byId('select-defaults').addEventListener('click', () => selectModels(recommended,'recommended'));
byId('models').addEventListener('change', () => { selectMode='manual';wantedModels=new Set(selected());status(''); buttons(); });
byId('reload').addEventListener('click', () => submit(loadModels));
byId('access-mode').addEventListener('change',()=>submit(async()=>{selectMode='all';wantedModels=new Set();byId('models').replaceChildren();state.modelsLoaded=false;await loadModels();}));
byId('model-search').addEventListener('input',filterModels);
byId('availability-universal').addEventListener('click',()=>submit(async()=>{byId('access-mode').value='all';selectMode='all';wantedModels=new Set();byId('models').replaceChildren();state.modelsLoaded=false;await loadModels();byId('model-settings').open=true;}));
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

async function startCouncil(){
  try{
    const result=await api('status');
    byId('enter').disabled=!result.configured;
    if(result.signedIn)await unlock();
    else{lock();if(!result.configured)status('Accesso non configurato.');}
    document.documentElement.dataset.boot='ready';
  }catch(error){
    document.documentElement.dataset.boot='failed';
    status(error.message);
    const retry=create('button','Riprova','quiet startup-retry');retry.type='button';
    retry.addEventListener('click',()=>{document.documentElement.dataset.boot='loading';status('Connessione al Council…');submit(startCouncil);});
    byId('status').append(retry);
  }
}
submit(startCouncil);
