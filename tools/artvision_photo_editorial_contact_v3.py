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

def review_source(target,key,doc):
    if meta(PRIVATE,"domains/managed").get("enabled") is not False or meta(PRIVATE,"domains/custom").get("domains")!=[]:
        raise RuntimeError("privacy not confirmed")
    if doc.get("publish_enabled") is not False:
        raise RuntimeError("unexpected publication state")
    if key.endswith("/video-"+target+".json") and doc.get("source_sha256")!=target:
        raise RuntimeError("source mismatch")
    rows=[]; mapping=[]; pages=[]
    items=sorted(doc["items"],key=lambda x: (x.get("timestamp_seconds") is None,x.get("timestamp_seconds") or 0))
    base=PREFIX+"editorial-v3/contact-sheets/"+target+"/"
    def flush():
        if not rows:return
        b=sheet(rows); k=base+f"page-{len(pages)+1:02d}-"+digest(b)+".jpg"
        write_verified(k,b); pages.append({"key":k,"sha256":digest(b),"numbers":[len(mapping)-len(rows)+1,len(mapping)]});rows.clear()
    for i,item in enumerate(items,1):
        k=item["key"]
        if not k.startswith(PREFIX+"details/") or not k.endswith(".jpg") or ".." in k.split("/"):
            raise RuntimeError("unexpected photo location")
        b=get(PRIVATE,k,limit=16*1024*1024)
        if digest(b)!=item["sha256"]: raise RuntimeError("photo checksum mismatch")
        t=item.get("timestamp_seconds")
        label=f"{i:02d} / {t:.1f}s" if isinstance(t,(int,float)) else f"{i:02d} / source"
        rows.append((label,b))
        mapping.append({"number":i,"sha256":item["sha256"],"timestamp_seconds":t,"key":k})
        if len(rows)==6:flush()
    flush()
    manifest={"source_sha256":doc.get("source_sha256"),"source_video":doc.get("source_video"),"manifest_ref":key,"group_id":target,"publish_enabled":False,"state":"HOLD_VISUAL_QA","pages":pages,"items":mapping}
    b=json.dumps(manifest,sort_keys=True).encode()
    write_verified(base+"contact-index-"+digest(b)+".json",b)
    print(f"CONTACT_SHEETS={len(pages)} CANDIDATES={len(mapping)} GROUP={target}",flush=True)

def main():
    if meta(PRIVATE,"domains/managed").get("enabled") is not False or meta(PRIVATE,"domains/custom").get("domains")!=[]:
        raise RuntimeError("privacy not confirmed")
    prefix=PREFIX+"editorial-v3/contact-sheets/"
    completed=set()
    for obj in list_prefix(PRIVATE,prefix):
        m=re.fullmatch(re.escape(prefix)+r"((?:recovery-)?[0-9a-f]{64})/contact-index-[0-9a-f]{64}\.json",obj["key"])
        if m: completed.add(m.group(1))
    candidates=[];failures=[];started=time.monotonic()
    for obj in list_prefix(PRIVATE,PREFIX+"details-index/"):
        key=obj["key"]
        m=re.fullmatch(re.escape(PREFIX)+r"details-index/(?:video-)?((?:recovery-)?[0-9a-f]{64})\.json",key)
        if not m or m.group(1) in completed:continue
        target=m.group(1)
        try:
            doc=json.loads(get(PRIVATE,key,limit=4*1024*1024))
            if not isinstance(doc.get("items"),list) or doc.get("publish_enabled") is not False:
                raise RuntimeError("unrecognized manifest")
            candidates.append((target,key,doc))
        except Exception as e:
            failures.append({"source_sha256":target,"error":str(e)[:300]})
    candidates.sort(key=lambda x:(-len(x[2]["items"]),x[0]))
    attempts=0;successes=0
    for target,key,doc in candidates:
        if time.monotonic()-started>=25*60:break
        attempts+=1
        try:
            review_source(target,key,doc);successes+=1
        except Exception as e:
            failures.append({"source_sha256":target,"error":str(e)[:300]})
            print("CONTACT_SOURCE_HOLD "+json.dumps(failures[-1]),flush=True)
    print(json.dumps({"pending_before":len(candidates),"attempted":attempts,"completed_contact_indexes":successes,"failures":failures,"publication_enabled":False}),flush=True)
    if failures: raise SystemExit(1)
if __name__=="__main__":
    main()
