#!/usr/bin/env python3
"""Offline private beta. No network or provider calls."""
import argparse, hashlib, json, math, re, subprocess, unicodedata
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw, ImageFont, ImageFilter
ROOT=Path(__file__).resolve().parent
P=json.loads((ROOT/'policy.json').read_text())
W,H,FPS=1080,1920,30
def req(ok,msg):
    if not ok: raise ValueError(msg)
def load(p): return json.loads(Path(p).read_text())
def save(p,obj): Path(p).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''): h.update(b)
    return h.hexdigest()
def txt(v): return isinstance(v,str) and len(v.strip())>=3
def url(v): return isinstance(v,str) and v.startswith('https://')
def norm(v): return re.sub('[^a-z0-9]','',unicodedata.normalize('NFKD',v).encode('ascii','ignore').decode().lower())
def scores(obj):
    out={}
    for group,lim in P['scores'].items():
        fields=obj[group];req(set(fields)==set(lim),'score fields mismatch')
        for k,m in lim.items():
            r=fields[k];req(type(r['points']) is int and 0<=r['points']<=m and txt(r['reason']),'score evidence '+k)
        out[group]=sum(r['points'] for r in fields.values())
    return out
def local(base,a):
    p=(base/a['file']).resolve()
    req(p.is_file() and sha(p)==a['sha256'],'asset missing/hash mismatch')
    return p
def asset(base,a,kind):
    p=local(base,a);local(base,a['evidence'])
    req(url(a['source']) and url(a['license_url']) and txt(a['credits']),'source, license, credit '+kind)
    req(a['rights_reviewed'] is True and a['worldwide'] is True and a['commercial'] is True and 'facebook' in a['platforms'],'rights HOLD '+kind)
    if kind=='music':
        req(a['composition_and_recording'] is True and a['sync'] is True and a['platform_preflight']=='PASS','music rights HOLD')
        req(not any(q.lower() in json.dumps(a).lower() for q in P['quarantine']),'music quarantine')
    if kind=='art': req(a['original_and_reproduction'] is True,'art rights HOLD')
    if kind=='voice': req(a['voice']==P['voice'] and a['consent_and_plan'] is True,'voice rights/identity HOLD')
    return p
def probe(p):
    return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(p)],text=True))
def seconds(p): return float(probe(p)['format']['duration'])
def market_gate(j,b):
    # Synthetic smoke is allowed only with an isolated test registry/root.
    if j['work_id']=='synthetic_fixture' and ROOT.name=='intelligence' and ROOT.parent.parent.name=='isolated':
        return
    ev=load(ROOT/'market/evidence.json')
    m=j['market_evidence']
    req(m['version']==ev['version'] and m['sha256']==sha(ROOT/'market/evidence.json'),'market evidence snapshot mismatch')
    known={x['id'] for x in ev['observations']+ev['hypotheses']}
    req(isinstance(m['applied_ids'],list) and m['applied_ids'] and set(m['applied_ids'])<=known,'market observation missing')
    for k in ('transferable_technique','nontransferable_limits','single_experiment','internal_reference'):
        req(txt(m[k]),'market evidence '+k)
    local(b,m['internal_reference_evidence'])
    dataset=load(ROOT/'market/readback.json')
    req(m['readback_sha256']==sha(ROOT/'market/readback.json'),'market readback snapshot mismatch')
    rows={x['url'].rstrip('/'):x for x in dataset['history'] if x.get('url') and isinstance(x.get('views'),(int,float))}
    rows.update({x['url'].rstrip('/'):x for x in dataset['av'] if x.get('url') and isinstance(x.get('views'),(int,float))})
    for pair in dataset['pairs']:
        for role in ('high','low'):
            x=pair[role];rows.setdefault('https://www.facebook.com/reel/'+x['id'],x)
    classes={x.get('cohort') for x in j['benchmarks']}
    req({'strong','weak'}<=classes,'matched strong and weak comparables required')
    for x in j['benchmarks']:
        req(all(txt(x.get(k)) for k in ('cohort','age_or_unknown','technique_evidence','match_limits')),'comparative evidence missing')
        req(x['cohort'] in ('strong','weak','typical'),'invalid cohort')
        req(math.isfinite(x['value']) and math.isfinite(x['page_baseline']) and x['value']>=0,'invalid observed metric')
        row=rows.get(x['url'].rstrip('/'))
        req(row is not None and x['metric']=='views' and x['value']==row['views'] and abs(x['duration_seconds']-row['duration'])<.2,'benchmark not supported by readback')
        if x['cohort']=='strong':req(x['value']>x['page_baseline'],'strong not above baseline')
        if x['cohort']=='weak':req(x['value']<x['page_baseline'],'weak not below baseline')
