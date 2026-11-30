import os,sys,json,hashlib,base64,subprocess,math,unicodedata,bisect,zipfile
from pathlib import Path
import requests,cv2,numpy as np
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path.cwd()))
sys.path.insert(0,str(Path.cwd()/'tools'))
from scripts.artvision_master_registry_v1 import build,SITE,norm
from scripts.artvision_new_work_guard_v3 import decision
from tools.meta_reels_editorial_v3 import check
from tools.meta_reels_worker_v3 import digest
from tools.artvision_title_safe_v1 import layer,cover
from tools.meta_reels_live_quality_v3 import analyze_media
ROOT=Path.cwd()
OUT=ROOT/'output/cordelia-private-v1'
OUT.mkdir(parents=True,exist_ok=True)
VOICE=OUT/'voice';VOICE.mkdir(exist_ok=True)
MEDIA=OUT/'media';MEDIA.mkdir(exist_ok=True)
SOURCE=ROOT/'source-preflight/2013.261.jpg'
AUDIO=ROOT/'audio-review/07-original.mp3'
TITLE='Cordelia Parting from her Sisters'
ARTIST='Ford Madox Brown'
ID='ford-madox-brown-cordelia-parting-from-her-sisters-1854'
WORKFLOW_VOICE='ARTVISION_CORDELIA_2013_261_ONE_VOICE_V1'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,obj):Path(p).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
def run(args):return subprocess.check_output(args,stderr=subprocess.STDOUT)
def duration(p):return float(run(['ffprobe','-v','error','-show_entries','format=duration','-of','default=nw=1:nk=1',str(p)]))
def get_json(url,headers=None):
    r=requests.get(url,headers=headers,timeout=40);r.raise_for_status();return r.json()
