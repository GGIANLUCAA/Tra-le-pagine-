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
MAX_MASTER=640*1024*1024
MASTER_CHUNK=1024*1024
def digest(b): return hashlib.sha256(b).hexdigest()
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**k): return None
TRANSIENT_HTTP={408,429,500,502,503,504}
def req(bucket,path,method="GET",body=None,limit=MAX,read_attempts=4,timeout=100):
    url=ROOT+bucket+"/"+path
    headers={"Authorization":"Bearer "+TOKEN,"User-Agent":"ArtVision-Private-Stills/1.0"}
    if body is not None: headers["Content-Type"]="application/octet-stream"
    # Retry only safe reads. Never replay a possibly committed immutable PUT.
    attempts=read_attempts if method=="GET" else 1
    for attempt in range(attempts):
        r=urllib.request.Request(url,method=method,headers=headers,data=body)
        try:
            with urllib.request.build_opener(NoRedirect()).open(r,timeout=timeout) as f:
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
class MasterIntegrityError(RuntimeError):
    pass

def download_large_master(row, path):
    """Bounded disk streaming, full SHA and exact bytes before decoding."""
    expected=row["sha256"]
    size=row["bytes"]
    if not isinstance(size,int) or isinstance(size,bool) or not 0<size<=MAX_MASTER:
        raise MasterIntegrityError("master size outside permitted bound")
    if not re.fullmatch(r"[0-9a-f]{64}",expected or ""):
        raise MasterIntegrityError("verified source hash required")
    if row["bucket"] not in (VIDEO,PRIVATE):
        raise MasterIntegrityError("unexpected source bucket")
    url=ROOT+row["bucket"]+"/"+keypath(row["key"])
    part=path.with_suffix(".part")
    path.unlink(missing_ok=True)
    for attempt in range(3):
        part.unlink(missing_ok=True)
        try:
            request=urllib.request.Request(url,method="GET",headers={"Authorization":"Bearer "+TOKEN,"User-Agent":"ArtVision-Private-Stills/1.0"})
            deadline=time.monotonic()+180
            count=0
            with urllib.request.build_opener(NoRedirect()).open(request,timeout=30) as f:
                if f.status!=200: raise RuntimeError("master HTTP "+str(f.status))
                h=hashlib.sha256()
                count=0
                with part.open("wb") as out:
                    while True:
                        if time.monotonic()>deadline: raise TimeoutError("master transfer deadline")
                        b=f.read(min(MASTER_CHUNK,size-count+1))
                        if not b: break
                        count+=len(b)
                        if count>size: raise MasterIntegrityError("master exceeds expected bytes")
                        h.update(b)
                        out.write(b)
                if count!=size or h.hexdigest()!=expected:
                    raise MasterIntegrityError("master source integrity mismatch")
            part.replace(path)
            print(f"MASTER_STREAM_VERIFIED bytes={count}",flush=True)
            return expected
        except urllib.error.HTTPError as e:
            if e.code not in TRANSIENT_HTTP or attempt==2:
                raise MasterIntegrityError("master HTTP "+str(e.code)) from e
        except (urllib.error.URLError,TimeoutError,ConnectionError,http.client.IncompleteRead,http.client.RemoteDisconnected):
            if attempt==2: raise
        except MasterIntegrityError:
            if attempt==2: raise
            # A local size/hash mismatch can be a transient incomplete transfer.
            # Oversize is never retried; unexpected response is never accepted.
            if count>size: raise
        finally:
            part.unlink(missing_ok=True)
        print(f"MASTER_STREAM_RETRY {attempt+1}/2",flush=True)
        time.sleep(attempt+1)
    raise RuntimeError("master download failed")

