import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { DatabaseSync } from 'node:sqlite';
import { readFile } from 'node:fs/promises';
import { chromium, devices } from 'playwright';
import worker, { Council } from './dist/worker.mjs';

const db=new DatabaseSync(':memory:');
let timer, council;
const storage={
  sql:{exec(q,...v){const rows=db.prepare(q).all(...v);return {toArray:()=>rows};}},
  transactionSync(fn){db.exec('BEGIN');try{const r=fn();db.exec('COMMIT');return r;}catch(e){db.exec('ROLLBACK');throw e;}},
  setAlarm(at){clearTimeout(timer);if(at-Date.now()<5000)timer=setTimeout(()=>council.alarm().catch(console.error),150);},
  deleteAlarm(){clearTimeout(timer);}
};
council=new Council({storage},{COUNCIL_OPENROUTER_KEY:'local-synthetic-openrouter-fixture'});
const key='local-browser-fixture-not-a-production-secret';
const env={COUNCIL_KEY:key,COUNCIL_AGENT_KEY:'local-test-agent-fixture-key',COUNCIL:{getByName:()=>({fetch:(url,opts)=>council.fetch(new Request(url,opts))})}};
// No real provider requests. Every upstream completion is a labeled fixture.
globalThis.fetch=async (url,opts)=>{
  const endpoint=String(url);
  const mid='nvidia/nemotron-3.5-super-vl:free';
  if(endpoint.endsWith('openrouter.ai/api/v1/key'))return Response.json({data:{is_free_tier:true,free_model_daily_requests:{remaining:20}}});
  if(endpoint.endsWith('openrouter.ai/api/v1/models'))return Response.json({data:[{id:mid,architecture:{input_modalities:['text'],output_modalities:['text']},pricing:{prompt:'0',completion:'0',request:'0'}}]});
  const data=JSON.parse(opts.body);
  if(data.model===mid&&endpoint.includes('openrouter.ai'))return Response.json({model:mid,usage:{cost:0},choices:[{message:{content:'Risposta di prova: 42'},finish_reason:'stop'}]});
  if(data.model===mid)return new Response('',{status:429,headers:{'Retry-After':'60'}});
  const system=data.messages[0].content;
  await new Promise(resolve=>setTimeout(resolve,2300));
  return Response.json({choices:[{message:{content:system.includes('Produci una sola risposta collettiva')?'Sintesi di prova: 42':'Risposta di prova: 42'}}]});
};
const server=createServer(async(req,res)=>{
  try{
    const chunks=[];for await(const chunk of req)chunks.push(chunk);
    const body=chunks.length?Buffer.concat(chunks):undefined;
    const r=await worker.fetch(new Request('http://localhost:'+server.address().port+req.url,{method:req.method,headers:req.headers,body}),env);
    res.writeHead(r.status,Object.fromEntries(r.headers));res.end(Buffer.from(await r.arrayBuffer()));
  }catch(e){console.error(e);res.writeHead(500);res.end('fixture error');}
});
await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
const url='http://localhost:'+server.address().port;
let browser;
try{
  browser=await chromium.launch({channel:'chrome',headless:true,args:['--no-sandbox']});
  const context=await browser.newContext({...devices['Pixel 7'],acceptDownloads:true});
  const page=await context.newPage();
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  const visible=async(selector)=>page.locator(selector).waitFor({state:'visible',timeout:12000});
  const checkWidth=async()=>{
    const size=await page.evaluate(()=>({width:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth}));
    assert.ok(size.scroll<=size.width+2,JSON.stringify(size));
  };
  // Simulate the exact mixed-version failure reported on Android: old HTML + new stable JS.
  const currentHTML=await (await page.request.get(url)).text();
  assert.match(currentHTML,/\/boot-[a-f0-9]{16}\.js/);
  const oldHTML=currentHTML.replace(/<script defer src="[^"]+"><\/script>/,'<script type="module" src="/app.mjs"></script>').replace('id="home-orbit"','id="old-home"').replace('id="theme-toggle"','id="old-theme"');
  await page.route(url+'/',route=>route.fulfill({contentType:'text/html',body:oldHTML}),{times:1});
  await page.goto(url);
  await page.waitForURL('**/aurora?fresh=*');
  await visible('#login');
  errors.length=0; // the deliberate legacy module abort is not a fresh-page error
  assert.equal(await page.locator('html').getAttribute('data-boot'),'ready');
  await page.locator('#key').fill(key);
  await page.locator('#enter').click();
  await visible('#prompt');
  await page.waitForFunction(()=>!document.querySelector('#start-button').disabled);
  // Simulate the user's seven OVH models being paused. No real cooldown is modified.
  db.prepare('INSERT INTO model_pauses VALUES (?,?)').run('provider:https://oai.endpoints.kepler.ai.cloud.ovh.net/v1/chat/completions',Date.now()+3600000);
  await page.locator('#model-settings summary').click();
  await page.locator('#reload').click();
  await page.waitForFunction(()=>!document.querySelector('#reload').disabled&&document.querySelector('#model-count').textContent.includes('5/12'));
  assert.match(await page.locator('#availability-detail').innerText(),/7 modelli non selezionabili/);
  await page.locator('#availability-universal').click();
  await page.waitForFunction(()=>!document.querySelector('#access-mode').disabled&&document.querySelector('#model-count').textContent.includes('8/15'));
  assert.equal(await page.locator('#models input:checked').count(),8);
  db.prepare('DELETE FROM model_pauses WHERE id=?').run('provider:https://oai.endpoints.kepler.ai.cloud.ovh.net/v1/chat/completions');
  await page.locator('#access-mode').selectOption('anonymous');
  await page.waitForFunction(()=>!document.querySelector('#access-mode').disabled&&document.querySelector('#model-count').textContent.includes('12/12'));
  await page.locator('#model-settings summary').click();


  assert.equal(await page.locator('#home-orbit .orbit-agent').count(),6);
  assert.equal(await page.locator('#home-orbit .extra-agent').count(),6);
  await page.locator('#theme-toggle').click();assert.equal(await page.locator('html').getAttribute('data-theme'),'dark');
  await page.locator('#theme-toggle').click();assert.equal(await page.locator('html').getAttribute('data-theme'),'light');
  await page.locator('#model-settings summary').click();
  assert.equal(await page.locator('#access-mode').inputValue(),'anonymous');
  assert.equal(await page.locator('#models input:checked').count(),12,'Anonymous available models selected on first login');
  await page.locator('#access-mode').selectOption('api_key');
  await page.waitForFunction(()=>document.querySelectorAll('#models input').length===5&&!document.querySelector('#access-mode').disabled);
  assert.equal(await page.locator('#models input[value="ovh/deepseek-v4-flash"]').count(),0);
  await page.locator('#access-mode').selectOption('all');
  await page.waitForFunction(()=>document.querySelectorAll('#models input').length===15&&!document.querySelector('#access-mode').disabled);
  await page.locator('#reload').click();
  await page.waitForFunction(()=>!document.querySelector('#reload').disabled);
  assert.equal(await page.locator('#models input:checked').count(),15);
  const tile=page.locator('#models input[value="kilo/nemotron-super"]');
  assert.equal(await tile.count(),1);
  assert.match(await tile.locator('..').innerText(),/Kilo → OpenRouter/);
  assert.equal(await page.locator('#models input[value="kilo/nemotron-lightning"]').count(),1);
  await page.locator('#select-verified').click();
  assert.equal(await page.locator('#models input:checked').count(),8);
  await page.locator('#select-all').click();
  assert.equal(await page.locator('#models input:checked').count(),15);
  await page.locator('#select-top').click();
  assert.equal(await page.locator('#models input:checked').count(),5);
  await page.locator('#select-none').click();
  assert.equal(await page.locator('#models input:checked').count(),0);
  await page.locator('#reload').click();await page.waitForFunction(()=>!document.querySelector('#reload').disabled);
  assert.equal(await page.locator('#models input:checked').count(),0,'Manual deselection survives reload');
  for(const id of ['ovh/deepseek-v4-flash','horde/apertus-8b','ovh/gpt-oss-20b'])await page.locator('#models input[value="'+id+'"]').check();
  await tile.check();
  await page.locator('#model-settings summary').click();
  await checkWidth();
  await page.screenshot({path:'aurora-mobile.png',fullPage:true});
  await page.locator('#prompt').fill('Quanto fa 17+25?\nCalcolo verificabile: 17+25');
  await page.locator('#start-button').click();
  await page.locator('#live-orbit .agent-running').first().waitFor({timeout:10000});
  assert.equal(await page.locator('#live-orbit.is-working').count(),1);
  await page.getByText('Sintesi di prova: 42',{exact:false}).first().waitFor({timeout:15000});
  assert.match(await page.locator('#rounds').innerText(),/Calcolo: 17\+25 = 42/);
  assert.match(await page.locator('#discussion-access').innerText(),/Universale/);
  const providerCard=page.locator('details.model-response[data-key$="/kilo/nemotron-super"]').first();
  assert.match(await providerCard.locator('summary').innerText(),/Recuperata/);
  await providerCard.locator('summary').click();
  await page.getByText('Fornitore: OpenRouter · riserva automatica',{exact:true}).first().waitFor({state:'visible',timeout:5000});
  await checkWidth();
  await page.locator('#continue').click();
  await page.waitForFunction(()=>document.querySelectorAll('.round').length===2&&document.querySelector('#progress').textContent.includes('Completato'));
  await page.locator('#action-menu summary').click();
  const pending=page.waitForEvent('download');
  await page.locator('#export').click();
  const download=await pending;
  assert.match(await readFile(await download.path(),'utf8'),/17\+25 = 42/);
  await page.locator('#account-menu summary').click();
  await page.locator('#control-tab').click();
  await visible('#control-center');
  await page.locator('#control-models article').first().waitFor();
  assert.match(await page.locator('#control-quotas').innerText(),/180 chiamate interne/);
  await page.locator('#control-refresh').click();
  await page.getByText('OpenRouter, quota esterna rilevata: 20 richieste rimaste',{exact:false}).waitFor();
  await page.locator('#control-search').fill('Nemotron');
  assert.ok(await page.locator('#control-models article').count()>0);
  await page.locator('#control-search').fill('');
  await page.locator('#control-filter').selectOption('worked');
  assert.match(await page.locator('#control-models').innerText(),/Almeno un successo documentato/);
  assert.equal(await page.locator('#control-events').isVisible(),false);
  await page.locator('#diagnostic-logs summary').click();
  assert.match(await page.locator('#control-events').innerText(),/HTTP 429/);
  const logPending=page.waitForEvent('download');await page.locator('#control-export').click();
  const log=await logPending;
  assert.ok(JSON.parse(await readFile(await log.path(),'utf8')).events.length>0);
  await checkWidth();
  await page.locator('#history').click();
  await visible('#archive');
  await page.locator('#items button').first().click();
  await visible('#discussion');
  await page.waitForFunction(()=>document.querySelectorAll('.round').length===2);
  await page.reload();
  await visible('#prompt');
  await page.locator('#resume').click();
  await page.waitForFunction(()=>document.querySelectorAll('.round').length===2);
  await page.locator('#account-menu summary').click();
  await page.locator('#logout').click();
  await visible('#login');
  const desktop=await browser.newContext({viewport:{width:1440,height:900}});
  const desk=await desktop.newPage();
  await desk.goto(url);await desk.locator('#login').waitFor();
  await desk.locator('#key').fill(key);await desk.locator('#enter').click();
  await desk.locator('#home-orbit .orbit-agent').first().waitFor();
  assert.ok(await desk.locator('#desktop-rail').isVisible());
  assert.equal(await desk.locator('#home-orbit .orbit-agent').count(),6);
  assert.ok(await desk.evaluate(()=>document.documentElement.scrollWidth<=document.documentElement.clientWidth+2));
  await desk.screenshot({path:'aurora-desktop.png',fullPage:true});
  await desktop.close();
  const fresh=await browser.newContext({...devices['Pixel 7']});
  const recovery=await fresh.newPage();
  await recovery.route('**/api/status',route=>route.abort(),{times:1});
  await recovery.goto(url+'/aurora');
  await recovery.getByRole('button',{name:'Riprova',exact:true}).waitFor();
  await recovery.getByRole('button',{name:'Riprova',exact:true}).click();
  await recovery.locator('#login').waitFor();
  assert.equal(await recovery.locator('html').getAttribute('data-boot'),'ready');
  await fresh.close();
  const denied=await page.request.get(url+'/api/discussions');
  assert.equal(denied.status(),401);
  assert.deepEqual(errors,[]);
  console.log('MOBILE_SMOKE_OK '+JSON.stringify({device:'Pixel 7 emulation',realLocalBackend:true,providerFixtures:true,login:true,discussion:true,continue:true,evidence:true,export:true,history:true,resume:true,logout:true,noHorizontalOverflow:true,noPageErrors:true}));
}finally{
  await browser?.close();
  clearTimeout(timer);
  server.closeAllConnections();
  await new Promise(resolve=>server.close(resolve));
}
