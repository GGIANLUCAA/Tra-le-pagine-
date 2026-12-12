/* ArtVision production surface: real local jobs, no provider keys or publishing. */
'use strict';
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
const state={page:'home',data:null,selected:'monet',project:null,job:null,uploads:[],playing:false,playTime:0,playStarted:0,activeShot:-1,requestId:null,polling:false};
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const icon=name=>`<svg aria-hidden="true"><use href="#i-${name}"/></svg>`;
const time=s=>`${Math.floor(s/60)}:${String(Math.floor(s%60)).padStart(2,'0')}`;
const labels={queued:'In coda',dispatching:'Invio a GitHub',dispatch_unknown:'Conferma da verificare',running:'In montaggio',cancelling:'Annullamento',completed:'Pronto',failed:'Da riprendere',interrupted:'Interrotto',cancelled:'Annullato'};
const terminal=s=>['completed','failed','interrupted','cancelled'].includes(s);
let toastTimer,lastPoll=0;
function toast(message){$('#toast').textContent=message;$('#toast').hidden=false;clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('#toast').hidden=true,6500)}
function showLogin(){state.playing=false;$('#login').hidden=false;$('#shell').inert=true}
async function api(path,options={}){
  const response=await fetch(path,{credentials:'same-origin',cache:'no-store',...options});
  let data;try{data=await response.json()}catch{throw Error('Risposta dello studio non disponibile. Riprova fra poco.')}
  if(response.status===401){showLogin();throw Error('Accedi allo studio per continuare')}
  if(!response.ok){let message=data.error||'Operazione non riuscita';if(/TITLE_|ARTIST_|Caption/.test(message))message='Il titolo è troppo lungo per la zona sicura. Scegli poche parole leggibili.';throw Error(message)}
  return data;
}
const post=(path,body)=>api(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
function go(page){
  if(!['home','create','jobs','library','projects'].includes(page))page='home';
  state.page=page;state.playing=false;
  $$('.view').forEach(el=>el.classList.toggle('active',el.id==='view-'+page));
  $$('[data-page]').forEach(el=>el.classList.toggle('active',el.classList.contains('nav')||el.closest('.mobile-nav')?el.dataset.page===page:false));
  $('#crumb').textContent={home:'Panoramica',create:'Nuovo film',jobs:'Produzioni',library:'Videoteca',projects:'I miei progetti'}[page];
  if(location.hash!=='#'+page)history.replaceState(null,'','#'+page);
  window.scrollTo({top:0,behavior:'instant'});
}
function step(number){
  [1,2,3].forEach(n=>{$('#create-step-'+n).hidden=n!==number;$(`[data-step="${n}"]`).classList.toggle('current',n===number)});
  if(number!==2)state.playing=false;
}
function filmCard(item){return `<article class="film-card"><button class="film-art" data-watch="${esc(item.id)}" aria-label="Guarda ${esc(item.title)}"><img src="${esc(item.cover)}" alt="Copertina di ${esc(item.title)}" loading="lazy"><span class="film-status">${item.kind==='production'?'MONTAGGIO VERIFICATO':'IN VIDEOTECA'}</span><span class="film-play">${icon('play')}</span></button><div class="film-info"><span class="tiny-label">ARTVISION · RITRATTO D’ARTISTA</span><h3>${esc(item.title)}</h3><p>${esc(item.subtitle)}</p><div class="film-links"><button class="text-button" data-watch="${esc(item.id)}">Guarda il film ${icon('arrow')}</button><a href="${esc(item.kit)}" download>${icon('down')} Kit completo</a></div></div></article>`}
function empty(title,text){return `<div class="empty"><h3>${esc(title)}</h3>${esc(text)}</div>`}
function renderLibrary(){
  if(!state.data)return;
  const q=($('#library-search').value||'').toLocaleLowerCase('it');
  const list=state.data.library.filter(x=>(x.title+' '+x.subtitle).toLocaleLowerCase('it').includes(q));
  $('#library-grid').innerHTML=list.length?list.map(filmCard).join(''):empty('Qui c’è spazio per il prossimo film.','Crea un progetto oppure prova un’altra ricerca.');
}
function renderTemplates(){
  const list=state.data.templates;
  $('#template-grid').innerHTML=list.map(t=>`<button type="button" class="template-choice ${state.selected===t.id?'selected':''}" data-template="${esc(t.id)}" ${!t.available?'disabled':''} aria-pressed="${state.selected===t.id}"><img src="${esc(t.cover)}" alt="${esc(t.name)}"><span class="template-text"><strong>${esc(t.name)}</strong><small>${esc(t.subtitle)}<br>${t.available?`${t.works} opere · ${time(t.seconds)} · fonti disponibili`:'Materiali da recuperare'}</small></span><span class="choice-check">${icon('check')}</span></button>`).join('');
  $('#choose-upload').classList.toggle('selected',state.selected==='upload');
}
function selectTemplate(id){
  if(!state.data)return;
  state.selected=id;state.project=null;state.requestId=null;
  $('#upload-fields').hidden=id!=='upload';$('#template-fields').hidden=id==='upload';$('#project-title').required=id!=='upload';
  $('#project-title').disabled=id==='upload';$('#upload-fields').querySelectorAll('input,textarea,select').forEach(el=>el.disabled=id!=='upload');
  if(id!=='upload'){
    const t=state.data.templates.find(t=>t.id===id);
    $('#project-title').value=t?.film_title||({monet:'Eighteen Works in the Light',redon:'Where Dreams Become Color',morisot:'A Shared Gesture'}[id]||t?.subtitle||'');
    $('#selection-summary').textContent=t?`${t.works} opere · ${time(t.seconds)} di regia proposta`:'';
  }else $('#selection-summary').textContent='Il tuo nuovo soggetto, le tue scelte di regia.';
  renderTemplates();step(1);
}
function statusChip(status){return `<span class="status-chip ${esc(status)}">${esc(labels[status]||status)}</span>`}
function jobCard(job,focus=false){
  if(job.status==='completed'&&focus)return `<article class="completion"><span class="complete-symbol">${icon('check')}</span><span class="eyebrow">DAL PROGETTO AL FILM</span><h2>Il tuo video è pronto.</h2><p>Il montaggio è concluso. Video e archivio ZIP sono stati verificati.<br>Guardalo con calma, poi porta con te tutti i materiali.</p><div class="job-actions"><button class="button gold" data-watch-job="${esc(job.id)}">Guarda il film ${icon('play')}</button><a class="button subtle" href="/api/jobs/${job.id}/files/kit" download>Scarica il kit ${icon('down')}</a></div><p class="field-note">Verifica tecnica completata. Nessuna pubblicazione o approvazione artistica esplicita attribuita automaticamente.</p></article>`;
  const phases=['prepare','render','verify','complete'],current=phases.indexOf(job.phase);
  const head=`<div class="job-head"><div><h3>${esc(job.title||state.project?.title||'Il tuo film')}</h3><p>${esc(job.artist||state.project?.artist||'ArtVision')} · ${new Date(job.created*1000).toLocaleDateString('it-IT',{day:'numeric',month:'short'})}</p></div>${statusChip(job.status)}</div>`;
  let actions='';
  if(job.status==='completed')actions=`<button class="button gold" data-watch-job="${job.id}">Guarda il film ${icon('play')}</button><a class="button subtle" href="/api/jobs/${job.id}/files/kit" download>Kit completo ${icon('down')}</a>`;
  else if(['failed','interrupted','cancelled'].includes(job.status))actions=`<button class="button gold" data-retry="${job.project}">Riprendi il montaggio ${icon('arrow')}</button><button class="button subtle" data-project="${job.project}">Apri il progetto</button>`;
  else actions=`<button class="button subtle" data-job="${job.id}">Segui la produzione ${icon('arrow')}</button><button class="text-button" data-cancel="${job.id}" ${job.status==='cancelling'?'disabled':''}>Annulla montaggio</button>`;
  return `<article class="job-card">${head}<div class="production-track">${['Materiali','Montaggio','Verifica','Consegna'].map((name,i)=>`<div class="${i<current?'passed':i===current?'current':''}">${name}</div>`).join('')}</div><p class="job-detail">${esc(job.message)}</p>${job.total?`<p class="job-count">${job.completed} / ${job.total} inquadrature completate</p>`:''}<div class="job-actions">${actions}</div>${focus&&job.events?.length?`<div class="job-events">${job.events.slice(-8).map(e=>`<div><time>${new Date(e.time*1000).toLocaleTimeString('it-IT',{hour:'2-digit',minute:'2-digit',second:'2-digit'})}</time><span>${esc(e.message)}</span></div>`).join('')}</div>`:''}</article>`;
}
function renderOverview(){
  const d=state.data;if(!d)return;
  const active=d.jobs.filter(j=>!terminal(j.status));
  $('#count-library').textContent=d.library.length;$('#count-active').textContent=active.length;$('#count-projects').textContent=d.projects.length;
  $('#engine-dot').classList.toggle('off',!d.engine_ready);$('#engine-label').textContent=d.engine_ready?'Motore di montaggio disponibile':'Motore non disponibile';
  $('#start-render').disabled=!d.engine_ready;$('#job-badge').hidden=!active.length;$('#job-badge').textContent=active.length;
  $('#home-library').innerHTML=d.library.length?d.library.slice(0,3).map(filmCard).join(''):empty('Il primo film comincia da qui.','Scegli un percorso e crea il tuo progetto.');
  $('#home-activity').innerHTML=d.jobs.length?d.jobs.slice(0,3).map(j=>`<div class="activity-item"><span>${icon(j.status==='completed'?'check':'clock')}</span><div><strong>${esc(j.title)}</strong><small>${esc(j.message)}</small></div><button class="text-button" data-job="${j.id}"><svg aria-hidden="true"><use href="#i-arrow"/></svg></button></div>`).join(''):'<div class="quiet-empty"><strong>Pronto per una nuova idea.</strong>Non ci sono montaggi in corso. Il prossimo può cominciare quando vuoi.</div>';
  $('#jobs-list').innerHTML=d.jobs.length?d.jobs.map(j=>jobCard(j)).join(''):empty('Lo studio è libero.','I montaggi appariranno qui quando avvierai il tuo primo progetto.');
  $('#projects-list').innerHTML=d.projects.length?d.projects.map(p=>`<article class="project-row"><div><span class="eyebrow">PROGETTO SALVATO</span><h3>${esc(p.title)}</h3><p>${esc(p.artist)} · ${new Date(p.created*1000).toLocaleDateString('it-IT')}</p></div><button class="button subtle" data-project="${p.id}">Apri progetto ${icon('arrow')}</button></article>`).join(''):empty('Le idee meritano un posto.','Prepara un’anteprima: il progetto e i suoi materiali saranno conservati insieme.');
  renderLibrary();
}
async function refresh(){
  const d=await api('/api/studio');const first=!state.data;state.data=d;
  if(first){const hero=d.templates.find(t=>t.available);if(hero){$('#hero-image').src=hero.hero;$('.hero-caption').innerHTML=esc(hero.name)+`<span>${esc(hero.hero_title)}${hero.hero_date?', '+esc(hero.hero_date):''}</span>`}const chosen=d.templates.find(t=>t.id===state.selected&&t.available)||d.templates.find(t=>t.available);if(chosen)selectTemplate(chosen.id);else selectTemplate('upload');}
  renderOverview();return d;
}
function review(project){
  state.project=project;state.playing=false;state.playTime=0;state.activeShot=-1;state.requestId=null;go('create');step(2);
  $('#review-title').textContent=project.title;$('#review-artist').textContent=project.artist;
  $('#review-sources').textContent=project.source_review==='declared_by_user'?'Fonti e licenze indicate da te: autenticità e diritti restano da verificare.':'Fonti conservate nella ricetta e nei materiali del progetto.';
  $('#review-meta').innerHTML=`<span>${project.works} opere</span><span>${time(project.seconds)}</span><span>Verticale 9:16</span><span>Musica senza voce</span>`;
  $('#shot-count').textContent=`${project.shots.length} inquadrature · tempi proposti`;
  $('#shot-strip').innerHTML=project.shots.map(s=>`<button class="shot-tile" data-shot="${s.index}" aria-label="Vai a ${esc(s.title)}"><img src="${esc(s.image)}" loading="lazy" alt="${esc(s.title)}"><div><strong>${esc(s.title)}</strong><small>${time(s.start)} · ${s.seconds.toFixed(1)} s</small></div></button>`).join('');
  $('#export-project').href=project.export;if(project.export_label)$('#export-project').textContent=project.export_label;$('#story-range').max=project.seconds;$('#story-range').step=.1;$('#story-range').value=0;showStory(0);
  $('#start-render').disabled=!state.data?.engine_ready;
}
function showStory(seconds){
  const p=state.project;if(!p)return;
  const s=p.shots.find(s=>seconds>=s.start&&seconds<s.start+s.seconds)||p.shots[p.shots.length-1];
  if(s.index!==state.activeShot){$('#story-image').src=s.image;$('#story-image').alt=s.title;state.activeShot=s.index}
  $('#story-time').textContent=`${time(seconds)} / ${time(p.seconds)}`;$('#story-range').value=seconds;
}
function animateStory(now){
  if(!state.playing||!state.project)return;
  state.playTime=Math.min(state.project.seconds,(now-state.playStarted)/1000);showStory(state.playTime);
  if(state.playTime>=state.project.seconds){state.playing=false;$('#story-play').style.opacity='1';return}
  requestAnimationFrame(animateStory);
}
async function openProject(id){try{review(await api('/api/projects/'+id))}catch(e){toast(e.message)}}
async function followJob(id){
  try{state.job=await api('/api/jobs/'+id);go('create');step(3);$('#production-focus').innerHTML=jobCard(state.job,true);$$('.steps li').forEach(x=>x.classList.toggle('current',x.dataset.step==='3'))}catch(e){toast(e.message)}
}
async function startRender(pid){
  const button=$('#start-render');button.disabled=true;button.textContent='Avvio del montaggio…';
  try{state.requestId=state.requestId||crypto.randomUUID();const job=await post('/api/projects/'+pid+'/render',{request_id:state.requestId});await followJob(job.id);await refresh();toast('Il montaggio è avviato. Puoi continuare a usare lo studio.')}
  catch(e){toast(e.message)}finally{button.disabled=false;button.innerHTML='Crea il video '+icon('arrow')}
}
function watch(item){
  $('#player-title').textContent=item.title;$('#film-player').src=item.video;$('#player-video').href=item.video;$('#player-kit').href=item.kit;$('#player-cover').href=item.cover||'';$('#player-cover').hidden=!item.cover;$('#player-poster').href=item.poster||'';$('#player-poster').hidden=!item.poster;
  $('#player-dialog').showModal();$('#film-player').play().catch(()=>{});
}
async function watchJob(id){
  try{const job=await api('/api/jobs/'+id);if(job.status!=='completed')return toast('Il video non è ancora pronto.');const p=state.data.projects.find(p=>p.id===job.project);watch({title:p?.title||'Il tuo film',video:job.files.video,kit:job.files.kit,cover:job.files.cover,poster:job.files.poster})}catch(e){toast(e.message)}
}
function uploadRows(files){
  state.uploads.forEach(x=>URL.revokeObjectURL(x.url));state.uploads=files.map(file=>({file,url:URL.createObjectURL(file)}));
  $('#upload-list').innerHTML=state.uploads.map((x,i)=>`<article class="uploaded-work" data-upload-index="${i}"><img src="${esc(x.url)}" alt="Opera ${i+1}"><div class="uploaded-fields"><label>Titolo dell’opera<input data-field="title" maxlength="150" value="${esc(x.file.name.replace(/\.[^.]+$/,''))}" required></label><label>Durata (secondi)<input data-field="seconds" type="number" min="2" max="20" step=".1" value="4" required></label><label class="wide">Fonte originale (https://…)<input data-field="source" type="url" placeholder="Pagina del museo o della fonte" required></label><label>Licenza<select data-field="license"><option value="CC0">CC0</option><option value="PUBLIC DOMAIN">Pubblico dominio</option><option value="CC BY 4.0">CC BY 4.0</option></select></label><label>Funzione dell’immagine<input data-field="purpose" maxlength="400" placeholder="Cosa voglio far vedere"></label><div class="upload-order wide"><button type="button" class="button subtle" data-move-upload="up" aria-label="Sposta opera prima">Su ↑</button><button type="button" class="button subtle" data-move-upload="down" aria-label="Sposta opera dopo">Giù ↓</button></div></div></article>`).join('');
  $('#selection-summary').textContent=`${files.length} immagini · ordine di caricamento`;
}
$('#project-form').addEventListener('submit',async event=>{
  event.preventDefault();const button=$('#prepare-project');button.disabled=true;button.textContent='Preparo il progetto…';
  try{
    let p;
    if(state.selected==='upload'){
      if(!state.uploads.length)throw Error('Aggiungi almeno un’immagine originale.');
      const body=new FormData();const rows=$$('.uploaded-work').map((el,i)=>{const row={file:'image'+i};el.querySelectorAll('[data-field]').forEach(input=>row[input.dataset.field]=input.dataset.field==='seconds'?Number(input.value):input.value.trim());body.append('image'+i,state.uploads[i].file);return row});
      const duration=rows.reduce((total,row)=>total+row.seconds,0);if(!Number.isFinite(duration)||duration<=7.5||duration>90)throw Error('Scegli tempi per una durata totale superiore a 7,5 secondi e non oltre 90.');
      const meta={artist:$('#upload-artist').value.trim(),title:$('#upload-title').value.trim(),direction:$('#upload-direction').value.trim(),music:$('#upload-music').value,images:rows};
      if(!meta.artist||!meta.title)throw Error('Indica artista e titolo del film.');
      if(state.data.transport==='r2-actions'){
        const total=state.uploads.reduce((n,x)=>n+x.file.size,0);if(total>128*1024*1024||state.uploads.some(x=>x.file.size>30*1024*1024))throw Error('Usa immagini entro 30 MiB ciascuna e 128 MiB complessivi.');
        for(let i=0;i<rows.length;i++){const file=state.uploads[i].file;button.textContent=`Carico opera ${i+1} di ${rows.length}…`;const sha=[...new Uint8Array(await crypto.subtle.digest('SHA-256',await file.arrayBuffer()))].map(x=>x.toString(16).padStart(2,'0')).join('');const uploaded=await api('/api/uploads',{method:'PUT',headers:{'Content-Type':file.type,'X-Studio-SHA256':sha},body:file});rows[i].upload=uploaded.id;}
        p=await post('/api/projects',{...meta,template:'upload'});
      }else{body.append('metadata',JSON.stringify(meta));p=await api('/api/projects/upload',{method:'POST',body});}
    }else p=await post('/api/projects',{template:state.selected,title:$('#project-title').value.trim()});
    await refresh();review(p);toast('Progetto salvato. Guarda lo storyboard prima del montaggio.');
  }catch(e){toast(e.message)}finally{button.disabled=false;button.innerHTML='Prepara l’anteprima '+icon('arrow')}
});
$('#start-render').addEventListener('click',()=>{if(state.project)startRender(state.project.id)});
$('#back-to-subject').addEventListener('click',()=>step(1));
$('#choose-upload').addEventListener('click',()=>selectTemplate('upload'));
$('#upload-images').addEventListener('change',event=>{const files=[...event.target.files];if(files.length>24){toast('Scegli al massimo 24 immagini.');event.target.value='';return}uploadRows(files)});
$('#upload-list').addEventListener('input',event=>{if(event.target.dataset.field!=='seconds')return;const total=$$('#upload-list [data-field="seconds"]').reduce((n,el)=>n+Number(el.value),0);$('#selection-summary').textContent=`${state.uploads.length} immagini · ${total.toFixed(1)} secondi complessivi`;});
$('#library-search').addEventListener('input',renderLibrary);
$('#story-play').addEventListener('click',()=>{state.playing=!state.playing;if(state.playing){if(state.playTime>=state.project.seconds)state.playTime=0;state.playStarted=performance.now()-state.playTime*1000;$('#story-play').style.opacity='.2';requestAnimationFrame(animateStory)}else $('#story-play').style.opacity='1'});
$('#story-range').addEventListener('input',event=>{state.playing=false;state.playTime=Number(event.target.value);showStory(state.playTime);$('#story-play').style.opacity='1'});
$('#close-player').addEventListener('click',()=>$('#player-dialog').close());
$('#player-dialog').addEventListener('close',()=>{$('#film-player').pause();$('#film-player').removeAttribute('src');$('#film-player').load()});
$('#login-form').addEventListener('submit',async event=>{
  event.preventDefault();$('#login-error').textContent='';
  try{await post('/api/login',{password:$('#password').value});$('#password').value='';$('#login').hidden=true;$('#shell').inert=false;await refresh()}catch(e){$('#login-error').textContent=e.message}
});
document.addEventListener('click',async event=>{
  const el=event.target.closest('button,a');if(!el)return;
  if(el.dataset.moveUpload){
    const row=el.closest('.uploaded-work'),list=$('#upload-list'),index=[...list.children].indexOf(row),next=index+(el.dataset.moveUpload==='up'?-1:1);
    if(next<0||next>=state.uploads.length)return;
    const target=list.children[next];if(next<index)list.insertBefore(row,target);else list.insertBefore(target,row);
    const [item]=state.uploads.splice(index,1);state.uploads.splice(next,0,item);el.focus();toast('Ordine delle opere aggiornato.');return;
  }
  if(el.dataset.page){go(el.dataset.page);return}
  if(el.dataset.template){selectTemplate(el.dataset.template);return}
  if(el.dataset.watch){const item=state.data?.library.find(x=>x.id===el.dataset.watch);if(item)watch(item);return}
  if(el.dataset.watchJob){watchJob(el.dataset.watchJob);return}
  if(el.dataset.project){openProject(el.dataset.project);return}
  if(el.dataset.job){followJob(el.dataset.job);return}
  if(el.dataset.retry){state.requestId=null;await openProject(el.dataset.retry);return}
  if(el.dataset.cancel){el.disabled=true;try{await post('/api/jobs/'+el.dataset.cancel+'/cancel',{});await refresh();if(state.job?.id===el.dataset.cancel)await followJob(el.dataset.cancel)}catch(e){toast(e.message)}finally{el.disabled=false}return}
  if(el.dataset.shot!==undefined&&state.project){state.playing=false;state.playTime=state.project.shots[Number(el.dataset.shot)].start;showStory(state.playTime);$('#story-play').style.opacity='1';return}
});
window.addEventListener('hashchange',()=>go(location.hash.slice(1)));
async function poll(){
  if(state.polling||document.hidden||!state.data)return;const interval=state.data.jobs.some(j=>!terminal(j.status))?5000:60000;if(Date.now()-lastPoll<interval)return;lastPoll=Date.now();
  state.polling=true;
  try{await refresh();if(state.job&&!terminal(state.job.status)){const job=await api('/api/jobs/'+state.job.id);state.job=job;if(state.page==='create'&&!$('#create-step-3').hidden)$('#production-focus').innerHTML=jobCard(job,true)}}catch(e){$('#engine-label').textContent='Connessione da ripristinare';$('#engine-dot').classList.add('off')}finally{state.polling=false}
}
(async()=>{try{const session=await api('/api/session');if(session.login_kind==='github-token'){$('#credential-label').textContent='Chiave di accesso GitHub';$('#login-help').hidden=false;$('#login-help').innerHTML='Usa una chiave del tuo account per questo repository, con accesso Actions in lettura e scrittura. Sessione cifrata di otto ore, riservata al tuo account. <a href="https://github.com/settings/personal-access-tokens/new" target="_blank" rel="noopener">Configura la chiave su GitHub</a>';}if(!session.authenticated){showLogin();return}await refresh();go(location.hash.slice(1)||'home')}catch(e){toast(e.message);$('#engine-label').textContent='Studio non raggiungibile'}})();
setInterval(poll,2500);
