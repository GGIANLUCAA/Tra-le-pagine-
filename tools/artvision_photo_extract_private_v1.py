#!/usr/bin/env python3
"""Private still extraction: exact R2 input, no publishing, immutable results."""
import hashlib, json, os, re, tempfile, subprocess, urllib.request, urllib.error, urllib.parse, time, http.client, io
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import cv2
import numpy as np
from PIL import Image

ROOT="https://api.cloudflare.com/client/v4/accounts/f2d42f60b79600cec7a84a2238ddc509/r2/buckets/"
PRIVATE="artvision-studio-private"
VIDEO="video-library-studio"
PREFIX="image-studio/v1/"
TOKEN=os.environ.get("ARTVISION_CLOUDFLARE_API_TOKEN","").strip()
MAX=120*1024*1024
def digest(b): return hashlib.sha256(b).hexdigest()
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**k): return None
TRANSIENT_HTTP={408,429,500,502,503,504}
def req(bucket,path,method="GET",body=None,limit=MAX):
    url=ROOT+bucket+"/"+path
    headers={"Authorization":"Bearer "+TOKEN,"User-Agent":"ArtVision-Private-Stills/1.0"}
    if body is not None: headers["Content-Type"]="application/octet-stream"
    # Retry only safe reads. Never replay a possibly committed immutable PUT.
    attempts=4 if method=="GET" else 1
    for attempt in range(attempts):
        r=urllib.request.Request(url,method=method,headers=headers,data=body)
        try:
            with urllib.request.build_opener(NoRedirect()).open(r,timeout=100) as f:
                data=f.read(limit+1)
                if len(data)>limit: raise RuntimeError("size limit")
                return f.status,data
        except urllib.error.HTTPError as e:
            if e.code not in TRANSIENT_HTTP or attempt+1==attempts: return e.code,b""
            reason="HTTP "+str(e.code)
        except (urllib.error.URLError,TimeoutError,ConnectionError,http.client.IncompleteRead,http.client.RemoteDisconnected) as e:
            if attempt+1==attempts: raise
            reason=type(e).__name__
        print(f"READ_RETRY {attempt+1}/{attempts-1}: {reason}",flush=True)
        time.sleep(2**(attempt+1))
def meta(bucket,path):
    status,b=req(bucket,path,limit=8*1024*1024)
    if status!=200: raise RuntimeError("metadata HTTP "+str(status))
    d=json.loads(b)
    if not d.get("success"): raise RuntimeError("metadata failed")
    return d["result"]
def keypath(k): return "objects/"+urllib.parse.quote(k,safe="/")
def get(bucket,k,limit=MAX):
    status,b=req(bucket,keypath(k),limit=limit)
    if status!=200: raise RuntimeError("read HTTP "+str(status))
    return b
def write_verified(k,b):
    s,old=req(PRIVATE,keypath(k),limit=max(len(b),1024))
    if s==200:
        if old!=b: raise RuntimeError("immutable conflict")
        return False
    if s!=404: raise RuntimeError("existence HTTP "+str(s))
    s,_=req(PRIVATE,keypath(k),"PUT",b,limit=1024*1024)
    if s!=200: raise RuntimeError("upload HTTP "+str(s))
    if get(PRIVATE,k,limit=len(b))!=b: raise RuntimeError("readback mismatch")
    return True
def list_prefix(bucket,p):
    # First batch is well below REST page limit; fail rather than assume complete.
    x=meta(bucket,"objects?"+urllib.parse.urlencode({"prefix":p,"per_page":1000}))
    if not isinstance(x,list) or len(x)>=1000: raise RuntimeError("inventory pagination required")
    return x
def dhash(frame):
    g=cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY)
    a=cv2.resize(g,(9,8),interpolation=cv2.INTER_AREA)
    h=0
    for bit in (a[:,1:]>a[:,:-1]).flat: h=(h<<1)|int(bit)
    return h
def near(h,hashes): return any((h^x).bit_count()<=6 for x in hashes)
def get_frame(cap,t):
    cap.set(cv2.CAP_PROP_POS_MSEC,t*1000)
    ok,f=cap.read()
    return f if ok else None
def thumb(f): return cv2.resize(f,(96,96),interpolation=cv2.INTER_AREA).astype(np.float32)
def border_fraction(f):
    """Measure uniform near-black strips, not dark painted regions."""
    g=cv2.cvtColor(f,cv2.COLOR_BGR2GRAY)
    def scan(a):
        good=(a.mean(axis=1)<32)&(a.std(axis=1)<4)
        n=0
        for x in good:
            if not x: break
            n+=1
        return n/len(a)
    return max(scan(g),scan(g[::-1]),scan(g.T),scan(g.T[::-1]))
