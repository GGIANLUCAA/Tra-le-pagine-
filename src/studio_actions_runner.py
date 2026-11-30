"""Single manual studio job on a standard public-repository Actions runner.

OIDC exchanges access only to this job. No PAT, provider keys, public releases,
main writes or automatic workflow retries. Reuses the existing renderer/QA.
"""
from __future__ import annotations
import argparse,base64,hashlib,json,os,re,shutil,sys,threading,urllib.error,urllib.parse,urllib.request,zipfile
from pathlib import Path
from PIL import Image
from studio_production_server import Studio,Cancelled
from narrative_variation_v38 import materialize_direction
from artist_portrait_v1 import validate,filehash

ORIGIN='https://artvision-control-preview.600led.workers.dev'
REPO='GGIANLUCAA/Tra-le-pagine-'
BRANCH='refs/heads/feature/artvision-curated-agent-skills-20261112'
KINDS=('video','cover','poster','kit','project','verification')
IDENTITY_FIELDS=('iss','aud','repository','repository_visibility','ref','event_name','actor','workflow_ref','sha','workflow_sha','run_id','run_attempt')

def failure_diagnostic(error,transport):
    def safe(value):
        value=str(value)[:1000]
        value=re.sub(r'(?:github_pat_|gh[pousr]_)[A-Za-z0-9_]+','[REDACTED]',value)
        value=re.sub(r'[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}','[REDACTED]',value)
        return value
    result={'error_type':type(error).__name__,'action':getattr(transport,'last_action',None),'identity_host':getattr(transport,'identity_host',None),'identity_claims':{k:safe(v) for k,v in getattr(transport,'identity_claims',{}).items() if k in IDENTITY_FIELDS}}
    if isinstance(error,urllib.error.HTTPError):
        result['http_status']=error.code
        if error.url.startswith(ORIGIN+'/api/runner/'):
            try:result['server_error']=safe(json.loads(error.read(4096)).get('error',''))
            except (ValueError,TypeError):pass
    return result

class Transport:
    def __init__(self,job):
        if not re.fullmatch('[a-f0-9]{32}',job):raise ValueError('Invalid studio job')
        self.job=job
        self.last_action=None;self.identity_host=None;self.identity_claims={}
    def token(self):
        # This URL and bearer credential are supplied only by GitHub Actions.
        url=os.environ['ACTIONS_ID_TOKEN_REQUEST_URL']
        parsed=urllib.parse.urlsplit(url)
        self.identity_host=parsed.hostname
        if parsed.scheme!='https' or not parsed.hostname or not parsed.hostname.endswith('.actions.githubusercontent.com'):raise ValueError('Invalid Actions identity endpoint')
        req=urllib.request.Request(url+('&' if '?' in url else '?')+'audience='+urllib.parse.quote(ORIGIN+'/studio-production',safe=''),headers={'Authorization':'Bearer '+os.environ['ACTIONS_ID_TOKEN_REQUEST_TOKEN']})
        with urllib.request.urlopen(req,timeout=30) as response:value=json.load(response)['value']
        try:
            payload=value.split('.')[1];claims=json.loads(base64.urlsafe_b64decode(payload+'='*(-len(payload)%4)))
            self.identity_claims={k:claims[k] for k in IDENTITY_FIELDS if k in claims}
        except (ValueError,IndexError,TypeError):self.identity_claims={}
        return value
    def request(self,action,method='GET',data=None,headers=None):
        self.last_action=action
        req=urllib.request.Request(ORIGIN+'/api/runner/'+self.job+'/'+action,data=data,method=method,headers={**(headers or {}),'User-Agent':'ArtVision-Studio-Runner/1.0','Authorization':'Bearer '+self.token()})
        # Never follow redirects carrying a runner identity or output stream.
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self,*args,**kwargs):return None
        return urllib.request.build_opener(NoRedirect()).open(req,timeout=180)
    def json(self,action,data=None):
        with self.request(action,'POST' if data is not None else 'GET',json.dumps(data).encode() if data is not None else None,{'Content-Type':'application/json'}) as response:return json.load(response)
    def download(self,index,destination,expected):
        hasher=hashlib.sha256();size=0
        with self.request('assets/'+str(index)) as response,destination.open('wb') as stream:
            while block:=response.read(131072):
                size+=len(block)
                if size>128*1024*1024:raise ValueError('Source too large')
                hasher.update(block);stream.write(block)
        if hasher.hexdigest()!=expected:raise ValueError('Source hash mismatch')
        return size
    def upload(self,kind,path):
        sha=filehash(path);size=path.stat().st_size
        with path.open('rb') as stream:
            chunks=iter(lambda:stream.read(131072),b'')
            with self.request('files/'+kind,'PUT',chunks,{'Content-Type':'application/octet-stream','Content-Length':str(size),'X-Studio-SHA256':sha}) as response:response.read()
        return {'sha256':sha,'bytes':size}