def normalize(s):return ''.join(c for c in unicodedata.normalize('NFKD',s.lower()) if c.isalnum())
PAIRS=[
("Dire la verità può costare tutto.","Telling the truth can cost everything."),
("Cordelia è la figlia più giovane di re Lear.","Cordelia is King Lear's youngest daughter."),
("Il padre chiede alle figlie di dichiarargli quanto lo amano.","Their father asks his daughters to declare how much they love him."),
("Le due maggiori gli offrono le parole che desidera sentire.","The two eldest tell him what he wants to hear."),
("Lei, invece, rifiuta di fingere.","She refuses to pretend."),
("Non perché non ami suo padre, ma perché non vuole trasformare l'affetto in una prova di obbedienza.","Not because she does not love him, but because love is not a test of obedience."),
("Il re interpreta il rifiuto come un'offesa e la disereda.","The king takes her refusal as an insult and disinherits her."),
("Ford Madox Brown sceglie il momento del distacco.","Ford Madox Brown chooses the moment of separation."),
("Il mantello rosso contrasta con la veste chiara della figura che indica l'uscita.","The red cloak contrasts with the light gown of the figure pointing towards the exit."),
("I gesti sembrano dividere la stanza in due.","The gestures seem to split the room in two."),
("Al centro, una porta lascia entrare la luce di un altro paesaggio.","At the centre, an open door lets in the light of another landscape."),
("È un piccolo bozzetto del milleottocentocinquantaquattro, per un progetto che non fu realizzato.","This small sketch from 1854 was made for an unrealised project."),
("Eppure il pittore rende visibile il prezzo di una scelta.","Yet the painter makes the cost of a choice visible."),
("Per Cordelia, essere sincera significa perdere il proprio posto in famiglia.","For Cordelia, being honest means losing her place in the family.")
]
TEXT=' '.join(x[0] for x in PAIRS)
def preflight():
    q=json.loads((ROOT/'queue/artvision_social_new_batch_20261130_1542_preflight_checkpoint.json').read_text())
    w=next(w for w in q['works'] if w['object_id']=='2013.261')
    assert w['owner_subject_feedback']=='APPROVED_SUBJECT_ONLY'
    assert w['status']=='SOURCE_VERIFIED_SCRIPT_PREPARED_VOICE_AND_RENDER_PENDING'
    site=get_json(SITE+'/api/catalog',{'User-Agent':'ArtVision-Inventory-V1'})
    assert isinstance(site.get('items'),list) and site['items']
    reg=build(ROOT,site,'live_api','2026-11-30')
    assert decision(reg,ID,TITLE,ARTIST)=='NO_PRIOR_MATCH_IN_CHECKED_SOURCES'
    assert not any(any(a in norm(str(x)) for a in ('cordelia','goneril','2013 261')) for x in site['items'])
    assert SOURCE.is_file() and sha(SOURCE)==w['source_preflight']['sha256']
    with Image.open(SOURCE) as im:assert im.size==(3400,2469)
    assert AUDIO.is_file() and sha(AUDIO)==w['music_candidate']['sha256']
    track=next(t for t in json.loads((ROOT/'audio-review/report.json').read_text())['tracks'] if t['id']==7)
    assert track['sha256']==sha(AUDIO) and track['license_url']=='https://creativecommons.org/licenses/by/4.0/' and not track.get('errors')
    b=json.loads((ROOT/'research/visionevideo-apify-historical-evidence-20261127.json').read_text())
    choices={
    'opening':('Immediate truthful statement and the contrasting painted gesture','The opening gives a human dilemma before the title appears'),
    'subject':('Cordelia and the cost of refusing false declarations','A documented Shakespeare story provides a clear narrative'),
    'progression':('Dilemma then king and sisters then central doorway then resolution','Every new detail explains the story rather than a decorative pan'),
    'camera':('Move between the actual figures and doorway with gentle controlled pans','Maintain original composition and avoid synthetic figures or movement'),
    'rhythm':('Five narrative beats timed from the actual voice alignment','Match visual change to the meaning of the spoken words'),
    'voice':('One approved Italian Marco Romeo reading with natural pacing','Preserve recognizable critic identity and avoid expensive repeated synthesis'),
    'music':('Private review of the exact archived Simple Ballad recording','Licensed candidate under the narrator; actual listening and platform checks pending'),
    'text':('Safe original title and artist at the beginning and end','Preserve legibility without covering expressive faces'),
    'subtitles':('Italian and English separate sentence cues from real timestamps','Avoid baked duplicate subtitles and enable native language selection'),
    'cover':('Original painting and safe gold ivory typography','Consistent mobile cover and accurate artwork attribution'),
    'caption':('Truth and the price of Cordelia refusing to flatter Lear','Give concrete context and credit source and recorded music'),
    'hashtags':('Four precise artist work subject and channel tags','Avoid unrelated or excessive hashtags'),
    'ending':('Slow return to full authentic painting after spoken conclusion','Leave a brief musical space to reflect on the cost of sincerity')}
    plan=dict(schema=1,stage='plan',format='critico',work_id=ID,version='v1',benchmark_digest=digest(b),benchmark_claim='HISTORICAL_HYPOTHESIS_ONLY',audience='Art and literature viewers interested in recognizable human dilemmas',promise='Understand why sincerity becomes a disaster for Cordelia',payoff='The original painting gives the story a visual form through gestures and division',subject_choice='Unusual authentic artwork and a recognizable dramatic narrative with owner approval',alternatives=[dict(work='Antiochus and Stratonice',why_not='Already rendered in this batch as a separate Cinema candidate')],benchmark_application='Test subject specific narrated storytelling in the historical 61 to 90 second duration range without forcing length',benchmark_limit='Historical cumulative competitor counters cannot establish causal retention or guarantee reach',asset_class='planned',dimensions={k:dict(choice=a,reason=c,status='planned') for k,(a,c) in choices.items()})
    assert check(plan,b)['decision']=='REVIEW_DOCUMENTED'
    save(OUT/'EDITORIAL_PLAN.json',plan)
    save(OUT/'SOURCE_PROOF.json',dict(artwork=w['source_preflight'],music=track,source_url=w['official_object'],release='HOLD'))
    print('CORDELIA_SOURCE_EDITORIAL_DUPLICATE_PASS',flush=True)