def preflight(jobfile):
    jf=Path(jobfile).resolve();j=load(jf);b=jf.parent
    req(j['policy_version']==P['version'] and j['format'] in P['scope'],'policy/format mismatch')
    req(j['purpose']=='new_work' and j['publish'] is False and j['paid_calls'] is False,'new work only, no publish/spend')
    for k in ('work_id','title','artist','emotion','opening','finale','thesis','social_text'):req(txt(j[k]),'missing '+k)
    req(re.fullmatch('[a-z0-9_-]{3,100}',j['work_id']),'work ID')
    registry=ROOT.parent.parent/'data/archivio-generale/opere.json'
    req(registry.is_file(),'registry unavailable')
    for w in load(registry)['works']:
        req(not (norm(w['id'])==norm(j['work_id']) or (norm(w['title'])==norm(j['title']) and norm(w['artist'])==norm(j['artist']))),'duplicate work')
    du=j['duplicate_check'];local(b,du['evidence'])
    req(du['registry_sha256']==sha(registry) and all(du[k] is True for k in ('library_checked','queues_checked','aliases_checked','no_match')),'duplicate evidence HOLD')
    bs=j['benchmarks'];req(len(bs)>=3 and len(set(x['url'] for x in bs))==len(bs),'three distinct benchmarks required')
    for x in bs:
        req(url(x['url']) and all(txt(x[k]) for k in ('observed_at','metric','format','lesson')) and isinstance(x['value'],(int,float)) and x['page_baseline']>0 and x['duration_seconds']>0,'benchmark incomplete')
    market_gate(j,b)
    sc=scores(j['estimated_scores']);req(min(sc.values())>=P['threshold'],'estimated score needs revision')
    paths={k:asset(b,j['assets'][k],k) for k in ('art','music')}
    if j['format']=='critico_standard': paths['voice']=asset(b,j['assets']['voice'],'voice')
    else: req('voice' not in j['assets'],'Cinema has no narration')
    paths['font']=local(b,j['font']);req(j['font']['approved_preset']=='Critico V2 / ArtVision V6','approved font required')
    with Image.open(paths['art']) as im: iw,ih=ImageOps.exif_transpose(im).size
    req(iw>=1080 and ih>=1080,'source resolution insufficient')
    keys=j['camera'];req(2<=len(keys)<=80 and keys[0]['t']==0,'camera keyframes')
    for i,k in enumerate(keys):
        req(all(isinstance(k[q],(int,float)) and math.isfinite(k[q]) for q in ('t','x','y','zoom')) and 0<=k['x']<=1 and 0<=k['y']<=1 and 1<=k['zoom']<=8 and txt(k['reason']),'camera keyframe invalid')
        req(min(W/iw,H/ih)*k['zoom']<=1.00001,'crop exceeds native detail')
        req(k.get('transition','move') in ('move','hold','cut'),'invalid transition')
        if i:
            req(k['t']-keys[i-1]['t']>=.5,'camera interval too short')
            if k.get('transition')=='hold':req(all(k[q]==keys[i-1][q] for q in ('x','y','zoom')),'hold must preserve camera position')
    req(keys[-1].get('transition','move')!='cut','final return must be continuous')
    dur=keys[-1]['t'];req(10<=dur<=180,'beta duration envelope')
    req((keys[-1]['x'],keys[-1]['y'],keys[-1]['zoom'])==(.5,.5,1),'finish on whole painting')
    req(seconds(paths['music'])>=dur,'music too short')
    if 'voice' in paths:req(0<seconds(paths['voice'])<=dur-2,'voice must finish before title coda')
    return j,paths,sc,dur
