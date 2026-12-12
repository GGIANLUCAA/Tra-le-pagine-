"""Private studio API contracts. Rendering is tested separately through the browser."""
import http.client,http.cookiejar,io,json,shutil,sqlite3,sys,tempfile,threading,unittest,urllib.error,urllib.request,wave,zipfile
from pathlib import Path
from unittest.mock import patch
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from studio_production_server import Studio,Handler,ThreadingHTTPServer
from artist_portrait_v1 import filehash

class ProductionServerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.assets=self.root/'sources';self.assets.mkdir()
        Image.new('RGB',(900,1200),'#54765a').save(self.assets/'art.jpg')
        with wave.open(str(self.assets/'music.wav'),'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000);w.writeframes(b'\0\0'*8000*15)
        self.plan={'schema':'artist-portrait-v1','id':'fixture_artist','artist':'Test Artist','narrated':False,'assets':[dict(id='a',file='art.jpg',creator='Test Artist',role='artwork',license='CC0',source_url='https://museum.example/art',sha256=filehash(self.assets/'art.jpg'),title='A documented work')],'music':dict(file='music.wav',creator='Test Composer',license='CC0',source_url='https://music.example/recording',sha256=filehash(self.assets/'music.wav')),'shots':[dict(asset_id='a',frames=258,caption='',text_style='none',layout='whole_artwork',purpose='Show the documented composition')]}
        self.planfile=self.root/'plan.json';self.planfile.write_text(json.dumps(self.plan))
        self.catalog={'templates':[dict(id='monet',name='Test Artist',subtitle='A Quiet Room',plan=str(self.planfile),assets=str(self.assets),video=str(self.root/'not-yet.mp4'),cover=str(self.assets/'art.jpg'),kit=str(self.root/'not-yet.zip'),hero_asset='a')]}
        self.app=Studio(self.root/'state',self.catalog);self.app.password=''
        self.server=ThreadingHTTPServer(('127.0.0.1',0),Handler);self.server.studio=self.app
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        self.base='http://127.0.0.1:'+str(self.server.server_port)
        self.client=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.app.executor.shutdown(wait=False,cancel_futures=True);self.tmp.cleanup()
    def request(self,path,body=None,headers=None,method=None):
        req=urllib.request.Request(self.base+path,data=json.dumps(body).encode() if body is not None else None,headers=headers or {},method=method)
        try:
            with self.client.open(req) as response:return response.status,response.headers,response.read()
        except urllib.error.HTTPError as e:return e.code,e.headers,e.read()
    def login_local(self):self.request('/')
    def create(self):return self.app.create(dict(template='monet',title='A Quiet Room'))
    def test_api_is_private_and_cross_origin_writes_are_refused(self):
        self.assertEqual(self.request('/api/studio')[0],401)
        self.login_local();self.assertEqual(self.request('/api/studio')[0],200)
        self.assertEqual(self.request('/api/projects',{'template':'monet'},headers={'Origin':'https://elsewhere.example'})[0],403)
        self.assertEqual(self.app.overview()['projects'],[])
    def test_password_login_and_cookie_do_not_expose_password_in_api(self):
        self.app.password='fixture-password';self.login_local()
        self.assertEqual(self.request('/api/studio')[0],401)
        headers={'Origin':self.base,'Content-Type':'application/json'}
        self.assertEqual(self.request('/api/login',{'password':'wrong'},headers)[0],401)
        status,response_headers,_=self.request('/api/login',{'password':'fixture-password'},headers)
        self.assertEqual(status,200);self.assertIn('HttpOnly',response_headers['Set-Cookie']);self.assertIn('SameSite=Strict',response_headers['Set-Cookie'])
        status,_,data=self.request('/api/studio');self.assertEqual(status,200);self.assertNotIn(b'fixture-password',data)
    def test_project_snapshot_survives_changes_to_original_files(self):
        p=self.create();snapshot=self.app.project_dir(p['id'])/'assets'/'art.jpg';before=filehash(snapshot)
        (self.assets/'art.jpg').write_bytes(b'original changed')
        self.assertEqual(filehash(snapshot),before)
        self.assertEqual(self.app.project_view(p['id'])['seconds'],8.6)
    def test_bad_source_hash_blocks_project_instead_of_claiming_ready(self):
        self.plan['assets'][0]['sha256']='0'*64;self.planfile.write_text(json.dumps(self.plan))
        with self.assertRaisesRegex(ValueError,'SHA mismatch'):self.create()
        self.assertEqual(self.app.overview()['projects'],[])
    def test_idempotency_and_active_job_deduplicate_render_requests(self):
        p=self.create()
        with patch.object(self.app.executor,'submit') as submit:
            a=self.app.enqueue(p['id'],'same-request');b=self.app.enqueue(p['id'],'same-request');c=self.app.enqueue(p['id'],'another-request')
            self.assertEqual(a['id'],b['id']);self.assertEqual(a['id'],c['id']);self.assertEqual(submit.call_count,1)
            second=self.create()
            with self.assertRaisesRegex(ValueError,'altro progetto'):self.app.enqueue(second['id'],'same-request')
    def test_cancel_and_restart_preserve_project_and_do_not_invent_completion(self):
        p=self.create()
        with patch.object(self.app.executor,'submit'):job=self.app.enqueue(p['id'],'request')
        cancelled=self.app.cancel_job(job['id']);self.assertEqual(cancelled['status'],'cancelling')
        self.assertTrue((self.app.job_dir(job['id'])/'cancel').is_file())
        reopened=Studio(self.root/'state',self.catalog)
        try:self.assertEqual(reopened.job(job['id'])['status'],'interrupted');self.assertEqual(reopened.project_view(p['id'])['works'],1)
        finally:reopened.executor.shutdown(wait=False,cancel_futures=True)
    def test_media_range_and_head_are_exact(self):
        self.login_local();original=(self.assets/'art.jpg').read_bytes()
        status,headers,data=self.request('/api/templates/monet/cover',headers={'Range':'bytes=10-25'})
        self.assertEqual(status,206);self.assertEqual(data,original[10:26]);self.assertEqual(headers['Content-Range'],f'bytes 10-25/{len(original)}')
        status,headers,data=self.request('/api/templates/monet/cover',method='HEAD');self.assertEqual(status,200);self.assertEqual(data,b'');self.assertEqual(int(headers['Content-Length']),len(original))
        self.assertEqual(self.request('/api/templates/monet/cover',headers={'Range':'bytes=999999-'})[0],416)
    def test_portable_export_includes_recipe_and_original_bytes(self):
        self.login_local();p=self.create();status,_,data=self.request('/api/projects/'+p['id']+'/export');self.assertEqual(status,200)
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            self.assertIsNone(z.testzip());self.assertIn('recipe.json',z.namelist());self.assertEqual(z.read('assets/art.jpg'),(self.assets/'art.jpg').read_bytes());self.assertIn('assets/music.wav',z.namelist())
    def test_path_and_source_role_cannot_be_injected_through_the_api(self):
        self.login_local();self.assertEqual(self.request('/api/projects/../../etc/passwd')[0],404)
        self.assertEqual(self.request('/api/projects',{'template':'../../etc/passwd'},headers={'Origin':self.base})[0],400)

    def test_proxy_origin_login_sets_secure_cookie_and_rejects_other_origins(self):
        self.app.password='fixture';self.app.public_origin='https://studio.example'
        status,headers,_=self.request('/api/login',{'password':'fixture'},headers={'Origin':self.app.public_origin})
        self.assertEqual(status,200);self.assertIn('; Secure',headers['Set-Cookie'])
        self.assertEqual(self.request('/api/login',{'password':'fixture'},headers={'Origin':'https://impostor.example'})[0],403)

    def test_chunked_upload_transport_creates_project_and_rejects_oversized_chunk(self):
        self.login_local()
        # Use an actual session cookie from the response, with a streaming HTTP body.
        _,headers,_=self.request('/');session=headers['Set-Cookie'].split(';',1)[0]
        payload=json.dumps({'template':'monet','title':'A Quiet Room'}).encode()
        conn=http.client.HTTPConnection('127.0.0.1',self.server.server_port)
        conn.request('POST','/api/projects',body=iter([payload[:10],payload[10:]]),headers={'Origin':self.base,'Cookie':session,'Content-Type':'application/json','Transfer-Encoding':'chunked'},encode_chunked=True)
        response=conn.getresponse();self.assertEqual(response.status,201);self.assertEqual(json.loads(response.read())['works'],1);conn.close()
        conn=http.client.HTTPConnection('127.0.0.1',self.server.server_port)
        conn.putrequest('POST','/api/projects');conn.putheader('Origin',self.base);conn.putheader('Cookie',session);conn.putheader('Transfer-Encoding','chunked');conn.endheaders();conn.send(b'20001\r\n')
        response=conn.getresponse();self.assertEqual(response.status,413);response.read();conn.close()

    def test_invalid_range_and_too_short_film_are_blocked_before_render(self):
        self.login_local();self.assertEqual(self.request('/api/templates/monet/cover',headers={'Range':'bytes=-'})[0],416)
        meta={'artist':'Test Artist','title':'A Quiet Room','music':'monet','images':[{'file':'image0','title':'A work','seconds':2,'source':'https://museum.example/art','license':'CC0'}]}
        with self.assertRaisesRegex(ValueError,'7,5 secondi'):self.app.create_upload(meta,{'image0':(self.assets/'art.jpg').read_bytes()})
        self.assertEqual(self.app.overview()['projects'],[])

if __name__=='__main__':unittest.main()
