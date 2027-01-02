"""Private production surface for the existing ArtVision Control Center.

Runs the existing offline renderer and delivery packager, never providers or
publishing. Start on loopback; external binding requires STUDIO_ACCESS_PASSWORD.
Project snapshots, jobs and events persist in SQLite and independent folders.
"""
from __future__ import annotations
import argparse,base64,hashlib,hmac,io,json,mimetypes,os,re,secrets,shutil,sqlite3,subprocess,sys,threading,time,uuid,zipfile
from concurrent.futures import ThreadPoolExecutor
from email.parser import BytesParser
from email.policy import default as email_policy
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit,unquote
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import artist_portrait_v1 as renderer
from narrative_variation_v38 import materialize_direction
from artvision_delivery_v55 import pack,filehash

class Cancelled(Exception):pass
def stamp():return time.time()
def identity(value):
    if not re.fullmatch(r'[a-f0-9]{32}',str(value)):raise ValueError('Progetto non valido')
    return value
def short(value,maximum=160):
    if not isinstance(value,str) or not value.strip() or len(value)>maximum:raise ValueError('Completa il testo richiesto')
    return value.strip()

class Studio:
    def __init__(self,state,catalog=None):
        self.state=Path(state).resolve();self.state.mkdir(parents=True,exist_ok=True)
        self.db=self.state/'studio.sqlite3';self.executor=ThreadPoolExecutor(max_workers=1)
        self.lock=threading.Lock();self.preview_lock=threading.BoundedSemaphore(2);self.cancel={};self.sessions={};self.password=os.environ.get('STUDIO_ACCESS_PASSWORD','');self.public_origin=os.environ.get('STUDIO_PUBLIC_ORIGIN','').rstrip('/')
        self.templates={}
        for row in (catalog or json.loads((ROOT/'config/studio_production_v1.json').read_text()))['templates']:
            r=dict(row)
            for k in ('plan','assets','video','cover','kit'):r[k]=(ROOT/r[k]).resolve()
            self.templates[r['id']]=r
        with self.connect() as db:
            db.executescript('CREATE TABLE IF NOT EXISTS projects(id TEXT PRIMARY KEY,title TEXT,artist TEXT,created REAL,template TEXT); CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY,project TEXT,status TEXT,phase TEXT,completed INTEGER,total INTEGER,created REAL,updated REAL,message TEXT,nonce TEXT UNIQUE); CREATE TABLE IF NOT EXISTS events(job TEXT,time REAL,phase TEXT,message TEXT);')
            db.execute("UPDATE jobs SET status='interrupted',message='La sessione è stata interrotta. Puoi riprendere il montaggio.',updated=? WHERE status IN ('queued','running','cancelling')",(stamp(),))
    def connect(self):
        db=sqlite3.connect(self.db,timeout=20);db.row_factory=sqlite3.Row;return db
    def project_dir(self,pid):return self.state/'projects'/identity(pid)
    def job_dir(self,jid):return self.state/'jobs'/identity(jid)
    def project(self,pid):
        with self.connect() as db:r=db.execute('SELECT * FROM projects WHERE id=?',(identity(pid),)).fetchone()
        if not r:raise FileNotFoundError('Progetto non trovato')
        path=self.project_dir(pid);plan=json.loads((path/'recipe.json').read_text())
        return dict(r),plan,path
    def event(self,jid,status,phase,message,completed=None):
        with self.connect() as db:
            db.execute('UPDATE jobs SET status=?,phase=?,message=?,updated=?,completed=COALESCE(?,completed) WHERE id=?',(status,phase,message,stamp(),completed,jid))
            db.execute('INSERT INTO events VALUES(?,?,?,?)',(jid,stamp(),phase,message))
    def job(self,jid):
        with self.connect() as db:
            row=db.execute('SELECT * FROM jobs WHERE id=?',(identity(jid),)).fetchone()
            if not row:raise FileNotFoundError('Produzione non trovata')
            obj=dict(row);obj['events']=[dict(x) for x in db.execute('SELECT time,phase,message FROM events WHERE job=? ORDER BY time',(jid,))]
        if obj['status']=='completed':obj['files']={k:f'/api/jobs/{jid}/files/{k}' for k in ('video','cover','kit','poster') if self.output_file(jid,k).is_file()}
        return obj
    def output_file(self,jid,key):
        names={'video':'video.mp4','cover':'cover.jpg','kit':'kit.zip','poster':'poster.jpg','silent':'silent.mp4'}
        if key not in names:raise FileNotFoundError('File non trovato')
        return self.job_dir(jid)/names[key]
    def template_list(self):
        rows=[]
        for r in self.templates.values():
            available=r['plan'].is_file() and r['assets'].is_dir()
            p=json.loads(r['plan'].read_text()) if available else {}
            available=available and all((r['assets']/a['file']).is_file() for a in p.get('assets',[])) and (r['assets']/p.get('music',{}).get('file','')).is_file()
            hero=next((a for a in p.get('assets',[]) if a['id']==r.get('hero_asset')), {})
            rows.append(dict(id=r['id'],name=r['name'],subtitle=r['subtitle'],available=available,works=len(p.get('assets',[])),seconds=sum(s['frames'] for s in p.get('shots',[]))/30,cover=f'/api/templates/{r["id"]}/cover',hero=f'/api/templates/{r["id"]}/hero',hero_title=hero.get('title',''),hero_date=hero.get('date','')))
        return rows
    def snapshot(self,pid,plan,assets):
        folder=self.project_dir(pid);folder.mkdir(parents=True)
        files=folder/'assets';files.mkdir()
        # Resolve through the existing hash/rights validator before copying.
        renderer.validate(plan,assets)
        entries=plan['assets']+[plan['music']]+([plan['typography']] if plan.get('typography') else [])
        for e in entries:
            source=renderer.local_asset(assets,e,licenses=('OFL-1.1',) if e.get('license')=='OFL-1.1' else ('CC0','PDM','PUBLIC DOMAIN','CC BY 4.0'))
            target=files/e['file'];target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,target)
        (folder/'recipe.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n')
    def create(self,body):
        tid=body.get('template');r=self.templates.get(tid)
        if not r:raise ValueError('Scegli un percorso disponibile')
        plan=json.loads(r['plan'].read_text());pid=uuid.uuid4().hex
        title=short(body.get('title') or r['subtitle'],100)
        # Artist identity and sources stay bound to the selected work; project title is editable.
        book=dict(title=title,artist=plan['artist']);plan['safe_bookend']=book
        options=plan.get('editorial_plan',{}).get('narrative_design',{}).get('visual_options')
        shots=[o['shot'] for o in options] if options else plan['shots']
        for index in (0,len(shots)-1):
            shot=shots[index];shot.update(text_style='none',caption='',subtitle='')
            shot['safe_title']=dict(book,start_s=0 if index==0 else max(0,shot['frames']/30-4.5))
        if options:
            plan,_=materialize_direction(plan)
        plan['id']='studio_'+pid[:16]
        self.snapshot(pid,plan,r['assets'])
        with self.connect() as db:db.execute('INSERT INTO projects VALUES(?,?,?,?,?)',(pid,title,plan['artist'],stamp(),tid))
        return self.project_view(pid)
    def create_upload(self,meta,files):
        artist=short(meta.get('artist'),100);title=short(meta.get('title'),100)
        rows=meta.get('images');music_id=meta.get('music','monet');music_template=self.templates.get(music_id)
        if not isinstance(rows,list) or not 1<=len(rows)<=24 or not music_template:raise ValueError('Scegli da 1 a 24 immagini e una musica disponibile')
        pid=uuid.uuid4().hex;staging=self.state/'uploads'/pid;staging.mkdir(parents=True)
        assets=[];shots=[];beats=[];options=[]
        total=0
        for i,row in enumerate(rows):
            key=short(row.get('file'),120)
            if key not in files:raise ValueError('Immagine non ricevuta')
            content=files[key]
            with Image.open(io.BytesIO(content)) as image:
                image.verify()
            with Image.open(io.BytesIO(content)) as image:
                if min(image.size)<720 or image.width*image.height>65000000:raise ValueError('Usa immagini originali di almeno 720 pixel per lato, entro 65 megapixel')
                ext='png' if image.format=='PNG' else 'jpg'
                if image.format not in ('PNG','JPEG'):raise ValueError('Usa immagini JPG o PNG')
            name=f'work_{i:02d}.{ext}';(staging/name).write_bytes(content)
            license=row.get('license');url=short(row.get('source'),1500)
            if license not in ('CC0','PUBLIC DOMAIN','CC BY 4.0') or not url.startswith('https://'):raise ValueError('Indica fonte HTTPS e licenza di ogni immagine')
            seconds=row.get('seconds',4)
            if type(seconds) not in (int,float) or not 2<=seconds<=20:raise ValueError('Durata immagine: da 2 a 20 secondi')
            frames=round(seconds*30);total+=frames
            aid=f'work_{i:02d}';name_work=short(row.get('title'),150);purpose=short(row.get('purpose') or 'Mostrare '+name_work,400)
            assets.append(dict(id=aid,file=name,sha256=filehash(staging/name),creator=artist,role='artwork',title=name_work,source_url=url,license=license,source_review='declared_by_user'))
            shot=dict(asset_id=aid,frames=frames,crop=[0,0,1,1],purpose=purpose,layout='whole_artwork',text_style='none',caption='')
            if i in (0,len(rows)-1):shot['safe_title']=dict(title=title,artist=artist,start_s=0)
            bid=aid
            beats.append(dict(id=bid,roles=(['opening'] if i==0 else [])+(['ending'] if i==len(rows)-1 else []),meaning=purpose,emotion=short(meta.get('direction') or 'Osservazione attenta delle opere',600),transition_reason=purpose,visual_needs=[bid]))
            options.append(dict(id=aid,beat_id=bid,covers=[bid],visible_evidence=name_work,selection_reason=purpose,priority='essential',shot=shot))
        if not 225<total<=2700:raise ValueError('Il film deve durare più di 7,5 secondi e non oltre 90. Modifica i tempi delle immagini.')
        music_plan=json.loads(music_template['plan'].read_text())['music'];music=dict(music_plan);music['file']='music.mp3';music['excerpt_start_s']=0;music['fade_in_s']=.4;music['fade_out_s']=1
        shutil.copy2(music_template['assets']/music_plan['file'],staging/'music.mp3');music['sha256']=filehash(staging/'music.mp3')
        intent=dict(viewer_promise=title,opening=options[0]['selection_reason'],development=short(meta.get('direction') or 'Seguire le opere nell’ordine scelto',600),ending=options[-1]['selection_reason'],style='Opera intera, composizione stabile, regia e tempi scelti dall’utente')
        raw=dict(schema='artist-portrait-v1',format='artist_portrait',id='studio_'+pid[:16],artist=artist,narrated=False,assets=assets,music=music,safe_bookend=dict(title=title,artist=artist),editorial_plan=dict(narrative_design=dict(direction_mode='adaptive-v1',audio_mode='music',emotional_intent=intent,story_beats=beats,visual_options=options,image_count_reason='Tutte le opere selezionate dall’utente',pace_reason='Tempi definiti nel progetto dall’utente; nessuna durata virale prevista')))
        plan,_=materialize_direction(raw);self.snapshot(pid,plan,staging)
        with self.connect() as db:db.execute('INSERT INTO projects VALUES(?,?,?,?,?)',(pid,title,artist,stamp(),'upload'))
        return self.project_view(pid)
    def project_view(self,pid):
        record,plan,folder=self.project(pid);cursor=0;rows=[]
        works={a['id']:a for a in plan['assets']}
        for i,s in enumerate(plan['shots']):
            seconds=s['frames']/30;rows.append(dict(index=i,title=works[s['asset_id']].get('title',s['asset_id']),purpose=s['purpose'],start=cursor,seconds=seconds,image=f'/api/projects/{pid}/shots/{i}',movement='Panoramica' if s.get('pan') else 'Ritorno al quadro intero' if s.get('layout')=='reveal_full' else 'Piano curato'))
            cursor+=seconds
        return dict(**record,seconds=round(cursor,2),works=len(plan['assets']),shots=rows,source_review='declared_by_user' if record['template']=='upload' else 'documented_sources',export=f'/api/projects/{pid}/export')
    def shot_file(self,pid,index):
        record,plan,folder=self.project(pid)
        if not 0<=index<len(plan['shots']):raise FileNotFoundError('Inquadratura non trovata')
        dest=folder/f'preview_{index}.jpg'
        if not dest.is_file():
            with self.preview_lock:
                shot=plan['shots'][index];asset=next(a for a in plan['assets'] if a['id']==shot['asset_id']);im=renderer.plate(folder/'assets'/asset['file'],shot)
                if shot.get('pan'):
                    x=round((im.width-1440)*shot['pan']['start']);im=im.crop((x,0,x+1440,2560))
                im.thumbnail((540,960));tmp=folder/f'.preview-{uuid.uuid4().hex}.jpg';im.save(tmp,quality=88);os.replace(tmp,dest)
        return dest
    def enqueue(self,pid,nonce):
        nonce=short(nonce,100);record,plan,_=self.project(pid)
        if not shutil.which('ffmpeg'):raise ValueError('Il motore di montaggio non è disponibile')
        with self.lock,self.connect() as db:
            existing=db.execute('SELECT id,project FROM jobs WHERE nonce=?',(nonce,)).fetchone()
            if existing:
                if existing['project']!=pid:raise ValueError('Questa richiesta appartiene a un altro progetto')
                return self.job(existing['id'])
            running=db.execute("SELECT id FROM jobs WHERE project=? AND status IN ('queued','running','cancelling')",(pid,)).fetchone()
            if running:return self.job(running['id'])
            jid=uuid.uuid4().hex;now=stamp();db.execute('INSERT INTO jobs VALUES(?,?,?,?,?,?,?,?,?,?)',(jid,pid,'queued','queue',0,len(plan['shots']),now,now,'In coda per il montaggio',nonce))
        self.cancel[jid]=threading.Event();self.executor.submit(self.produce,jid,pid)
        return self.job(jid)
    def cancel_job(self,jid):
        job=self.job(jid)
        if job['status'] not in ('queued','running','cancelling'):return job
        self.cancel.setdefault(jid,threading.Event()).set();self.job_dir(jid).mkdir(parents=True,exist_ok=True);(self.job_dir(jid)/'cancel').touch();self.event(jid,'cancelling',job['phase'],'Annullamento richiesto; il passaggio attivo viene terminato in sicurezza')
        return self.job(jid)
    def produce(self,jid,pid):
        folder=self.job_dir(jid);folder.mkdir(parents=True);record,plan,project=self.project(pid)
        try:
            self.event(jid,'running','prepare','Verifica di integrità delle immagini e presenza dei dati sulle fonti')
            process=subprocess.Popen([sys.executable,str(Path(__file__).resolve()),'--render-job',str(folder),'--project-dir',str(project)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
            for line in process.stdout:
                progress=json.loads(line)
                if 'completed' in progress:
                    n=progress['completed'];self.event(jid,'running','render',f'Inquadratura {n} di {len(plan["shots"])} completata',n)
            _,error=process.communicate(timeout=600)
            (folder/'renderer.log').write_text(error)
            if self.cancel[jid].is_set():raise Cancelled()
            if process.returncode:raise RuntimeError('Il motore non ha completato il montaggio. Controlla le immagini o accorcia il titolo.')
            rendered=json.loads((folder/'render'/'render.json').read_text())
            if self.cancel[jid].is_set():raise Cancelled()
            self.event(jid,'running','verify','Verifica completa del video e preparazione dei file')
            rights=folder/'sources.txt';rights.write_text('Fonti dichiarate nella ricetta; nessuna licenza dedotta dal rendering.\n'+json.dumps(plan['assets']+[plan['music']],ensure_ascii=False,indent=2))
            posts={}
            for platform in ('facebook','instagram','tiktok','youtube'):
                f=folder/(platform+'.txt');f.write_text(record['title']+' — '+plan['artist']+'\nPercorso visivo fra '+str(len(plan['assets']))+' opere. Bozza per '+platform+'.\nMusica: '+plan['music'].get('title','')+' — '+plan['music']['creator']+'; '+plan['music']['license']+'; '+plan['music']['source_url']+'\nFonti complete e licenze nel dossier.');posts[platform]=f
            report=pack(folder/'render'/rendered['video'],folder/'render'/(plan['id']+'_cover.jpg'),posts,rights,project/'recipe.json',folder/'delivery')
            if self.cancel[jid].is_set():raise Cancelled()
            for kind,source in {'video':folder/'delivery'/report['local_files']['mp4'],'cover':folder/'delivery'/report['local_files']['cover'],'kit':folder/'delivery'/report['local_files']['zip']}.items():shutil.copy2(source,self.output_file(jid,kind))
            poster=folder/'render'/(plan['id']+'_poster_4x5.jpg')
            if poster.is_file():shutil.copy2(poster,self.output_file(jid,'poster'))
            (folder/'verification.json').write_text(json.dumps(dict(sha256=filehash(self.output_file(jid,'video')),full_decode=True,zip_crc=True,artistic_approval=False,published=False,paid_api_calls=0,source_review='declared_by_user' if record['template']=='upload' else 'documented_sources'),indent=2))
            self.event(jid,'completed','complete','Video e ZIP verificati. I file sono pronti per la visione.',len(plan['shots']))
        except Cancelled:self.event(jid,'cancelled','cancelled','Montaggio annullato. Il progetto e gli originali sono conservati.')
        except Exception as error:
            (folder/'error.txt').write_text(str(error))
            self.event(jid,'failed','failed','Montaggio interrotto: '+str(error)[:250])
        finally:pass
    def overview(self):
        with self.connect() as db:
            projects=[dict(x) for x in db.execute('SELECT * FROM projects ORDER BY created DESC')]
            jobs=[dict(x) for x in db.execute('SELECT jobs.*,projects.title,projects.artist FROM jobs JOIN projects ON projects.id=jobs.project ORDER BY jobs.created DESC')]
        library=[dict(id='template-'+r['id'],title=r['name'],subtitle=r['subtitle'],video=f'/api/templates/{r["id"]}/video',cover=f'/api/templates/{r["id"]}/cover',kit=f'/api/templates/{r["id"]}/kit',kind='archive') for r in self.templates.values() if r['video'].is_file()]
        for j in jobs:
            if j['status']=='completed':library.insert(0,dict(id=j['id'],title=j['title'],subtitle=j['artist'],video=f'/api/jobs/{j["id"]}/files/video',cover=f'/api/jobs/{j["id"]}/files/cover',kit=f'/api/jobs/{j["id"]}/files/kit',kind='production'))
        return dict(projects=projects,jobs=jobs,library=library,templates=self.template_list(),engine_ready=bool(shutil.which('ffmpeg') and shutil.which('ffprobe')),paid_api_calls=0)

class Handler(BaseHTTPRequestHandler):
    server_version='ArtVisionStudio/1'
    @property
    def studio(self):return self.server.studio
    def log_message(self,*args):pass
    def json(self,value,status=200):
        data=json.dumps(value,ensure_ascii=False).encode();self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-store');self.end_headers()
        if self.command!='HEAD':self.wfile.write(data)
    def authorized(self):
        try:cookie=SimpleCookie(self.headers.get('Cookie',''));token=cookie.get('studio_session');return bool(token and self.studio.sessions.get(token.value,0)>stamp())
        except Exception:return False
    def session(self):
        token=secrets.token_urlsafe(32);self.studio.sessions[token]=stamp()+86400
        secure='; Secure' if self.studio.public_origin.startswith('https://') else ''
        self.send_header('Set-Cookie',f'studio_session={token}; HttpOnly; SameSite=Strict; Path=/; Max-Age=86400{secure}')
    def file(self,path,download=False):
        if not path.is_file():raise FileNotFoundError('File non disponibile')
        size=path.stat().st_size;start=0;end=size-1;status=200;requested=self.headers.get('Range')
        if requested:
            m=re.fullmatch(r'bytes=(\d*)-(\d*)',requested)
            if not m or not (m[1] or m[2]):return self.json({'error':'Intervallo non valido'},416)
            if m[1]:start=int(m[1]);end=min(int(m[2]) if m[2] else end,end)
            elif m[2]:start=max(0,size-int(m[2]))
            if start>end or start>=size:
                self.send_response(416);self.send_header('Content-Range',f'bytes */{size}');self.end_headers();return
            status=206
        self.send_response(status);self.send_header('Content-Type',mimetypes.guess_type(path.name)[0] or 'application/octet-stream');self.send_header('Content-Length',str(end-start+1));self.send_header('Accept-Ranges','bytes');self.send_header('Cache-Control','private, no-store');self.send_header('X-Content-Type-Options','nosniff')
        if status==206:self.send_header('Content-Range',f'bytes {start}-{end}/{size}')
        if download:self.send_header('Content-Disposition','attachment; filename="'+path.name+'"')
        self.end_headers()
        if self.command!='HEAD':
            with path.open('rb') as stream:
                stream.seek(start);remaining=end-start+1
                while remaining:
                    data=stream.read(min(131072,remaining))
                    if not data:break
                    self.wfile.write(data);remaining-=len(data)
    def do_HEAD(self):self.do_GET()
    def do_GET(self):
        path=urlsplit(self.path).path
        try:
            if path=='/api/session':return self.json(dict(authenticated=self.authorized(),password_required=bool(self.studio.password)))
            if path in ('/','/studio','/studio/'):
                data=(ROOT/'site/production-studio.html').read_bytes();self.send_response(200)
                if not self.studio.password:self.session()
                self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Length',str(len(data)));self.end_headers()
                if self.command!='HEAD':self.wfile.write(data)
                return
            static={'/studio.css':'production-studio.css','/studio.js':'production-studio.js'}
            if path in static:return self.file(ROOT/'site'/static[path])
            if path=='/control-center':
                self.send_response(302);self.send_header('Location','https://artvision-control-preview.600led.workers.dev/');self.end_headers();return
            if not self.authorized():return self.json({'error':'Accedi al tuo studio per continuare'},401)
            if path=='/api/studio':return self.json(self.studio.overview())
            m=re.fullmatch(r'/api/templates/([a-z]+)/([^/]+)',path)
            if m:
                row=self.studio.templates.get(m[1]);kind=m[2]
                if not row:raise FileNotFoundError('Percorso non trovato')
                if kind=='hero':
                    p=json.loads(row['plan'].read_text());a=next(a for a in p['assets'] if a['id']==row['hero_asset']);return self.file(row['assets']/a['file'])
                if kind not in ('cover','video','kit'):raise FileNotFoundError('File non trovato')
                return self.file(row[kind],kind=='kit')
            m=re.fullmatch(r'/api/projects/([a-f0-9]{32})(?:/(shots)/(\d+)|/(export))?',path)
            if m:
                if m[2]:return self.file(self.studio.shot_file(m[1],int(m[3])))
                if m[4]:
                    _,_,folder=self.studio.project(m[1]);archive=folder/'project.zip'
                    with self.studio.lock:
                        if not archive.exists():
                            tmp=folder/'project.zip.tmp'
                            with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as z:
                                z.write(folder/'recipe.json','recipe.json')
                                for f in (folder/'assets').rglob('*'):
                                    if f.is_file():z.write(f,'assets/'+str(f.relative_to(folder/'assets')))
                            os.replace(tmp,archive)
                    return self.file(archive,True)
                return self.json(self.studio.project_view(m[1]))
            m=re.fullmatch(r'/api/jobs/([a-f0-9]{32})(?:/files/(video|cover|kit|poster))?',path)
            if m:
                job=self.studio.job(m[1])
                if m[2]:
                    if job['status']!='completed':raise FileNotFoundError('Il file non è ancora pronto')
                    return self.file(self.studio.output_file(m[1],m[2]),m[2] in ('kit','poster'))
                return self.json(job)
            return self.json({'error':'Pagina non trovata'},404)
        except (ValueError,KeyError) as e:return self.json({'error':str(e)},400)
        except FileNotFoundError as e:return self.json({'error':str(e)},404)
        except (BrokenPipeError,ConnectionResetError):return
        except Exception:return self.json({'error':'Operazione non riuscita. Il progetto resta conservato.'},500)
    def do_POST(self):
        path=urlsplit(self.path).path
        origin=self.headers.get('Origin','');host=self.headers.get('Host','')
        allowed=('http://'+host,'https://'+host)+((self.studio.public_origin,) if self.studio.public_origin else ())
        if origin not in allowed:return self.json({'error':'Origine della richiesta non valida'},403)
        try:
            if path!='/api/login' and not self.authorized():return self.json({'error':'Accedi al tuo studio'},401)
            limit=256*1024*1024 if path=='/api/projects/upload' else 131072
            self.connection.settimeout(45)
            if self.headers.get('Transfer-Encoding','').lower()=='chunked':
                chunks=[];total=0
                while True:
                    line=self.rfile.readline(80).strip().split(b';',1)[0]
                    if not re.fullmatch(b'[0-9a-fA-F]{1,8}',line):raise ValueError('Trasferimento non valido')
                    size=int(line,16)
                    if size==0:
                        if self.rfile.readline(4096) not in (b'\r\n',b'\n'):raise ValueError('Chiusura trasferimento non valida')
                        break
                    total+=size
                    if total>limit:return self.json({'error':'File troppo grande'},413)
                    chunk=self.rfile.read(size)
                    if len(chunk)!=size or self.rfile.read(2)!=b'\r\n':raise ValueError('Trasferimento incompleto')
                    chunks.append(chunk)
                body=b''.join(chunks)
                if not body:raise ValueError('Richiesta vuota')
            else:
                size=int(self.headers.get('Content-Length','0'))
                if not 0<size<=limit:return self.json({'error':'File troppo grande o richiesta vuota'},413)
                body=self.rfile.read(size)
                if len(body)!=size:raise ValueError('Trasferimento incompleto')
            if path=='/api/login':
                data=json.loads(body)
                if not self.studio.password or not hmac.compare_digest(str(data.get('password','')),self.studio.password):return self.json({'error':'Accesso non riuscito'},401)
                self.send_response(200);self.session();self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(b'{"ok":true}');return
            if not self.authorized():return self.json({'error':'Accedi al tuo studio'},401)
            if path=='/api/projects/upload':
                message=BytesParser(policy=email_policy).parsebytes(('Content-Type: '+self.headers.get('Content-Type','')+'\r\nMIME-Version: 1.0\r\n\r\n').encode()+body)
                files={};meta=None
                for part in message.iter_parts():
                    name=part.get_param('name',header='content-disposition');value=part.get_payload(decode=True)
                    if name=='metadata':meta=json.loads(value)
                    elif part.get_filename():files[name]=value
                if not meta:raise ValueError('Dati del progetto mancanti')
                return self.json(self.studio.create_upload(meta,files),201)
            data=json.loads(body)
            if path=='/api/projects':return self.json(self.studio.create(data),201)
            m=re.fullmatch(r'/api/projects/([a-f0-9]{32})/render',path)
            if m:return self.json(self.studio.enqueue(m[1],data.get('request_id')),202)
            m=re.fullmatch(r'/api/jobs/([a-f0-9]{32})/cancel',path)
            if m:return self.json(self.studio.cancel_job(m[1]))
            return self.json({'error':'Operazione non disponibile'},404)
        except (ValueError,KeyError,FileNotFoundError,TypeError) as e:return self.json({'error':str(e)},400)
        except Exception:return self.json({'error':'Operazione non riuscita. Nessun file originale è stato modificato.'},500)

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--host',default='127.0.0.1');parser.add_argument('--port',type=int,default=8765);parser.add_argument('--state',type=Path,default=ROOT.parent/'studio-production-data');parser.add_argument('--catalog',type=Path);parser.add_argument('--render-job',type=Path);parser.add_argument('--project-dir',type=Path);args=parser.parse_args()
    if args.render_job:
        original=renderer.run
        def isolated_run(command):
            if (args.render_job/'cancel').exists():raise Cancelled()
            result=original(command)
            match=re.fullmatch(r'clip(\d+)\.mp4',Path(command[-1]).name)
            if match:print(json.dumps({'completed':int(match[1])+1}),flush=True)
            return result
        renderer.run=isolated_run
        renderer.render(json.loads((args.project_dir/'recipe.json').read_text()),args.project_dir/'assets',args.render_job/'render')
        return
    if args.host not in ('127.0.0.1','localhost') and not os.environ.get('STUDIO_ACCESS_PASSWORD'):raise SystemExit('Imposta STUDIO_ACCESS_PASSWORD prima di esporre il servizio in rete')
    server=ThreadingHTTPServer((args.host,args.port),Handler);server.studio=Studio(args.state,json.loads(args.catalog.read_text()) if args.catalog else None)
    print(f'ArtVision Studio: http://{args.host}:{args.port}',flush=True)
    try:server.serve_forever()
    finally:server.studio.executor.shutdown(wait=False,cancel_futures=True);server.server_close()
if __name__=='__main__':main()