def title_layer(j,font):
    l=Image.new('RGBA',(W,H));d=ImageDraw.Draw(l);words=j['title'].split();lines=None
    for s in range(84,39,-2):
        f=ImageFont.truetype(str(font),s)
        opts=[[j['title']]]+[[' '.join(words[:i]),' '.join(words[i:])] for i in range(1,len(words))]
        fits=[x for x in opts if max(d.textlength(a,font=f) for a in x)<=W*.74]
        if fits:lines=min(fits,key=lambda x:(len(x),abs(len(x[0])-len(x[-1]))));break
    req(lines is not None,'title cannot fit')
    af=ImageFont.truetype(str(font),36);y=int(H*.58)
    for line in lines:
        d.text((W//2,y),line,font=f,anchor='mt',fill=(236,215,164,255),stroke_width=2,stroke_fill=(25,19,15,255));y+=s+12
    d.text((W//2,y+18),j['artist'],font=af,anchor='mt',fill=(245,239,225,255),stroke_width=2,stroke_fill=(25,19,15,255))
    box=l.getbbox();req(box[0]>=W*.12 and box[2]<=W*.88 and box[3]<=H*.765,'title safe zone fail')
    return l
def frame(im,bg,k):
    iw,ih=im.size;s=min(W/iw,H/ih)*k['zoom'];w,h=round(iw*s),round(ih*s)
    x=max(W-w,min(0,round(W/2-k['x']*w))) if w>=W else (W-w)//2
    y=max(H-h,min(0,round(H/2-k['y']*h))) if h>=H else (H-h)//2
    l,t=max(0,-x),max(0,-y);r,b=min(w,W-x),min(h,H-y)
    patch=im.transform((r-l,b-t),Image.Transform.EXTENT,(l/s,t/s,r/s,b/s),resample=Image.Resampling.BICUBIC)
    fr=bg.copy();fr.paste(patch,(max(0,x),max(0,y)));return fr
def render(jobfile,out):
    j,p,sc,dur=preflight(jobfile);out=Path(out).resolve()
    out.mkdir(parents=True,exist_ok=False)
    im=ImageOps.exif_transpose(Image.open(p['art'])).convert('RGB')
    bg=ImageOps.fit(im,(W,H)).filter(ImageFilter.GaussianBlur(65));bg=Image.blend(bg,Image.new('RGB',(W,H)),.65)
    title=title_layer(j,p['font']);cover=frame(im,bg,{'zoom':1,'x':.5,'y':.5})
    cover.paste(title,(0,0),title);cover.save(out/'cover.jpg',quality=96)
    vid=out/'video.mp4';keys=j['camera'];fade=dur-1.6
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','pipe:0','-i',str(p['music'])]
    if 'voice' in p:
        cmd+=['-i',str(p['voice']),'-filter_complex',f'[1:a]volume=-18dB,afade=t=out:st={fade}:d=1.6[m];[2:a]apad[v];[v][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.84[a]','-map','0:v','-map','[a]']
    else:cmd+=['-map','0:v','-map','1:a','-af',f'afade=t=out:st={fade}:d=1.6,alimiter=limit=0.84']
    cmd+=['-t',str(dur),'-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-c:a','aac','-b:a','256k','-ar','48000','-movflags','+faststart',str(vid)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE);idx=0
    try:
        for n in range(round(dur*FPS)):
            t=n/FPS
            while idx<len(keys)-2 and t>keys[idx+1]['t']:idx+=1
            a,b=keys[idx:idx+2];u=min(1,max(0,(t-a['t'])/(b['t']-a['t'])));u=u*u*(3-2*u)
            if b.get('transition') in ('hold','cut'):u=1 if t>=b['t'] else 0
            k={q:a[q]+(b[q]-a[q])*u for q in ('x','y','zoom')}
            fr=frame(im,bg,k);alpha=max(0,min(1,(t-.4)/.4,(3-t)/.4),min(1,(t-(dur-2.8))/.4,(dur-t)/.25))
            if alpha>0:fr.paste(title,(0,0),title.getchannel('A').point(lambda x:round(x*alpha)))
            proc.stdin.write(fr.tobytes())
        proc.stdin.close();req(proc.wait()==0,'ffmpeg failed')
    except BaseException:
        proc.kill();proc.wait();raise
    subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(vid),'-f','null','-'],check=True)
    info=probe(vid);v=next(s for s in info['streams'] if s['codec_type']=='video');a=next(s for s in info['streams'] if s['codec_type']=='audio')
    req((v['width'],v['height'],v['codec_name'],a['codec_name'])==(W,H,'h264','aac') and abs(float(info['format']['duration'])-dur)<.2,'output QA fail')
    report={'status':'TECHNICAL_PASS_EDITORIAL_REVIEW_REQUIRED','policy_version':P['version'],'policy_sha256':sha(ROOT/'policy.json'),'job_sha256':sha(jobfile),'work_id':j['work_id'],'format':j['format'],'video_sha256':sha(vid),'cover_sha256':sha(out/'cover.jpg'),'duration':dur,'estimated_scores':sc,'full_decode':True,'publish':False}
    save(out/'report.json',report);(out/'social.txt').write_text(j['social_text']+'\n'+'\n'.join(x['credits'] for x in j['assets'].values()))
    return report
def review(out,reviewfile):
    out=Path(out);r=load(reviewfile);p=load(out/'report.json')
    req(p['policy_sha256']==sha(ROOT/'policy.json') and p['video_sha256']==r['video_sha256']==sha(out/'video.mp4') and p['cover_sha256']==sha(out/'cover.jpg'),'review hash mismatch')
    req(all(r[k] is True for k in ('watched_full','listened_full','mobile_checked','opening_checked','finale_checked','rights_checked','audio_levels_measured','captions_checked','approved_design_checked')),'editorial review HOLD')
    req(txt(r['art_reviewer']) and txt(r['social_reviewer']) and r['art_reviewer']!=r['social_reviewer'],'independent reviewers required')
    sc=scores(r['scores'])
    return {'status':'CANDIDATE_OWNER_APPROVAL' if min(sc.values())>=P['threshold'] else 'REVIEW_REQUIRED','scores':sc,'publish':False}
def main():
    a=argparse.ArgumentParser();s=a.add_subparsers(dest='cmd',required=True)
    p=s.add_parser('preflight');p.add_argument('job')
    p=s.add_parser('render');p.add_argument('job');p.add_argument('--out',required=True)
    p=s.add_parser('review');p.add_argument('out');p.add_argument('review')
    x=a.parse_args()
    try:
        if x.cmd=='preflight':
            j,paths,sc,dur=preflight(x.job);r={'status':'PREFLIGHT_STRUCTURE_PASS','scores':sc,'duration':dur,'publish':False}
        elif x.cmd=='render':r=render(x.job,x.out)
        else:r=review(x.out,x.review)
        print(json.dumps(r,ensure_ascii=False))
    except Exception as e:
        print(json.dumps({'status':'HOLD','reason':str(e),'publish':False}));raise SystemExit(2)
if __name__=='__main__':main()