def rank(f):
    g=cv2.cvtColor(f,cv2.COLOR_BGR2GRAY)
    small=cv2.resize(g,(384,384),interpolation=cv2.INTER_AREA)
    if small.std()<8 or np.mean(small<5)>.84 or np.mean(small>250)>.84: return -1
    # Low-resolution structural readability, not a prediction of engagement.
    mobile=cv2.resize(g,(144,256),interpolation=cv2.INTER_AREA)
    contrast=float(np.percentile(mobile,90)-np.percentile(mobile,10))
    edge=cv2.Laplacian(mobile,cv2.CV_32F).var()
    return float(np.log1p(cv2.Laplacian(small,cv2.CV_32F).var())+.012*contrast+.18*np.log1p(edge)-12*border_fraction(f))
def extract(video,hashes,max_stills=None):
    # No numeric quota for new sources. The optional legacy limit exists only
    # to reconstruct the exact interrupted historical selection.
    cap=cv2.VideoCapture(str(video))
    if not cap.isOpened(): raise RuntimeError("video decode failed")
    fps=cap.get(cv2.CAP_PROP_FPS); n=cap.get(cv2.CAP_PROP_FRAME_COUNT)
    if not fps or not n: raise RuntimeError("duration unavailable")
    dur=n/fps; margin=min(7,max(2,dur*.13)); candidates=[]
    # Map visual candidates throughout the clip before exporting any JPEGs.
    # New sources are sampled by time, not a fixed number of candidates.
    step=max(1.0,dur/64) if max_stills is not None else 1.0
    try:
        for t in np.arange(margin,max(margin,dur-margin),step):
            f=get_frame(cap,float(t)); a=get_frame(cap,float(t)-.25); b=get_frame(cap,float(t)+.25)
            if f is None or a is None or b is None or min(f.shape[:2])<540: continue
            drift=max(np.mean(abs(thumb(f)-thumb(a))),np.mean(abs(thumb(f)-thumb(b))))
            score=rank(f)
            if score<0 or drift>16 or border_fraction(f)>.035: continue
            candidates.append((score-drift*.035,float(t),dhash(f)))
        chosen=[]
        for score,t,h in sorted(candidates,reverse=True):
            if near(h,hashes) or any(abs(t-z[0])<2 for z in chosen): continue
            f=get_frame(cap,t)
            if f is None: continue
            # Encode native pixels; never add AI detail or upscale.
            ok,j=cv2.imencode(".jpg",f,[cv2.IMWRITE_JPEG_QUALITY,94])
            if not ok: continue
            chosen.append((t,h,j.tobytes(),[int(f.shape[1]),int(f.shape[0])],score));hashes.append(h)
            if max_stills is not None and len(chosen)>=max_stills: break
        return sorted(chosen)
    finally: cap.release()
def reconcile_existing(video, photo_prefix, existing):
    """Recover exact source timestamps independently of global deduplication.
    Never overwrite a historical JPEG or claim a perceptual match is exact.
    """
    wanted={}
    for k in sorted(existing):
        b=get(PRIVATE,k,limit=16*1024*1024)
        sha=digest(b)
        if k!=photo_prefix+"frame-"+sha+".jpg":
            raise RuntimeError("existing jpg checksum mismatch")
        wanted[sha]=b
    cap=cv2.VideoCapture(str(video))
    if not cap.isOpened(): raise RuntimeError("recovery decode failed")
    found=[]
    try:
        fps=cap.get(cv2.CAP_PROP_FPS); n=cap.get(cv2.CAP_PROP_FRAME_COUNT)
        if not fps or not n: raise RuntimeError("recovery duration unavailable")
        dur=n/fps; margin=min(7,max(2,dur*.13))
        # Historical and current time grids; exact bytes, not a visual guess.
        times=sorted(set(float(t) for step in (1.0,max(1.0,dur/64))
                         for t in np.arange(margin,max(margin,dur-margin),step)))
        for t in times:
            f=get_frame(cap,t)
            if f is None: continue
            ok,j=cv2.imencode(".jpg",f,[cv2.IMWRITE_JPEG_QUALITY,94])
            if not ok: continue
            b=j.tobytes(); sha=digest(b)
            if sha not in wanted: continue
            if b!=wanted[sha]: raise RuntimeError("existing jpg byte mismatch")
            found.append((t,dhash(f),b,[int(f.shape[1]),int(f.shape[0])],rank(f)))
            del wanted[sha]
            if not wanted: break
        if wanted: raise RuntimeError(f"source reconciliation: {len(found)}/{len(existing)} exact JPEG matches; originals retained")
        return sorted(found)
    finally: cap.release()