def prepare_project(claim,folder,download):
    p=claim['project'];recipe=p['recipe'];assets=folder/'assets';assets.mkdir(parents=True)
    if not re.fullmatch('[a-f0-9]{32}',p['id']):raise ValueError('Invalid project')
    seen=set();total=0
    for index,row in enumerate(p['files']):
        name=row['file'];sha=row['sha256']
        if not re.fullmatch(r'[\w .-]{1,180}',name) or name in ('.','..') or name in seen or not re.fullmatch('[a-f0-9]{64}',sha):raise ValueError('Invalid source mapping')
        seen.add(name);total+=download(index,assets/name,sha)
        if total>256*1024*1024:raise ValueError('Project exceeds source budget')
    if recipe.get('editorial_plan'):recipe,_=materialize_direction(recipe)
    validate(recipe,assets)
    if not 225<sum(s['frames'] for s in recipe['shots'])<=2700:raise ValueError('Studio films require more than 7.5 and at most 90 seconds')
    for a in recipe['assets']:
        with Image.open(assets/a['file']) as image:
            if min(image.size)<720 or image.width*image.height>65000000:raise ValueError('Original image dimensions outside studio limits')
            image.verify()
    (folder/'recipe.json').write_text(json.dumps(recipe,ensure_ascii=False,indent=2)+'\n')
    return p,recipe

def run_job(transport,state):
    claim=transport.json('claim',{});jid=claim['job']['id'];pid=claim['project']['id']
    if jid!=transport.job or not re.fullmatch('[a-f0-9]{32}',pid):raise ValueError('Wrong job assignment')
    app=Studio(state,{'templates':[]})
    try:
        p,recipe=prepare_project(claim,app.project_dir(pid),transport.download)
        with app.connect() as db:
            db.execute('INSERT INTO projects VALUES(?,?,?,?,?)',(pid,p['title'],p['artist'],claim['job']['created'],p['template']))
            j=claim['job'];db.execute('INSERT INTO jobs VALUES(?,?,?,?,?,?,?,?,?,?)',(jid,pid,'queued','queue',0,len(recipe['shots']),j['created'],j['updated'],'Ready on isolated runner',jid))
        app.cancel[jid]=threading.Event();original_event=app.event
        def event(job,status,phase,message,completed=None):
            if status=='running':
                current=app.job(job)
                remote=transport.json('event',{'phase':phase,'message':message,'completed':completed if completed is not None else current['completed']})
                if remote['status']=='cancelled':
                    app.cancel[job].set();raise Cancelled()
            original_event(job,status,phase,message,completed)
        app.event=event
        app.produce(jid,pid)
        if app.job(jid)['status']!='completed':
            transport.json('finish',{'failed':True});return False
        output=app.job_dir(jid);portable=output/'project.zip'
        with zipfile.ZipFile(portable,'w',zipfile.ZIP_DEFLATED) as archive:
            archive.write(app.project_dir(pid)/'recipe.json','recipe.json')
            for f in (app.project_dir(pid)/'assets').rglob('*'):
                if f.is_file():archive.write(f,'assets/'+str(f.relative_to(app.project_dir(pid)/'assets')))
        with zipfile.ZipFile(portable) as archive:
            if archive.testzip():raise ValueError('Portable project ZIP failed CRC')
        proof=json.loads((output/'verification.json').read_text());files={}
        for kind in KINDS:
            path=output/('verification.json' if kind=='verification' else 'project.zip' if kind=='project' else 'kit.zip' if kind=='kit' else 'video.mp4' if kind=='video' else kind+'.jpg')
            files[kind]=transport.upload(kind,path)
        return transport.json('finish',{'verification':proof,'files':files})['status']=='completed'
    finally:app.executor.shutdown(wait=True,cancel_futures=True)

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--job',required=True);parser.add_argument('--state',type=Path,default=Path('output/studio-actions-private'));args=parser.parse_args()
    if os.environ.get('GITHUB_REPOSITORY')!=REPO or os.environ.get('GITHUB_REF')!=BRANCH or os.environ.get('GITHUB_EVENT_NAME')!='workflow_dispatch':raise SystemExit('Manual studio runner requires the dedicated project branch')
    transport=Transport(args.job)
    try:ok=run_job(transport,args.state)
    except Exception as error:
        # Do not print HTTP request headers, OIDC tokens, source URLs or PATs.
        print('STUDIO_RUN_DIAGNOSTIC '+json.dumps(failure_diagnostic(error,transport)),flush=True)
        try:transport.json('finish',{'failed':True})
        except Exception:pass
        raise SystemExit('STUDIO_RUN_FAILED: inspect the private renderer files; no delivery approved')
    if not ok:raise SystemExit('STUDIO_RUN_NOT_COMPLETED')
    print('STUDIO_PRIVATE_DELIVERY_VERIFIED_NO_PUBLICATION')

if __name__=='__main__':main()
