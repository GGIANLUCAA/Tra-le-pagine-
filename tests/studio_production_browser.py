import argparse,json,time,hashlib,zipfile
from pathlib import Path
from playwright.sync_api import sync_playwright
parser=argparse.ArgumentParser(description='Manual browser integration test: renders one real 8.6-second film without APIs. Use a disposable server state.')
parser.add_argument('--base',default='http://127.0.0.1:8766');parser.add_argument('--sources',type=Path,required=True);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
out=args.output;out.mkdir(parents=True,exist_ok=True);base=args.base;sources=args.sources
with sync_playwright() as p:
 browser=p.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 context=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,accept_downloads=True)
 page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto(base);page.wait_for_selector('#home-library .film-card')
 page.locator('.mobile-nav [data-page="create"]').click();page.locator('#choose-upload').click()
 page.locator('#upload-artist').fill('Claude Monet');page.locator('#upload-title').fill('Studio Pipeline Check');page.locator('#upload-direction').fill('Verifica funzionale del centro: due opere autentiche, immagini intere e file finali verificati.')
 page.locator('#upload-images').set_input_files([str(sources/'135382.jpg'),str(sources/'136510.jpg')])
 rows=page.locator('.uploaded-work');assert rows.count()==2
 for i,(title,url) in enumerate([('The Red Kerchief','https://clevelandart.org/art/1958.39'),('Water Lilies (Agapanthus)','https://clevelandart.org/art/1960.81')]):
  rows.nth(i).locator('[data-field="title"]').fill(title);rows.nth(i).locator('[data-field="source"]').fill(url);rows.nth(i).locator('[data-field="seconds"]').fill('4.3')
 with page.expect_response(lambda r:r.url.endswith('/api/projects/upload')) as response:page.locator('#prepare-project').click()
 res=response.value;assert res.status==201,(res.status,res.text());project=res.json();print('Project saved',project['id'],project['seconds'],flush=True)
 page.wait_for_selector('#create-step-2:not([hidden])');page.wait_for_function('document.querySelector("#story-image").naturalWidth>0');page.screenshot(path=str(out/'android-review.png'),full_page=True)
 page.locator('#story-play').click();page.wait_for_timeout(500);assert float(page.locator('#story-range').input_value())>0;page.locator('#story-play').click()
 with page.expect_response(lambda r:r.url.endswith('/render')) as response:page.locator('#start-render').click()
 res=response.value;assert res.status==202,(res.status,res.text());job=res.json();print('Real render started',job['id'],flush=True)
 page.wait_for_selector('#create-step-3:not([hidden])');page.screenshot(path=str(out/'android-rendering.png'),full_page=True)
 page.wait_for_function('document.querySelector("#production-focus")?.textContent.includes("Il tuo video è pronto.")',timeout=180000)
 page.screenshot(path=str(out/'android-completed.png'),full_page=True)
 print('Render, full decode and packaging completed',flush=True)
 page.locator('[data-watch-job]').first.click();page.wait_for_function('document.querySelector("#film-player").videoWidth>0',timeout=20000)
 media=page.locator('#film-player').evaluate('(v)=>({width:v.videoWidth,height:v.videoHeight,duration:v.duration})');assert media['width']==720 and media['height']==1280 and abs(media['duration']-8.6)<.1,media
 page.screenshot(path=str(out/'android-player.png'))
 with page.expect_download() as download:page.locator('#player-kit').click()
 path=out/'e2e-kit.zip';download.value.save_as(path)
 with zipfile.ZipFile(path) as z:assert z.testzip() is None;assert any(n.endswith('.mp4') for n in z.namelist())
 result=dict(project=project['id'],job=job['id'],media=media,zip_crc='PASS',browser_errors=errors,mobile_overflow=page.evaluate('document.documentElement.scrollWidth>innerWidth'),ui_upload_to_finished_video=True)
 assert not errors,errors
 (out/'E2E_RESULT.json').write_text(json.dumps(result,indent=2));print(json.dumps(result),flush=True)
 browser.close()
