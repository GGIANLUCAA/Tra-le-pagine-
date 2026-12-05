#!/usr/bin/env python3
"""Read-only diagnostic of empty extraction results; never changes photo catalog."""
import json, tempfile
from pathlib import Path
from collections import Counter
import cv2
import numpy as np
from artvision_photo_extract_private_v1 import PRIVATE, PREFIX, meta, get, digest, get_frame, thumb, rank, border_fraction, dhash, near, prior_hashes, write_verified, list_prefix
from artvision_photo_editorial_contact_v3 import sheet

def main():
    if meta(PRIVATE,"domains/managed").get("enabled") is not False or meta(PRIVATE,"domains/custom").get("domains")!=[]: raise RuntimeError("privacy not confirmed")
    # Only inspect verified queued sources with an existing empty canonical index.
    # Completed diagnostic reports are immutable and are never regenerated.
    prefix=PREFIX+"editorial-v3/empty-diagnostics/"
    done={o["key"][len(prefix):].split("/")[0] for o in list_prefix(PRIVATE,prefix) if "/report-" in o["key"] and o["key"].endswith(".json")}
    index_prefix=PREFIX+"details-index/video-"
    indexed={o["key"][len(index_prefix):-5] for o in list_prefix(PRIVATE,index_prefix) if o["key"].endswith(".json")}
    rows={}
    for path in sorted(Path("queue").glob("artvision-photo-extraction-batch-*.json")):
        for row in json.loads(path.read_text())["sources"]:
            sha=row["sha256"]
            if sha not in done and sha in indexed:
                rows.setdefault(sha,row)
    candidates=[]
    for sha,row in sorted(rows.items(),key=lambda x:x[1]["bytes"]):
        doc=json.loads(get(PRIVATE,index_prefix+sha+".json"))
        if doc.get("source_sha256")!=sha: raise RuntimeError("index mismatch")
        if not doc["items"]: candidates.append(row)
        if len(candidates)>=2: break
    if not candidates:
        print("EMPTY_DIAGNOSTIC_QUEUE_EMPTY",flush=True)
        return
    hashes,isolated,total=prior_hashes()
    if isolated:
        print("DIAGNOSTIC_HOLD_INCOMPLETE_DEDUP",flush=True)
        return
    with tempfile.TemporaryDirectory() as td:
        for row in candidates:
            sha=row["sha256"]
            doc=json.loads(get(PRIVATE,PREFIX+"details-index/video-"+sha+".json"))
            if doc["source_sha256"]!=sha: raise RuntimeError("index mismatch")
            if doc["items"]: continue
            raw=get(row["bucket"],row["key"])
            if len(raw)!=row["bytes"] or digest(raw)!=sha: raise RuntimeError("source integrity")
            p=Path(td)/"source.mp4";p.write_bytes(raw);del raw
            cap=cv2.VideoCapture(str(p))
            if not cap.isOpened(): raise RuntimeError("decode failed")
            fps=cap.get(cv2.CAP_PROP_FPS); n=cap.get(cv2.CAP_PROP_FRAME_COUNT)
            if fps<=0 or n<=0: raise RuntimeError("invalid duration")
            dur=n/fps; margin=min(7,max(2,dur*.13)); counts=Counter(); samples=[]
            try:
                for t in np.arange(margin,max(margin,dur-margin),max(1.0,(dur-2*margin)/120)):
                    counts["sampled"]+=1
                    f=get_frame(cap,float(t)); a=get_frame(cap,float(t)-.25); b=get_frame(cap,float(t)+.25)
                    if f is None or a is None or b is None: counts["decode_failure"]+=1; continue
                    if min(f.shape[:2])<540: counts["small"]+=1; continue
                    drift=max(np.mean(abs(thumb(f)-thumb(a))),np.mean(abs(thumb(f)-thumb(b))))
                    score=rank(f); border=border_fraction(f)
                    if score<0: counts["rank_reject"]+=1
                    if drift>16: counts["motion_reject"]+=1
                    if border>.035: counts["border_reject"]+=1
                    if score>=0 and drift<=16 and border<=.035:
                        counts["technical_pass"]+=1
                        if near(dhash(f),hashes): counts["global_near"]+=1
                        else: counts["distinct_pass"]+=1
                for i,t in enumerate(np.linspace(dur*.15,dur*.85,6),1):
                    f=get_frame(cap,float(t))
                    if f is None: continue
                    ok,j=cv2.imencode(".jpg",f,[cv2.IMWRITE_JPEG_QUALITY,90])
                    if ok: samples.append((f"{i:02d} / {t:.1f}s",j.tobytes()))
            finally: cap.release()
            base=PREFIX+"editorial-v3/empty-diagnostics/"+sha+"/"
            report={"source_video":row["key"],"source_sha256":sha,"duration":dur,"counts":dict(counts),"sampling":"bounded diagnostic, at most approximately 120 timepoints","publish_enabled":False,"state":"HOLD_DIAGNOSTIC_ONLY"}
            if samples:
                data=sheet(samples);key=base+"sheet-"+digest(data)+".jpg";write_verified(key,data);report["sheet_key"]=key
            data=json.dumps(report,sort_keys=True).encode();write_verified(base+"report-"+digest(data)+".json",data)
            print(json.dumps(report),flush=True)
if __name__=="__main__": main()
