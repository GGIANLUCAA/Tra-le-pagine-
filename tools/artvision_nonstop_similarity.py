#!/usr/bin/env python3
"""Propose similar crops, never exclude photos. CPU-only OpenCV + NumPy.
Each image is searched using full-frame and overlapping crop pHashes.
Results are candidate pairs, not proof of duplicate or global review completion.
"""
import argparse, hashlib, json, os, tempfile
from pathlib import Path
import cv2
import numpy as np

def phash(gray):
    a=cv2.resize(gray,(32,32),interpolation=cv2.INTER_AREA).astype(np.float32)
    d=cv2.dct(a)[:8,:8].reshape(-1)
    bits=d>np.median(d[1:])
    bits[0]=False
    return np.packbits(bits)

def views(gray):
    h,w=gray.shape
    yield gray
    for frac in (.75,.55):
        hh,ww=max(1,int(h*frac)),max(1,int(w*frac))
        for y,x in ((0,0),(0,w-ww),(h-hh,0),(h-hh,w-ww),((h-hh)//2,(w-ww)//2)):
            yield gray[y:y+hh,x:x+ww]

def fingerprints(gray):
    return np.stack([phash(g) for g in views(gray)])

def neighbors(ids, vectors, k=24, threshold=9):
    if len(ids)<2: return []
    matrix=np.concatenate(vectors).astype(np.uint8)
    owner=np.repeat(np.arange(len(ids)),[len(x) for x in vectors])
    pairs={}
    matcher=cv2.BFMatcher(cv2.NORM_HAMMING)
    # Chunk queries, not the searchable archive. k is intentionally bounded.
    for offset in range(0,len(matrix),128):
        matches=matcher.knnMatch(matrix[offset:offset+128],matrix,k=min(k,len(matrix)))
        for j,near in enumerate(matches):
            i=int(owner[offset+j])
            for hit in near:
                a=int(owner[hit.trainIdx])
                if i==a or hit.distance>threshold: continue
                key=tuple(sorted((ids[i],ids[a])))
                pairs[key]=min(pairs.get(key,64),int(hit.distance))
    return [{"a":a,"b":b,"distance":d,"state":"NEEDS_VISUAL_PAIR_COMPARISON"}
            for (a,b),d in sorted(pairs.items(),key=lambda z:(z[1],z[0]))]

def atomic(p,data):
    fd,tmp=tempfile.mkstemp(dir=p.parent)
    try:
        with os.fdopen(fd,"w") as f: json.dump(data,f);f.flush();os.fsync(f.fileno())
        os.replace(tmp,p)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def run(root,state,k,threshold):
    ids=[];vectors=[];held=0
    fp=state/"phash-v1";fp.mkdir(exist_ok=True,mode=0o700)
    for p in sorted(root.glob("*.jpg")):
        try:
            if p.is_symlink(): raise ValueError("symlink")
            b=p.read_bytes()
            if hashlib.sha256(b).hexdigest()!=p.stem: raise ValueError("sha")
            f=fp/(p.stem+".json")
            if f.exists():
                arr=np.array(json.loads(f.read_text()),dtype=np.uint8)
                if arr.shape!=(11,8): raise ValueError("fingerprint shape")
            else:
                gray=cv2.imdecode(np.frombuffer(b,dtype=np.uint8),cv2.IMREAD_GRAYSCALE)
                if gray is None: raise ValueError("decode")
                arr=fingerprints(gray)
                atomic(f,arr.tolist())
            ids.append(p.stem);vectors.append(arr)
        except (OSError,ValueError,cv2.error):held+=1
    pairs=neighbors(ids,vectors,k,threshold)
    report={"schema":"artvision-similarity-pilot-v1","indexed":len(ids),"held":held,
            "k":k,"threshold":threshold,"globalComparisonComplete":False,
            "curatedKeep":False,"publish_enabled":False,"pairs":pairs}
    atomic(state/"similarity-candidates.json",report)
    return {x:report[x] for x in ("indexed","held","globalComparisonComplete")} | {"pairs":len(pairs)}

def self_test():
    rng=np.random.default_rng(42)
    a=rng.integers(0,256,(160,180),dtype=np.uint8)
    b=a[20:140,22:157]
    c=rng.integers(0,256,(160,180),dtype=np.uint8)
    assert fingerprints(a).shape==(11,8)
    assert np.array_equal(phash(a),phash(a.copy()))
    res=neighbors(["a","copy","c"],[fingerprints(a),fingerprints(a),fingerprints(c)],24,0)
    assert any(p["a"]=="a" and p["b"]=="copy" for p in res)
    assert all(p["state"]=="NEEDS_VISUAL_PAIR_COMPARISON" for p in res)
    assert not neighbors(["a"],[fingerprints(a)])
    print("synthetic checks passed; no real-image calibration")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("cache",type=Path,nargs="?")
    p.add_argument("state",type=Path,nargs="?")
    p.add_argument("--k",type=int,default=24)
    p.add_argument("--threshold",type=int,default=9)
    p.add_argument("--self-test",action="store_true")
    a=p.parse_args()
    if a.self_test:self_test()
    else:
        if not a.cache or not a.state or a.k<2 or not 0<=a.threshold<=64:p.error("invalid parameters")
        os.umask(0o077);a.state.mkdir(parents=True,exist_ok=True)
        print(json.dumps(run(a.cache.resolve(),a.state.resolve(),a.k,a.threshold)))
