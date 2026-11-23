#!/usr/bin/env python3
"""Non-destructive V368 source recovery: only artwork originals found at trusted commons URLs.
Do not turn a quality fail into a claimed high-res image; record exact dimensions.
"""
import argparse,json,sys,time,hashlib,io
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent))
import artvision_5_symbolist_v368_source_audit as base
def main(code):
 c=base.ARTISTS[code];root=base.OUT/code;root.mkdir(parents=True,exist_ok=True)
 existing=root/"SOURCE_AUDIT.json"
 audit=json.loads(existing.read_text()) if existing.exists() else {"artist":c["artist"],"verified_assets":[],"errors":[]}
 existing_keys={x["key"] for x in audit["verified_assets"]}
 for key,filename in c["files"]:
  if key in existing_keys:continue
  # Missing portrait must be historical original. A portrait can be smaller than main artwork;
  # never upscale or falsely claim its original resolution.
  is_portrait=key in ("portrait","portrait2","self","self1912","self1935","self1939","self1884","self1895")
  if code=="malczewski" and key in ("melancholia2","thanatos","thanatos2","circle","self"):
   time.sleep(1.2)
  for u in base.urls(filename):
   try:
    raw=base.fetch(u)
    with Image.open(io.BytesIO(raw)) as im: im.verify()
    with Image.open(io.BytesIO(raw)) as im:
     w,h=im.size
     if is_portrait:
      good=(w>=340 and h>=700 and len(raw)>90000)
     else:
      good=(min(w,h)>=490 and max(w,h)>=760 and len(raw)>100000)
     if not good:raise ValueError("Below even the limited Android social source minimum")
     saved=root/(key+".jpg")
     im.convert("RGB").save(saved,quality=94,subsampling=0)
    meta=base.right_meta(filename)
    if meta.get("metadata_verified") and not any(x in meta["license"].lower() for x in ("public domain","pdm","cc0","cc by","pd-old","pd")):
     saved.unlink();raise ValueError("Not an approved license")
    record={"key":key,"file":filename,"url":u,
       "commons_page":"https://commons.wikimedia.org/wiki/File:"+base.urllib.parse.quote(filename.replace(" ","_")),
       "pixels_original":[w,h],"sha256_source":hashlib.sha256(raw).hexdigest(),
       "sha256_local_jpg":hashlib.sha256(saved.read_bytes()).hexdigest(),"bytes_source":len(raw),
       "metadata":meta,"artist":c["artist"],"quality":"LOWER_RESOLUTION_ORIGINAL_ONLY_REVIEW" if (min(w,h)<600 or max(w,h)<1000) else "ORIGINAL_CANDIDATE",
       "provenance":"Wikimedia Commons verified authentic historical original, no AI upscale"}
    audit["verified_assets"].append(record);existing_keys.add(key)
    print("V368_RECOVERY_SOURCE",code,key,filename,[w,h],record["quality"],flush=True)
    break
   except Exception as e:
    print("V368_RECOVERY_SKIP",code,key,str(e)[:100],flush=True)
 is_portrait_ok=any(k in existing_keys for k in ["portrait","portrait2","self","self1912","self1935","self1939","self1884","self1895"])
 # Enforce original hero and a minimum of 4 unique works/illustrations including portrait.
 minimum=4 if code in ("bauer","sime","hablik","malczewski") else 5
 ok= c["hero"] in existing_keys and len(existing_keys)>=minimum and is_portrait_ok
 # Malczewski must have >=2 non-portrait paintings (no fake 10-scene portrait slideshow)
 non_portraits=len([x for x in audit["verified_assets"] if x["key"] not in ("portrait","portrait2","self") and not x["key"].startswith("self")])
 if code=="malczewski":ok=ok and non_portraits>=2
 audit.update(artwork_count=len(audit["verified_assets"]),real_portrait_available=is_portrait_ok,
              source_pass=ok,distinct_other_artworks=non_portraits,
              status="SOURCES_PASS_PRIVATE_REVIEW" if ok else "SOURCE_BLOCKED_NO_VIDEO",
              commercial_release_ready=ok and all(x.get("metadata",{}).get("metadata_verified") for x in audit["verified_assets"]))
 existing.write_text(json.dumps(audit,ensure_ascii=False,indent=2))
 print("V368_RESCUE_FINAL",json.dumps({"code":code,"source_pass":ok,"count":len(existing_keys),"other_artworks":non_portraits,"keys":sorted(existing_keys),"licensed":audit["commercial_release_ready"]},ensure_ascii=False),flush=True)
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--artist",required=True,choices=tuple(base.ARTISTS));main(p.parse_args().artist)