def voice():
    preflight()
    key=os.environ.get('ELEVENLABS_API_KEY','')
    vid=os.environ.get('OWNER_MARCO_VOICE_ID','')
    assert key and vid=='tkjyl8Joo8r3RALgNJDV','HOLD_VOICE_ID'
    assert os.environ.get('GITHUB_RUN_ATTEMPT')=='1'
    h={'Authorization':'Bearer '+os.environ['GH_TOKEN'],'Accept':'application/vnd.github+json'}
    prior=get_json('https://api.github.com/repos/'+os.environ['GITHUB_REPOSITORY']+'/actions/artifacts?name='+WORKFLOW_VOICE+'&per_page=100',h)
    assert not prior['artifacts'],'HOLD_PREVIOUS_VOICE_ARTIFACT'
    head={'xi-api-key':key,'Accept':'application/json'}
    quota=get_json('https://api.elevenlabs.io/v1/user/subscription',head)
    remaining=int(quota['character_limit'])-int(quota['character_count'])
    assert remaining>=3*len(TEXT),'HOLD_INCLUDED_CREDIT'
    models=get_json('https://api.elevenlabs.io/v1/models',head)
    assert any(m['model_id']=='eleven_v4' and m.get('can_do_text_to_speech') for m in models),'HOLD_V4_MODEL'
    save(VOICE/'ATTEMPT_LOCK.json',dict(status='ONE_POST_ATTEMPT_NO_RETRY',included_remaining=remaining,characters=len(TEXT),run=os.environ['GITHUB_RUN_ID']))
    (VOICE/'SCRIPT_IT.txt').write_text(TEXT)
    save(VOICE/'CUES.json',PAIRS)
    print('ONE_POST_NO_RETRY',flush=True)
    r=requests.post('https://api.elevenlabs.io/v1/text-to-speech/'+vid+'/with-timestamps?output_format=mp3_44100_128',headers=head,json=dict(text=TEXT,model_id='eleven_v4',language_code='it',voice_settings=dict(stability=.5,similarity_boost=.75)),timeout=180)
    if not r.ok:raise RuntimeError('TTS_HTTP_'+str(r.status_code)+'_NO_RETRY')
    j=r.json()
    (VOICE/'MARCO_ROMEO.mp3').write_bytes(base64.b64decode(j['audio_base64'],validate=True))
    a=j.get('normalized_alignment') or j.get('alignment')
    assert a and a.get('characters')
    save(VOICE/'ALIGNMENT.json',a)
    save(VOICE/'VOICE_PROOF.json',dict(voice='Marco Romeo',model='eleven_v4',sha256=sha(VOICE/'MARCO_ROMEO.mp3'),duration=duration(VOICE/'MARCO_ROMEO.mp3'),one_post=True,review='PENDING'))
    print('CORDELIA_VOICE_SAVED',flush=True)
