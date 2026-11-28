"""Read-only public source intake. No render, upload, social access or paid calls."""
import hashlib,json,subprocess,tempfile,urllib.request
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parent
P=json.loads((ROOT/'pilots/children_of_the_sea.json').read_text())
def fetch(url,path,expected):
    req=urllib.request.Request(url,headers={'User-Agent':'ArtVisionIntelligence/1.0 (public art source verification)'})
    with urllib.request.urlopen(req,timeout=45) as r:
        if not r.geturl().startswith('https://upload.wikimedia.org/'):raise ValueError('unexpected host')
        data=r.read(32*1024*1024+1)
    if len(data)>32*1024*1024 or hashlib.sha1(data).hexdigest()!=expected:raise ValueError('source bytes mismatch')
    path.write_bytes(data)
    return {'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'sha1':expected}
def main():
    report={'work_id':P['work_id'],'status':'ASSET_REVIEW_PENDING','publish':False,'assets':{},'blocked':P['pending']}
    with tempfile.TemporaryDirectory() as td:
        for kind,name in [('art','art.jpg'),('music','music.oga')]:
            a=P[kind];f=Path(td)/name
            try:
                m=fetch(a['download'],f,a['expected_sha1'])
                if kind=='art':
                    with Image.open(f) as im:im.load();m['dimensions']=list(im.size)
                    if m['dimensions']!=a['expected_dimensions']:raise ValueError('source dimensions mismatch')
                else:
                    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(f)],text=True))
                    m['duration']=float(probe['format']['duration'])
                    m['audio_codec']=next(x['codec_name'] for x in probe['streams'] if x['codec_type']=='audio')
                    subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(f),'-f','null','-'],check=True)
                    m['decode']='PASS'
                    m['listening']='NOT_PERFORMED'
                    m['platform_preflight']='PENDING'
                m['status']='BYTES_VERIFIED_NOT_CLEARED';report['assets'][kind]=m
            except Exception as e:
                report['assets'][kind]={'status':'HOLD','reason':str(e)}
    print('PILOT_INTAKE '+json.dumps(report,ensure_ascii=False),flush=True)
    if any(v['status']=='HOLD' for v in report['assets'].values()):raise SystemExit(2)
if __name__=='__main__':main()