def verified_photo_hash(k, expected):
    """Retry invalid downloads; never accept an unverified or undecodable JPG."""
    if not re.fullmatch(r"[0-9a-f]{64}",expected or ""):
        raise RuntimeError("existing jpg has no trusted checksum: "+k)
    last_error="unknown"
    for attempt in range(3):
        b=get(PRIVATE,k,limit=16*1024*1024)
        if digest(b)!=expected:
            last_error="checksum mismatch"
        elif not b.startswith(b"\xff\xd8") or not b.endswith(b"\xff\xd9"):
            last_error="invalid JPEG markers"
        else:
            f=cv2.imdecode(np.frombuffer(b,dtype=np.uint8),cv2.IMREAD_COLOR)
            if f is not None:
                return dhash(f)
            try:
                # A second independent decoder is permitted only after SHA check.
                with Image.open(io.BytesIO(b)) as im:
                    if im.format!="JPEG": raise ValueError("not JPEG")
                    im.load()
                    f=cv2.cvtColor(np.array(im.convert("RGB")),cv2.COLOR_RGB2BGR)
                return dhash(f)
            except (OSError,ValueError,cv2.error) as e:
                last_error="both decoders failed: "+type(e).__name__
        print(f"PHOTO_READ_RETRY {attempt+1}/3 {k} {last_error}",flush=True)
        if attempt<2: time.sleep(2**(attempt+1))
    raise RuntimeError(f"existing jpg failed verification: {k} ({last_error})")

def prior_hashes():
    tasks={}; hashes=[]
    # Validate each referenced immutable photo once; use bounded concurrent
    # reads to reduce wall time without trusting cached hashes or skipping SHA.
    for p in (PREFIX+"index/",PREFIX+"details-index/"):
        for o in list_prefix(PRIVATE,p):
            if not o["key"].endswith(".json"): continue
            doc=json.loads(get(PRIVATE,o["key"],limit=8*1024*1024))
            for x in doc.get("items",[]):
                photo=x.get("objects",{}).get("photo",{})
                k=x.get("key") or photo.get("key")
                if not k or not k.startswith(PREFIX) or not k.endswith(".jpg"): continue
                expected=x.get("sha256") if x.get("key") else photo.get("sha256")
                if k in tasks and tasks[k]!=expected:
                    raise RuntimeError("conflicting archived photo checksum: "+k)
                tasks[k]=expected
    print(f"PREFLIGHT_START={len(tasks)} workers=4",flush=True)
    with ThreadPoolExecutor(max_workers=4) as executor:
        for i,h in enumerate(executor.map(lambda pair: verified_photo_hash(*pair),tasks.items()),1):
            hashes.append(h)
            if i%100==0: print(f"PREFLIGHT_PROGRESS={i}/{len(tasks)}",flush=True)
    print(f"PREFLIGHT_VERIFIED={len(tasks)}",flush=True)
    return hashes

