#!/usr/bin/env python3
"""Private editorial contact sheets; no changes to source photos or manifests."""
import io, json, re, time
from PIL import Image, ImageOps, ImageDraw
from artvision_photo_extract_private_v1 import PRIVATE, PREFIX, meta, list_prefix, get, digest, write_verified

PRIORITY=("fca5276b358c75c0b9ab08a01f97b6066f0172e8118f488f0bab5c33a11db271","fd49346bb830556ff5a3b97c8c50d7d9fde08f62def33553d2b15232b6cd79b0","1ff6aeac548bd17245781da5d18f5bd31e8466e911e49444f90fb03a318a3d9d","1d6f535829f60050c6167548fe674f664bdc2011abd4ce3ef217fcd10e44488d","f6c77d4df18e99aa0620bdaa117e209cfe067bf72422925f038f18d208d79ed9","002d9ad58bb5038773aa5b48679126f9d061b284950f1470dfc7429f910de3a8","5b60f33e617343df9f76c587499dc6751a8db679d964fc3a5095dd42ed988801")
def sheet(rows):
    canvas=Image.new("RGB",(480, 176*((len(rows)+2)//3)),(24,24,24))
    draw=ImageDraw.Draw(canvas)
    for i,(label,b) in enumerate(rows):
        im=Image.open(io.BytesIO(b)).convert("RGB")
        im=ImageOps.contain(im,(154,150),Image.Resampling.LANCZOS)
        x=(i%3)*160+(160-im.width)//2
        y=(i//3)*176
        canvas.paste(im,(x,y))
        draw.text(((i%3)*160+5,y+153),label,fill="white")
    buf=io.BytesIO()
    canvas.save(buf,"JPEG",quality=75,optimize=True)
    return buf.getvalue()

def review_source(TARGET):
    if meta(PRIVATE,"domains/managed").get("enabled") is not False or meta(PRIVATE,"domains/custom").get("domains")!=[]:
        raise RuntimeError("privacy not confirmed")
    key=PREFIX+"details-index/video-"+TARGET+".json"
    doc=json.loads(get(PRIVATE,key,limit=4*1024*1024))
    if doc.get("source_sha256")!=TARGET or doc.get("publish_enabled") is not False:
        raise RuntimeError("source mismatch or unexpected publication state")
    rows=[]; mapping=[]
    items=sorted(doc["items"],key=lambda x:x["timestamp_seconds"])
    for i,item in enumerate(items,1):
        k=item["key"]
        if not k.startswith(PREFIX+"details/video/"): raise RuntimeError("unexpected photo location")
        b=get(PRIVATE,k,limit=16*1024*1024)
        if digest(b)!=item["sha256"]: raise RuntimeError("photo checksum mismatch")
        rows.append((f'{i:02d} / {item["timestamp_seconds"]:.1f}s',b))
        mapping.append({"number":i,"sha256":item["sha256"],"timestamp_seconds":item["timestamp_seconds"],"key":k})
    base=PREFIX+"editorial-v3/contact-sheets/"+TARGET+"/"
    pages=[]
    for start in range(0,len(rows),6):
        b=sheet(rows[start:start+6])
        k=base+f"page-{start//6+1:02d}-"+digest(b)+".jpg"
        write_verified(k,b); pages.append({"key":k,"sha256":digest(b),"numbers":[start+1,min(start+6,len(rows))]})
    manifest={"source_sha256":TARGET,"source_video":doc["source_video"],"publish_enabled":False,"state":"HOLD_VISUAL_QA","pages":pages,"items":mapping}
    b=json.dumps(manifest,sort_keys=True).encode()
    write_verified(base+"contact-index-"+digest(b)+".json",b)
    print(f"CONTACT_SHEETS={len(pages)} CANDIDATES={len(rows)}",flush=True)
def main():
    if meta(PRIVATE,"domains/managed").get("enabled") is not False or meta(PRIVATE,"domains/custom").get("domains")!=[]:
        raise RuntimeError("privacy not confirmed")
    prefix=PREFIX+"editorial-v3/contact-sheets/"
    completed=set()
    for obj in list_prefix(PRIVATE,prefix):
        m=re.fullmatch(re.escape(prefix)+r"([0-9a-f]{64})/contact-index-[0-9a-f]{64}\.json",obj["key"])
        if m: completed.add(m.group(1))
    candidates=[]
    for obj in list_prefix(PRIVATE,PREFIX+"details-index/video-"):
        m=re.fullmatch(re.escape(PREFIX)+r"details-index/video-([0-9a-f]{64})\.json",obj["key"])
        if m and m.group(1) not in completed:
            candidates.append((m.group(1),obj.get("last_modified","")))
    candidates.sort(key=lambda x:(PRIORITY.index(x[0]) if x[0] in PRIORITY else len(PRIORITY),x[1],x[0]))
    attempts=0; successes=0; failures=[]
    started=time.monotonic()
    for target,_ in candidates:
        if attempts>=30 or successes>=20 or time.monotonic()-started>=23*60: break
        attempts+=1
        try:
            # Empty manifests intentionally get an empty contact index: not an approval.
            review_source(target)
            successes+=1
        except Exception as e:
            failures.append({"source_sha256":target,"error":str(e)[:300]})
            print("CONTACT_SOURCE_HOLD "+json.dumps(failures[-1]),flush=True)
    print(json.dumps({"pending_before":len(candidates),"attempted":attempts,"completed_contact_indexes":successes,"failures":failures,"publication_enabled":False}),flush=True)
    if failures: raise SystemExit(1)
if __name__=="__main__":
    main()
