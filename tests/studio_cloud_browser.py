"""Manual integration test against the loopback TLS fixture, not GitHub itself.

Uses real uploaded artwork, the real production gateway and renderer. GitHub
dispatch/JWKS/R2 are local test doubles; no real workflow or provider is called.
"""
import argparse,concurrent.futures,json,ssl,sys,urllib.request,zipfile
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import studio_actions_runner as runner

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--base',default='https://127.0.0.1:9443');parser.add_argument('--sources',type=Path,required=True);parser.add_argument('--out',type=Path,required=True);args=parser.parse_args()
    if not args.base.startswith('https://127.0.0.1:'):raise ValueError('This test only targets a loopback fixture')
    args.out.mkdir(parents=True,exist_ok=True)
    # Trust only the explicit local test fixture in this process.
    opener=urllib.request.build_opener(urllib.request.HTTPSHandler(context=ssl._create_unverified_context()))
    class Local(runner.Transport):
        def token(self):
            with opener.open(args.base+'/__test/token') as response:return json.load(response)['token']
        def request(self,action,method='GET',data=None,headers=None):
            return opener.open(urllib.request.Request(args.base+'/api/runner/'+self.job+'/'+action,method=method,data=data,headers={'Authorization':'Bearer '+self.token(),**(headers or {})}),timeout=180)
    with sync_playwright() as playwright:
        browser=playwright.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox'])
        context=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,ignore_https_errors=True,accept_downloads=True)
        page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(args.base+'/studio');page.wait_for_selector('#login:not([hidden])');assert page.locator('#credential-label').inner_text()=='Chiave di accesso GitHub'
        page.locator('#password').fill('local-fixture-only-not-a-real-key');page.locator('#login-form button').click();page.wait_for_selector('#login[hidden]',state='attached');page.wait_for_selector('#home-library .film-card')
        page.locator('.mobile-nav [data-page="create"]').click();page.locator('#choose-upload').click();page.locator('#upload-artist').fill('Claude Monet');page.locator('#upload-title').fill('Two Moments of Light')
        page.locator('#upload-images').set_input_files([str(args.sources/'135382.jpg'),str(args.sources/'136510.jpg')])
        for i,title in enumerate(['The Red Kerchief','Water Lilies']):
            row=page.locator('.uploaded-work').nth(i);row.locator('[data-field="title"]').fill(title);row.locator('[data-field="source"]').fill('https://www.clevelandart.org/art/'+('1958.39' if i==0 else '1960.81'));row.locator('[data-field="seconds"]').fill('4.3')
        with page.expect_response(lambda r:r.url.endswith('/api/projects') and r.request.method=='POST') as response:page.locator('#prepare-project').click()
        assert response.value.status==201,response.value.text();project=response.value.json();page.wait_for_function('document.querySelector("#story-image").naturalWidth>0')
        assert 'JSON' in page.locator('#export-project').inner_text();page.screenshot(path=str(args.out/'cloud-project-android.png'),full_page=True)
        with page.expect_response(lambda r:r.url.endswith('/render')) as response:page.locator('#start-render').click()
        assert response.value.status==202,response.value.text();job=response.value.json();print('Private job dispatched in local fixture:',job['id'],flush=True)
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            future=pool.submit(runner.run_job,Local(job['id']),args.out/'runner-state')
            page.wait_for_function('document.querySelector("#production-focus")?.textContent.includes("Il tuo video è pronto.")',timeout=240000)
            assert future.result(timeout=20) is True
        page.screenshot(path=str(args.out/'cloud-completed-android.png'),full_page=True);page.locator('[data-watch-job]').first.click();page.wait_for_function('document.querySelector("#film-player").videoWidth>0')
        media=page.locator('#film-player').evaluate('(v)=>({width:v.videoWidth,height:v.videoHeight,duration:v.duration})');assert media['width']==720 and media['height']==1280 and abs(media['duration']-8.6)<.1
        with page.expect_download() as download:page.locator('#player-kit').click()
        kit=args.out/'cloud-kit.zip';download.value.save_as(kit)
        with zipfile.ZipFile(kit) as archive:assert archive.testzip() is None
        assert not page.evaluate('document.documentElement.scrollWidth>innerWidth');assert not errors,errors
        with opener.open(args.base+'/__test/dispatches') as response:dispatches=json.load(response)['jobs']
        assert dispatches==[job['id']]
        result={'project':project['id'],'job':job['id'],'media':media,'zip_crc':'passed','dispatch_count':len(dispatches),'browser_errors':errors,'android_horizontal_overflow':False,'real_renderer_and_private_transfer':True,'real_github_workflow_executed':False,'github_and_r2':'local_test_doubles','api_provider_calls':0}
        (args.out/'RESULT.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));browser.close()

if __name__=='__main__':main()