def main():
    if not TOKEN: raise RuntimeError("existing secret absent")
    if meta(PRIVATE,"domains/managed").get("enabled") is not False or meta(PRIVATE,"domains/custom").get("domains")!=[]: raise RuntimeError("privacy not confirmed")
    # Ordered, explicitly staged verified sources only; never discover unapproved media.
    base=Path("queue/artvision-photo-extraction-batch-20261202.json")
    plans=[base]+sorted(p for p in base.parent.glob("artvision-photo-extraction-batch-*.json") if p!=base)
    # Preserve the original selection algorithm for the interrupted legacy lot.
    # Its existing immutable JPGs must be reconciled, not silently regenerated.
    legacy_sources={row["sha256"] for row in json.loads(base.read_text())["sources"]}
    pending=[]; seen=set()
    for plan_path in plans:
        for row in json.loads(plan_path.read_text())["sources"]:
            sha=row.get("sha256","")
            if not re.fullmatch(r"[0-9a-f]{64}",sha): raise RuntimeError("verified source hash required")
            if sha in seen: continue
            seen.add(sha)
            index=PREFIX+"details-index/video-"+sha+".json"
            st,old=req(PRIVATE,keypath(index),limit=4*1024*1024)
            if st==200:
                if json.loads(old).get("source_sha256")!=sha: raise RuntimeError("existing index conflict")
                continue
            if st!=404: raise RuntimeError("index HTTP "+str(st))
            pending.append(row)
    if not pending:
        print("QUEUE_EMPTY: no new verified videos; no photo generation or upload",flush=True)
        return
    out=Path("photo-extraction-receipts");out.mkdir(exist_ok=True)
    hashes=prior_hashes(); receipts=[]
    print(f"QUEUE_PENDING={len(pending)}; batch limit=5 videos; adaptive still count (no minimum)",flush=True)
    with tempfile.TemporaryDirectory() as td:
        for row in pending[:5]:
            receipt={"video":row["key"],"status":"pending","frames":0}
            try:
                raw=get(row["bucket"],row["key"])
                source_sha=digest(raw)
                if len(raw)!=row["bytes"] or (row.get("sha256") and row["sha256"]!=source_sha): raise RuntimeError("source integrity")
                slug=re.sub(r"[^a-z0-9-]+","-",row["id"].lower()).strip("-")
                if not slug: raise RuntimeError("source ID")
                index=PREFIX+"details-index/video-"+source_sha+".json"
                st,old=req(PRIVATE,keypath(index),limit=4*1024*1024)
                if st==200:
                    manifest=json.loads(old)
                    if manifest.get("source_sha256")!=source_sha: raise RuntimeError("existing index conflict")
                    receipt.update(status="already_indexed" if manifest["items"] else "no_candidate_review_required",frames=len(manifest["items"]));receipts.append(receipt);continue
                if st!=404: raise RuntimeError("index HTTP "+str(st))
                path=Path(td)/"input.mp4";path.write_bytes(raw);del raw
                trial_hashes=list(hashes)
                # All qualifying distinct candidates from new sources, no quota.
                # The legacy selection is reproduced solely to recover its catalog.
                limit=7 if source_sha in legacy_sources else None
                items=[]
                photo_prefix=PREFIX+"details/video/"+slug+"/"
                existing={o["key"] for o in list_prefix(PRIVATE,photo_prefix) if o["key"].endswith(".jpg")}
                recovered=reconcile_existing(path,photo_prefix,existing) if existing else []
                # Recovery is independent of deduplication; retain existing bytes.
                trial_hashes.extend(h for _,h,_,_,_ in recovered)
                results=recovered+extract(path,trial_hashes,max_stills=limit)
                expected={photo_prefix+"frame-"+digest(b)+".jpg" for _,_,b,_,_ in results}
                if not existing.issubset(expected): raise RuntimeError("existing stills differ; reconciliation incomplete")
                for t,h,b,dims,score in results:
                    sha=digest(b);k=PREFIX+"details/video/"+slug+"/frame-"+sha+".jpg"
                    write_verified(k,b)
                    items.append({"id":sha,"key":k,"sha256":sha,"source_sha256":source_sha,"source_video":row["key"],"timestamp_seconds":round(t,3),"accession":"video-"+slug,"artist":row["artist"],"work":row["title"],"title":"Fotogramma "+f"{t:.1f} s","output_dimensions":dims,"role":"pending","reason":"Fotogramma reale del video; ranking tecnico e leggibilità in miniatura, non ancora giudizio artistico. Verificare composizione, scritte e fedeltà.","license":"REVIEW_PENDING","publish_enabled":False,"state":"HOLD_VISUAL_AND_PUBLICATION_QA","dhash":f"{h:016x}","technical_rank":round(float(score),3),"social_impact_score":None,"editorial_review":"pending"})
                manifest={"schema":"artvision-video-stills-v1","source_sha256":source_sha,"source_video":row["key"],"items":items,"publish_enabled":False}
                write_verified(index,json.dumps(manifest,ensure_ascii=False,sort_keys=True).encode("utf-8"))
                hashes=trial_hashes
                receipt.update(status="indexed" if items else "no_candidate_review_required",frames=len(items),recovered_frames=len(recovered),new_frames=len(items)-len(recovered),index=index,source_sha256=source_sha)
            except Exception as e:
                receipt.update(status="blocked",error=str(e)[:180])
            receipts.append(receipt)
            print(json.dumps(receipt,ensure_ascii=False),flush=True)
    (out/"report.json").write_text(json.dumps(receipts,indent=2,ensure_ascii=False))
    if any(x["status"]=="blocked" for x in receipts): raise SystemExit(1)
if __name__=="__main__": main()