def render():
    proof=json.loads((VOICE/'VOICE_PROOF.json').read_text())
    assert sha(VOICE/'MARCO_ROMEO.mp3')==proof['sha256']
    a=json.loads((VOICE/'ALIGNMENT.json').read_text())
    chars=a['characters'];starts=a['character_start_times_seconds'];ends=a['character_end_times_seconds']
    assert len(chars)==len(starts)==len(ends)
    flat=[];idx=[]
    for i,c in enumerate(chars):
        for x in normalize(c):flat.append(x);idx.append(i)
    flat=''.join(flat);cursor=0;cues=[]
    for it,en in PAIRS:
        n=normalize(it);i=flat.find(n,cursor)
        if i<0:raise ValueError('ALIGNMENT_MISSING_NO_TTS_RETRY')
        cursor=i+len(n)
        cues.append(dict(it=it,en=en,start=float(starts[idx[i]])+.3,end=float(ends[idx[cursor-1]])+.3))
    assert all(cues[i]['start']<cues[i]['end']<=cues[i+1]['start']+.01 for i in range(len(cues)-1))
    d=duration(VOICE/'MARCO_ROMEO.mp3');total=math.ceil((d+.3+3.8)*30)/30
    assert 45<=total<=115
    def stamp(t):
        ms=round(t*1000);return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
    for lang in ('it','en'):
        import textwrap
        (MEDIA/f'CORDELIA_{lang.upper()}.srt').write_text('\n\n'.join(f"{i+1}\n{stamp(c['start'])} --> {stamp(c['end'])}\n"+'\n'.join(textwrap.wrap(c[lang],width=42)) for i,c in enumerate(cues))+'\n')
    save(MEDIA/'CUES_ALIGNED.json',cues)
    im=cv2.imread(str(SOURCE));ih,iw=im.shape[:2];W,H=1080,1920
    fill=max(W/iw,H/ih);fit=min(W/iw,H/ih);whole=fit/fill
    bg=cv2.resize(cv2.GaussianBlur(cv2.resize(im,(135,240)),(0,0),12),(W,H));bg=(bg.astype(np.float32)*.40).astype(np.uint8)
    # Each tuple is a narrative start index and a pair of genuine source crops.
    beats=[(0,(.69,.40,.65),(.67,.46,.72)),(2,(.79,.27,.68),(.73,.38,.80)),(4,(.16,.33,.72),(.22,.45,.82)),(7,(.66,.47,.72),(.50,.45,.94)),(10,(.43,.27,.66),(.45,.44,.88)),(12,(.50,.50,.88),(.50,.50,whole))]
    times=[0]+[cues[i]['start'] for i,_,_ in beats[1:]]+[total]
    ov,alpha=layer(W,H,TITLE,ARTIST)
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','pipe:0','-c:v','libx264','-preset','veryfast','-crf','20','-pix_fmt','yuv420p','-an',str(OUT/'silent.mp4')],stdin=subprocess.PIPE)
    sheet=Image.new('RGB',(1080,1500),(12,18,24));sd=ImageDraw.Draw(sheet)
    samples=sorted(set([0,1,3,5,7,int(total*.3),int(total*.45),int(total*.6),int(total*.75),int(total*.85),int(total-4),int(total-1)]))[:12]
    try:
        for i in range(round(total*30)):
            t=i/30;k=min(len(beats)-1,bisect.bisect_right(times,t)-1)
            _,a,b=beats[k];u=min(1,max(0,(t-times[k])/(times[k+1]-times[k])));u=u*u*(3-2*u)
            x,y,z=[aa+(bb-aa)*u for aa,bb in zip(a,b)];s=fill*z;fw=iw*s;fh=ih*s
            dx=(W-fw)/2 if fw<W else min(0,max(W-fw,W/2-x*fw))
            dy=(H-fh)/2 if fh<H else min(0,max(H-fh,H/2-y*fh))
            frame=bg.copy();cv2.warpAffine(im,np.float32([[s,0,dx],[0,s,dy]]),(W,H),dst=frame,flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_TRANSPARENT)
            aa=max(min(1,max(0,(t-1.6)/.6))*min(1,max(0,(5.1-t)/.8)),min(1,max(0,(t-total+3.4)/.8)))
            if aa>.001:frame=np.clip(frame*(1-alpha*aa)+ov*(alpha*aa),0,255).astype(np.uint8)
            if i%30==0 and int(t) in samples:
                j=samples.index(int(t));sheet.paste(Image.fromarray(cv2.resize(frame,(270,480))[:,:,::-1]),(j%4*270,j//4*500));sd.text((j%4*270+5,j//4*500+481),f'{t:.1f}s',fill='white')
            p.stdin.write(frame.tobytes())
        p.stdin.close();assert p.wait()==0
    finally:
        if p.poll() is None:p.kill();p.wait()
    sheet.save(MEDIA/'QA_CONTACT_SHEET.jpg',quality=92)
    hd=MEDIA/'CORDELIA_FULLHD_PRIVATE_REVIEW.mp4'
    filt=f'[1:a]adelay=300|300,loudnorm=I=-16:TP=-2.5:LRA=8,apad[v];[2:a]atrim=duration={total},loudnorm=I=-34:TP=-8:LRA=10,afade=t=in:d=0.8,afade=t=out:st={total-3.0}:d=3[m];[v][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.83[a]'
    run(['ffmpeg','-v','error','-y','-i',str(OUT/'silent.mp4'),'-i',str(VOICE/'MARCO_ROMEO.mp3'),'-i',str(AUDIO),'-filter_complex',filt,'-map','0:v:0','-map','[a]','-c:v','copy','-c:a','aac','-b:a','192k','-ar','48000','-ac','2','-t',str(total),'-movflags','+faststart',str(hd)])
    mobile=MEDIA/'CORDELIA_ANDROID_PRIVATE_REVIEW.mp4'
    run(['ffmpeg','-v','error','-y','-i',str(hd),'-vf','scale=720:1280','-c:v','libx264','-preset','veryfast','-crf','22','-c:a','copy','-movflags','+faststart',str(mobile)])
    for p in (hd,mobile):run(['ffmpeg','-v','error','-xerror','-i',str(p),'-f','null','-'])
    for w,h,n in [(1080,1920,'COVER_9x16.jpg'),(1080,1350,'COVER_4x5.jpg')]:cover(Image.open(SOURCE),w,h,TITLE,ARTIST,MEDIA/n)
    credits='Ford Madox Brown, Cordelia Parting from her Sisters (1854), Cleveland Museum of Art 2013.261, CC0: https://www.clevelandart.org/art/2013.261. Musica: Simple Ballad — Alexander Nakarada, CC BY 4.0 https://creatorchords.com/music/simple-ballad/ https://creativecommons.org/licenses/by/4.0/; estratto, mix e dissolvenze. Voce sintetica italiana ElevenLabs Marco Romeo. Revisione privata, nessuna autorizzazione alla pubblicazione.'
    (MEDIA/'SOURCE_CREDITS.txt').write_text(credits)
    for platform,caption in {'FACEBOOK':'Cordelia rifiuta di fingere davanti a re Lear. Il pittore Ford Madox Brown racconta attraverso gesti e colori il prezzo della sincerità.','INSTAGRAM':'Due figure, due gesti, una stanza divisa. Cordelia e il prezzo della sincerità nel bozzetto di Ford Madox Brown.','TIKTOK':'Dire la verità può costare tutto: perché re Lear disereda Cordelia?','YOUTUBE':'Cordelia Parting from her Sisters: il dramma di re Lear nel bozzetto di Ford Madox Brown.'}.items():
        (MEDIA/f'POST_{platform}.txt').write_text(caption+' #FordMadoxBrown #Cordelia #StoriaDellArte #VisioneVideo\n\n'+credits)
    save(MEDIA/'QA.json',dict(status='PRIVATE_REVIEW_HOLD',duration=total,fullhd_sha256=sha(hd),android_sha256=sha(mobile),full_decode=True,voice=proof,audio_and_video_analysis=analyze_media(hd),owner_review=False,full_listening=False,copyright_scan=False,site_verified=False,published=False))
    for f in ('EDITORIAL_PLAN.json','SOURCE_PROOF.json'):(MEDIA/f).write_bytes((OUT/f).read_bytes())
    (MEDIA/'SCRIPT_IT.txt').write_text(TEXT)
    z=MEDIA/'CORDELIA_V1_PRIVATE_KIT.zip'
    with zipfile.ZipFile(z,'w',zipfile.ZIP_DEFLATED) as f:
        for p in MEDIA.iterdir():
            if p!=z:f.write(p,p.name)
    with zipfile.ZipFile(z) as f:assert f.testzip() is None
    print('CORDELIA_PRIVATE_RENDER_COMPLETE',sha(hd),total,flush=True)
if sys.argv[1]=='voice':voice()
elif sys.argv[1]=='render':render()
