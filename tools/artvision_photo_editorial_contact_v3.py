#!/usr/bin/env python3
"""Private editorial contact sheets; no changes to source photos or manifests."""
import io, json, re
from PIL import Image, ImageOps, ImageDraw
from artvision_photo_extract_private_v1 import PRIVATE, PREFIX, meta, list_prefix, get, digest, write_verified

PRIORITY=("274e6445e96b7bf83acf3ff27d3e59349a0227894a7fe96f13e1ed530aae2bcb","ec6743e06b3500a2c36ee9fa6b65ee1b0b30427da59c05cfe9d818867293ab9e","fffe087c5af105da5b41ad02c0844946e6542ddcbf1ae6fa6cffb45256cfc52c")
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
    for target,_ in candidates:
        if attempts>=6 or successes>=3: break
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
