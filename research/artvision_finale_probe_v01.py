#!/usr/bin/env python3
"""Read-only decoded tail diagnostic, not a camera or artistic approval."""
import argparse, hashlib, json, math, subprocess, tempfile
from pathlib import Path
import numpy as np

W,H,FPS=90,160,8

def run(cmd):
    return subprocess.check_output(cmd,stderr=subprocess.PIPE,timeout=90)

def sha256(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
    return h.hexdigest()

def inspect(path):
    path=Path(path)
    try:
        info=json.loads(run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=duration:format=duration','-of','json',str(path)]))
        if not info.get('streams'):raise ValueError('No video stream')
        dur=float(info['streams'][0].get('duration',info.get('format',{}).get('duration',0)))
        if not math.isfinite(dur) or dur<=0:raise ValueError('Invalid duration')
        start=max(0,dur-12)
        raw=run(['ffmpeg','-v','error','-ss',str(start),'-i',str(path),'-map','0:v:0','-an','-vf',f'fps={FPS},scale={W}:{H},format=gray','-f','rawvideo','-pix_fmt','gray','-threads','1','-'])
        if not raw or len(raw)%(W*H):raise ValueError('Incomplete samples')
        frames=np.frombuffer(raw,dtype=np.uint8).reshape(-1,H,W).astype(np.int16)
        if len(frames)<max(1,math.floor((dur-start)*FPS)-2):raise ValueError('Incomplete tail coverage')
        means=frames.mean(axis=(1,2));p95=np.percentile(frames,95,axis=(1,2))
        near=(means<=5)&(p95<=10)
        trailing=0
        for flag in near[::-1]:
            if not flag:break
            trailing+=1
        tail=trailing/FPS
        alerts=[]
        if tail>=.75 and trailing<len(near) and np.any(means[:-trailing]>20):alerts.append('NEAR_BLACK_TAIL_AFTER_VISIBLE_SCENE')
        elif tail>=.75:alerts.append('DARK_TAIL_CONTEXT_REVIEW')
        diff=np.abs(np.diff(frames,axis=0)).mean(axis=(1,2))
        changes=[{'approx_second':round(start+(i+1)/FPS,3),'gray_mad':round(float(v),3)} for i,v in enumerate(diff) if v>=25]
        if changes:alerts.append('ABRUPT_IMAGE_CHANGE_REVIEW')
        return {'status':'MEASURED_REVIEW_REQUIRED','sha256':sha256(path),'duration_s':dur,'tail_start_s':start,'sample_count':len(frames),'sample_fps':FPS,'near_black_tail_s':tail,'last_gray_mean':round(float(means[-1]),3),'large_changes':changes,'alerts':alerts,'artistic_approval':False,'publication_authorized':False,'limits':'Sampled gray appearance only. Thresholds diagnostic, not universal aesthetic rules. Not camera telemetry; no title, voice, audio, semantic or rights approval.'}
    except (OSError,ValueError,KeyError,IndexError,subprocess.SubprocessError) as e:
        return {'status':'BLOCKED_MEASUREMENT','error':type(e).__name__+': '+str(e)[:160],'artistic_approval':False,'publication_authorized':False}

def tests():
    rows=[]
    with tempfile.TemporaryDirectory() as d:
        d=Path(d)
        y,x=np.indices((160,90));pattern=((x//12+y//12)%2)*30
        fixtures={'stable_visible':[100+pattern]*32,'black_tail':[100+pattern]*24+[np.zeros_like(pattern)]*8,'dark_stable':[np.zeros_like(pattern)+3]*32,'abrupt_visible':[70+pattern]*24+[160+pattern]*8,'transient_black':[100+pattern]*16+[np.zeros_like(pattern)]*4+[100+pattern]*12}
        expect={'stable_visible':set(),'black_tail':{'NEAR_BLACK_TAIL_AFTER_VISIBLE_SCENE','ABRUPT_IMAGE_CHANGE_REVIEW'},'dark_stable':{'DARK_TAIL_CONTEXT_REVIEW'},'abrupt_visible':{'ABRUPT_IMAGE_CHANGE_REVIEW'},'transient_black':{'ABRUPT_IMAGE_CHANGE_REVIEW'}}
        for name,frames in fixtures.items():
            path=d/(name+'.mp4')
            data=np.asarray(frames,dtype=np.uint8).tobytes()
            subprocess.run(['ffmpeg','-v','error','-f','rawvideo','-pixel_format','gray','-video_size','90x160','-framerate','8','-i','-','-c:v','libx264','-pix_fmt','yuv420p','-threads','1','-y',str(path)],input=data,check=True,timeout=30)
            result=inspect(path);assert result['status']=='MEASURED_REVIEW_REQUIRED',result
            assert set(result['alerts'])==expect[name],(name,result)
            rows.append({'fixture':name,'alerts':result['alerts'],'samples':result['sample_count']})
        assert inspect(d/'missing.mp4')['status']=='BLOCKED_MEASUREMENT'
        rows.append({'fixture':'missing','status':'BLOCKED_MEASUREMENT'})
    return {'passed':len(rows),'total':6,'fixtures':rows,'test_only':True,'artistic_approval':False,'publication_authorized':False}

def main():
    p=argparse.ArgumentParser();p.add_argument('--self-test',action='store_true');p.add_argument('--video',type=Path);p.add_argument('--output',type=Path);a=p.parse_args()
    if not a.self_test and a.video is None:p.error('--video or --self-test required')
    report=tests() if a.self_test else inspect(a.video)
    if a.output:a.output.write_text(json.dumps(report,indent=2)+'\n')
    print(('FINALE_TESTS ' if a.self_test else 'FINALE_PROBE ')+json.dumps(report),flush=True)
    return 2 if report.get('status')=='BLOCKED_MEASUREMENT' else 0
if __name__=='__main__':raise SystemExit(main())
