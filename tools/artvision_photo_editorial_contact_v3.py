#!/usr/bin/env python3
"""Private editorial contact sheets; no changes to source photos or manifests."""
import io, json
from PIL import Image, ImageOps, ImageDraw
from artvision_photo_extract_private_v1 import PRIVATE, PREFIX, meta, list_prefix, get, digest, write_verified

TARGETS=("1b34f74bb9903a24b19b7c72be1416a74ae0836ab9987a8e0448a2e5237b4936","b61c277b90e275c7b09ef3fea9b56dbd334983be0842f435a2593ebf610ea3d9")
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
if __name__=="__main__":
    for target in TARGETS:
        review_source(target)
