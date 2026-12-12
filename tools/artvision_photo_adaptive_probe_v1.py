#!/usr/bin/env python3
"""Read-only sampling pilot. No network, archive writes or publication."""
import argparse, json, math, time

def grid(duration, fps, adaptive=False):
    if not math.isfinite(duration) or not math.isfinite(fps) or duration<=0 or fps<=0:
        raise ValueError('invalid duration or fps')
    margin=min(7,max(2,duration*.13))
    step=1.0
    if adaptive and duration<=20:
        margin=min(7,max(.25,duration*.13),duration*.20)
        step=.4 if duration<=8 else .65
    end=max(margin,duration-margin)
    return [margin+i*step for i in range(max(0,math.ceil((end-margin)/step))) if margin+i*step<end]

def selftest():
    result=[]
    for seconds in (1,2,3,4,5,8,10,20,30,120):
        old=grid(seconds,25); new=grid(seconds,25,True)
        assert len(new)>=len(old) and all(0<=t<seconds for t in new)
        if seconds>20: assert old==new
        result.append({'duration':seconds,'legacy_samples':len(old),'adaptive_samples':len(new)})
    assert len(grid(4,25))==0 and len(grid(4,25,True))>0
    return result

def probe(path):
    import cv2, numpy as np
    from artvision_photo_extract_private_v1 import get_frame, thumb, rank, border_fraction, dhash, near
    cap=cv2.VideoCapture(path)
    if not cap.isOpened(): raise RuntimeError('decode failed')
    fps=cap.get(cv2.CAP_PROP_FPS); n=cap.get(cv2.CAP_PROP_FRAME_COUNT)
    if fps<=0 or n<=0: raise RuntimeError('duration unavailable')
    duration=n/fps; results={}
    try:
        for mode in ('legacy','adaptive'):
            start=time.monotonic(); points=grid(duration,fps,mode=='adaptive'); candidates=[]
            last=max(0,(n-1)/fps)
            for t in points:
                f=get_frame(cap,t); a=get_frame(cap,max(0,t-.25)); b=get_frame(cap,min(last,t+.25))
                if f is None or a is None or b is None or min(f.shape[:2])<540: continue
                drift=max(np.mean(abs(thumb(f)-thumb(a))),np.mean(abs(thumb(f)-thumb(b))))
                score=rank(f)
                if score<0 or drift>16 or border_fraction(f)>.035: continue
                candidates.append((score-drift*.035,t,dhash(f)))
            selected=[]; hashes=[]
            for score,t,h in sorted(candidates,reverse=True):
                if near(h,hashes) or any(abs(t-z)<2 for z in selected): continue
                selected.append(t); hashes.append(h)
            results[mode]={'samples':len(points),'technical_pass':len(candidates),'distinct_local':len(selected),'seconds':round(time.monotonic()-start,3)}
    finally: cap.release()
    return {'duration':duration,'results':results,'state':'HOLD_LOCAL_TECHNICAL_ONLY','archive_deduplication':False,'publication':False}

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--video'); args=p.parse_args()
    print(json.dumps(probe(args.video) if args.video else selftest(),indent=2))
