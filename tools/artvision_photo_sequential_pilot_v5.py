"""Read-only V5 pilot; no output JPEGs or private data in artifacts."""
import importlib.util
import json
import tempfile
import time
from pathlib import Path
from collections import deque
import cv2
import numpy as np

def load_base():
    spec = importlib.util.spec_from_file_location("photo_base", Path(__file__).with_name("artvision_photo_extract_private_v1.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m

def blend_hint(a, b, c):
    # Heuristic for an approximately linear dissolve, NOT an aesthetic verdict.
    a,b,c = (x.astype(np.float32) for x in (a,b,c))
    distance = float(np.mean(np.abs(c-a)))
    residual = float(np.mean(np.abs(b-(a+c)*.5)))
    return distance >= 10 and residual <= .16*distance

def self_test():
    a = np.zeros((96,96,3), np.float32)
    c = a.copy()
    c[20:76,20:76] = 220
    assert blend_hint(a,(a+c)*.5,c)
    assert not blend_hint(a,a,a)
    assert not blend_hint(a,a,c)
    # Dark static painting must not trigger a dissolve based on darkness.
    assert not blend_hint(a+12,a+12,a+12)

def scan(video, m, prior=()):
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened(): raise RuntimeError("decoder unavailable")
    fps = cap.get(cv2.CAP_PROP_FPS)
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if not fps or not n: raise RuntimeError("video duration unavailable")
    # Sample ~4 Hz in a sequential decoder pass, retain only 5 native frames.
    # Nominal time is for comparison only; never use this pilot to write indices.
    step = max(1, round(fps/4))
    window = deque(maxlen=5)
    candidates = []
    hints = []
    margin = min(7,max(2,n/fps*.13))
    reads = 0
    try:
        for i in range(n):
            if not cap.grab(): break
            if i % step: continue
            ok,frame = cap.retrieve()
            if not ok: continue
            reads += 1
            if min(frame.shape[:2]) < 540: continue
            if window and i-window[-1][0]!=step: window.clear()
            window.append((i,frame,m.thumb(frame)))
            if len(window)<5: continue
            left,a,mid,b,right = window
            fidx,f,thumb = mid
            t = fidx/fps
            if not margin <= t < n/fps-margin: continue
            drift = max(float(np.mean(abs(thumb-a[2]))),float(np.mean(abs(thumb-b[2]))))
            if drift>16 or m.border_fraction(f)>.035: continue
            score=m.rank(f)
            if score<0: continue
            suspect=blend_hint(left[2],thumb,right[2])
            if suspect: hints.append(round(t,3))
            candidates.append((score-drift*.035,fidx,m.dhash(f),suspect))
    finally: cap.release()
    selected=[]
    hashes=list(prior)
    for score,i,h,suspect in sorted(candidates,reverse=True):
        if m.near(h,hashes) or any(abs(i-j[0])/fps<2 for j in selected): continue
        selected.append((i,h,suspect));hashes.append(h)
    return dict(sampled=reads,stable_candidates=len(candidates),selected=len(selected),
                frames=sorted(i for i,_,_ in selected),
                nominal_seconds=sorted(round(i/fps,3) for i,_,_ in selected),
                possible_dissolves=len(hints),selected_dissolve_hints=sum(x[2] for x in selected),
                distinct_hashes=len({h for _,h,_ in selected}),fps=fps)

def main():
    self_test()
    print("SYNTHETIC_DISSOLVE_TESTS=4 PASS", flush=True)
    m=load_base()
    if not m.TOKEN: raise RuntimeError("existing secret absent")
    if m.meta(m.PRIVATE,"domains/managed").get("enabled") is not False or m.meta(m.PRIVATE,"domains/custom").get("domains")!=[]:
        raise RuntimeError("privacy not confirmed")
    rows=[
        ("Bruegel rich", "BRUEGEL_THE_FALL_OF_THE_REBEL_ANGELS_CRITICO_STANDARD_V331_REVIEW.mp4",22763516,"8010e97455cd5adb693074e16db9b1aecd9c9d0096ea6d8f8b959ad3cede59f9"),
        ("Inness simple", "ARTVISION_INNESS_ALBAN_HILLS_V361_ANDROID.mp4",4199563,"2f1a04377071437943567bd0f304f777aeede9fb2f9f0e64351cee3524b1d5b9"),
    ]
    with tempfile.TemporaryDirectory() as td:
        for label,key,size,sha in rows:
            path=Path(td)/"source.mp4"
            m.download_verified_master(dict(bucket=m.VIDEO,key=key,bytes=size,sha256=sha),path)
            start=time.perf_counter()
            old=m.extract(path,[])
            old_elapsed=time.perf_counter()-start
            start=time.perf_counter()
            new=scan(path,m)
            elapsed=time.perf_counter()-start
            # Revisit same source using verified existing hashes as a first
            # diagnostic only, never claim global or semantic uniqueness.
            index=json.loads(m.get(m.PRIVATE,m.PREFIX+"details-index/video-"+sha+".json",limit=4*1024*1024))
            if index.get("source_sha256")!=sha: raise RuntimeError("index integrity")
            existing=[]
            for item in index["items"]:
                raw=m.get(m.PRIVATE,item["key"],limit=16*1024*1024)
                if m.digest(raw)!=item["sha256"]: raise RuntimeError("JPEG integrity")
                image=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_COLOR)
                if image is None: raise RuntimeError("JPEG decode")
                existing.append(m.dhash(image))
            start=time.perf_counter()
            residual=scan(path,m,existing)
            print("SEQUENTIAL_PILOT "+json.dumps(dict(source=label,baseline=len(old),
                baseline_seconds=round(old_elapsed,2),sequential_seconds=round(elapsed,2),
                current_verified_jpg=len(existing),pilot=new,residual=residual,
                residual_seconds=round(time.perf_counter()-start,2),
                state="HOLD_VISUAL_COMPARISON_ONLY")),flush=True)
            path.unlink()

if __name__=="__main__": main()
