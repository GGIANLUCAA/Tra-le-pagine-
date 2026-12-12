#!/usr/bin/env python3
"""Bounded private thumbnail pilot. Never modify originals or publish."""
import argparse, io, json, re
from PIL import Image, ImageOps
from artvision_photo_extract_private_v1 import PRIVATE, PREFIX, meta, get, digest, write_verified, list_prefix

def thumbnail(raw, expected):
    if digest(raw)!=expected: raise ValueError("original checksum mismatch")
    with Image.open(io.BytesIO(raw)) as im:
        if im.format!="JPEG": raise ValueError("not JPEG")
        im.load()
        im=ImageOps.exif_transpose(im).convert("RGB")
        im.thumbnail((480,480),Image.Resampling.LANCZOS)
        out=io.BytesIO()
        im.save(out,format="JPEG",quality=78,optimize=True,progressive=True)
        data=out.getvalue()
    with Image.open(io.BytesIO(data)) as check:
        check.load()
        if max(check.size)>480: raise ValueError("thumbnail too large")
    return data

def selftest():
    im=Image.new("RGB",(1080,1920),(90,125,155))
    b=io.BytesIO();im.save(b,format="JPEG",quality=94)
    raw=b.getvalue()
    t=thumbnail(raw,digest(raw))
    with Image.open(io.BytesIO(t)) as x:
        assert x.size==(270,480)
    try: thumbnail(raw,"0"*64)
    except ValueError: pass
    else: raise AssertionError("incorrect SHA accepted")
    print("SELFTEST_OK")

def pilot(write=False,limit=24):
    if not 1<=limit<=160: raise ValueError('bounded pilot limit')
    if meta(PRIVATE,"domains/managed").get("enabled") is not False or meta(PRIVATE,"domains/custom").get("domains")!=[]: raise RuntimeError("privacy not confirmed")
    root=PREFIX+"editorial/by-manifest/"
    entries=sorted(list_prefix(PRIVATE,root),key=lambda x:x.get("last_modified",""),reverse=True)
    records=[];seen=set()
    existing={x['key'] for x in list_prefix(PRIVATE,PREFIX+'thumbnails/v1/480/')}
    for entry in entries:
        side=json.loads(get(PRIVATE,entry["key"],limit=2*1024*1024))
        manifest=side.get("manifest_ref","")
        if not re.fullmatch(r"image-studio/v1/details-index/video-[a-f0-9]{64}\.json",manifest): continue
        doc=json.loads(get(PRIVATE,manifest,limit=4*1024*1024))
        for row in doc.get("items",[]):
            sha=row.get("sha256",""); key=row.get("key","")
            if sha in seen or not re.fullmatch("[a-f0-9]{64}",sha): continue
            if side.get("reviews",{}).get(sha,{}).get("state") not in ("candidate","approved"): continue
            if not re.fullmatch(r"image-studio/v1/details/video/[a-z0-9-]+/frame-"+sha+r"\.jpg",key): continue
            seen.add(sha)
            target=PREFIX+'thumbnails/v1/480/'+sha+'.jpg'
            if target in existing: continue
            raw=get(PRIVATE,key,limit=16*1024*1024)
            thumb=thumbnail(raw,sha)
            if len(thumb)>=len(raw): continue
            target=PREFIX+"thumbnails/v1/480/"+sha+".jpg"
            if write: write_verified(target,thumb)
            records.append({"sha":sha,"original_bytes":len(raw),"thumbnail_bytes":len(thumb),"written":write})
            if len(records)>=limit: break
        if len(records)>=limit: break
    if not records: raise RuntimeError("no eligible candidates")
    print(json.dumps({"count":len(records),"original_bytes":sum(x["original_bytes"] for x in records),"thumbnail_bytes":sum(x["thumbnail_bytes"] for x in records),"written":write,"originals_changed":0,"publish":False},sort_keys=True))

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--self-test",action="store_true");p.add_argument("--write",action="store_true");p.add_argument("--limit",type=int,default=24)
    args=p.parse_args()
    if args.self_test: selftest()
    else: pilot(args.write,args.limit)