def resolve_private_master(row):
    """Resolve an explicitly selected content hash inside the private archive.
    The queue, receipts and immutable index use a safe label, never the locator.
    A match on size or name is not verification: the downloader still checks SHA.
    """
    if row.get("private_sha_lookup") is not True:
        return row
    sha=row.get("sha256","")
    size=row.get("bytes")
    if row.get("bucket")!=PRIVATE or not re.fullmatch(r"[0-9a-f]{64}",sha):
        raise MasterIntegrityError("invalid private source selector")
    if not isinstance(size,int) or isinstance(size,bool) or not 0<size<=MAX_MASTER:
        raise MasterIntegrityError("invalid private source size")
    if not re.fullmatch(r"private-master-[a-z0-9-]+\.mp4",row.get("key","")):
        raise MasterIntegrityError("invalid private source label")
    # Explicit approved hash only; no fallback to another render or bucket.
    prefix="facebook-staging/verified/"
    matches=[o for o in list_prefix(PRIVATE,prefix)
             if re.fullmatch(re.escape(prefix)+r"[a-z0-9-]+/"+sha+r"\.mp4",o.get("key",""))
             and o.get("size")==size]
    if len(matches)!=1:
        raise MasterIntegrityError("private source absent or ambiguous")
    return dict(row,key=matches[0]["key"])

def download_verified_master(row,path):
    row=resolve_private_master(row)
    if row["bytes"]>MAX:
        return download_large_master(row,path)
    raw=get(row["bucket"],row["key"])
    source_sha=digest(raw)
    if len(raw)!=row["bytes"] or row["sha256"]!=source_sha:
        raise MasterIntegrityError("source integrity")
    path.write_bytes(raw)
    return source_sha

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

class IsolatedPhotoError(RuntimeError):
    def __init__(self, key, expected, reason, attempts):
        super().__init__(reason)
        self.record={"key":key,"expected_sha256":expected,"reason":reason,
                     "attempts":attempts,"state":"HOLD_UNVERIFIED_PHOTO"}

def verified_photo_hash(k, expected):
    """At most three bounded reads for one archived JPEG; no unverified hash."""
    if not re.fullmatch(r"[0-9a-f]{64}",expected or ""):
        raise IsolatedPhotoError(k,expected,"no trusted checksum",0)
    last_error="unknown"
    for attempt in range(3):
        try:
            status,b=req(PRIVATE,keypath(k),limit=16*1024*1024,read_attempts=1,timeout=15)
        except (urllib.error.URLError,TimeoutError,ConnectionError,http.client.IncompleteRead,http.client.RemoteDisconnected):
            # Network failures may affect the entire archive, not one object.
            if attempt==2: raise
            time.sleep(attempt+1)
            continue
        if status==404:
            last_error="object not found"
        elif status in TRANSIENT_HTTP:
            if attempt==2: raise RuntimeError("archive read HTTP "+str(status))
            time.sleep(attempt+1)
            continue
        elif status!=200:
            raise RuntimeError("archive read HTTP "+str(status))
        elif digest(b)!=expected:
            last_error="checksum mismatch"
        elif not b.startswith(b"\xff\xd8") or not b.endswith(b"\xff\xd9"):
            last_error="invalid JPEG markers"
        else:
            try:
                f=cv2.imdecode(np.frombuffer(b,dtype=np.uint8),cv2.IMREAD_COLOR)
                if f is not None: return dhash(f)
            except cv2.error:
                pass
            try:
                with Image.open(io.BytesIO(b)) as im:
                    if im.format!="JPEG": raise ValueError("not JPEG")
                    im.load()
                    return dhash(cv2.cvtColor(np.array(im.convert("RGB")),cv2.COLOR_RGB2BGR))
            except (OSError,ValueError,cv2.error) as e:
                last_error="both decoders failed: "+type(e).__name__
        print(f"PHOTO_READ_RETRY {attempt+1}/3 {k} {last_error}",flush=True)
        if attempt<2: time.sleep(attempt+1)
    raise IsolatedPhotoError(k,expected,last_error,3)

def check_archived_photo(pair):
    try:
        return verified_photo_hash(*pair),None
    except IsolatedPhotoError as e:
        return None,e.record

def prior_hashes():
    tasks={}; hashes=[]; isolated=[]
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
        for i,(h,problem) in enumerate(executor.map(check_archived_photo,tasks.items()),1):
            if problem is None: hashes.append(h)
            else:
                isolated.append(problem)
                print("PHOTO_ISOLATED "+json.dumps(problem),flush=True)
            if i%100==0: print(f"PREFLIGHT_PROGRESS={i}/{len(tasks)}",flush=True)
    print(f"PREFLIGHT_VERIFIED={len(hashes)} ISOLATED={len(isolated)}",flush=True)
    return hashes,isolated,len(tasks)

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
    hashes,isolated,total=prior_hashes(); receipts=[]
    (out/"isolated-photos.json").write_text(json.dumps(isolated,indent=2,ensure_ascii=False))
    # Local exceptions only: stop for a widespread integrity incident, not one JPG.
    if len(isolated)>max(1,min(5,total//100)):
        raise RuntimeError("widespread archived photo integrity failure; see private receipts")
    isolated_sha={x["expected_sha256"] for x in isolated if re.fullmatch(r"[0-9a-f]{64}",x["expected_sha256"] or "")}
    print(f"QUEUE_PENDING={len(pending)}; batch limit=5 videos; adaptive still count (no minimum)",flush=True)
    with tempfile.TemporaryDirectory() as td:
        for row in pending[:5]:
            receipt={"video":row["key"],"status":"pending","frames":0}
            try:
                path=Path(td)/"input.mp4"
                source_sha=download_verified_master(row,path)
                slug=re.sub(r"[^a-z0-9-]+","-",row["id"].lower()).strip("-")
                if not slug: raise RuntimeError("source ID")
                index=PREFIX+"details-index/video-"+source_sha+".json"
                st,old=req(PRIVATE,keypath(index),limit=4*1024*1024)
                if st==200:
                    manifest=json.loads(old)
                    if manifest.get("source_sha256")!=source_sha: raise RuntimeError("existing index conflict")
                    receipt.update(status="already_indexed" if manifest["items"] else "no_candidate_review_required",frames=len(manifest["items"]));receipts.append(receipt);continue
                if st!=404: raise RuntimeError("index HTTP "+str(st))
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
                    if sha in isolated_sha and k not in existing:
                        receipt.setdefault("skipped_unverified_exact_matches",[]).append(sha)
                        continue
                    write_verified(k,b)
                    items.append({"id":sha,"key":k,"sha256":sha,"source_sha256":source_sha,"source_video":row["key"],"timestamp_seconds":round(t,3),"accession":"video-"+slug,"artist":row["artist"],"work":row["title"],"title":"Fotogramma "+f"{t:.1f} s","output_dimensions":dims,"role":"pending","reason":"Fotogramma reale del video; ranking tecnico e leggibilità in miniatura, non ancora giudizio artistico. Verificare composizione, scritte e fedeltà.","license":"REVIEW_PENDING","publish_enabled":False,"state":"HOLD_VISUAL_AND_PUBLICATION_QA","dhash":f"{h:016x}","technical_rank":round(float(score),3),"social_impact_score":None,"editorial_review":"pending"})
                manifest={"schema":"artvision-video-stills-v1","source_sha256":source_sha,"source_video":row["key"],"items":items,"publish_enabled":False}
                if isolated:
                    manifest["deduplication_status"]="PARTIAL_ARCHIVE_HOLD"
                    manifest["isolated_archive_photo_count"]=len(isolated)
                write_verified(index,json.dumps(manifest,ensure_ascii=False,sort_keys=True).encode("utf-8"))
                hashes=trial_hashes
                receipt.update(status="indexed" if items else "no_candidate_review_required",frames=len(items),recovered_frames=len(recovered),new_frames=sum(x["key"] not in existing for x in items),source_sha256=source_sha)
                if row.get("private_sha_lookup") is not True: receipt["index"]=index
            except Exception as e:
                # A private locator can appear in an upstream exception; never emit it.
                error=("private source failure: "+type(e).__name__) if row.get("private_sha_lookup") is True else str(e)[:180]
                receipt.update(status="blocked",error=error)
            finally:
                (Path(td)/"input.mp4").unlink(missing_ok=True)
            receipts.append(receipt)
            print(json.dumps(receipt,ensure_ascii=False),flush=True)
    (out/"report.json").write_text(json.dumps(receipts,indent=2,ensure_ascii=False))
    if any(x["status"]=="blocked" for x in receipts): raise SystemExit(1)
if __name__=="__main__": main()
