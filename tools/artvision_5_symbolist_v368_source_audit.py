#!/usr/bin/env python3
"""ArtVision V368: verify actual Commons original images and license metadata before rendering five selected symbolist artists.
No invented museum assets. No generated imagery. Two independent acquisition routes.
"""
from __future__ import annotations
import sys,io,json,time,re,hashlib,urllib.request,urllib.parse
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"output/artvision_v368_source_preflight";OUT.mkdir(parents=True,exist_ok=True)
UA="ArtVision Tra-le-pagine- (gianluca-production/1; rights verification; https://github.com/GGIANLUCAA/Tra-le-pagine-)"
ARTISTS={
"bauer":{"title":"FORESTS OF ENCHANTMENT","artist":"JOHN BAUER","hero":"princess","min_count":3,
"files":[
("portrait","John Bauer self-portrait 1908.jpg"),
("princess","John Bauer - Princess Tuvstarr gazing down into the dark waters of the forest tarn. - Google Art Project.jpg"),
("trolls","John Bauer - The Princess and the Trolls - Google Art Project.jpg"),
("daga","Princess Daga and the troll by John Bauer 1907.jpg"),
("abducted","John Bauer 1915.jpg"),
("flower","Ännu sitter Tuvstarr kvar och ser ner i vattnet.jpg"),
("tomte","Tomtepojken by John Bauer 1909.jpg"),
("trollmother","Look at them troll mother said by John Bauer 1915.jpg")
]},
"malczewski":{"title":"THEATRE OF VISIONS","artist":"JACEK MALCZEWSKI","hero":"melancholia","min_count":4,
"files":[
("portrait","Malczewski Jacek Autoportret w bialym.jpg"),
("portrait2","Jacek Malczewski self-portrait 1925.jpg"),
("melancholia","Malczewski Jacek Melancholia.jpg"),
("melancholia2","Malczewski melancholia.jpg"),
("thanatos","Jacek Malczewski - Thanatos.jpg"),
("thanatos2","Malczewski-Thanatos-I.jpg"),
("circle","Bledne kolo.jpg"),
("self","Malczewski Jacek Autoportret.jpg")
]},
"sime":{"title":"DREAMS FROM ANOTHER WORLD","artist":"SIDNEY SIME","hero":"gnoles","min_count":4,
"files":[
("portrait","Sidney Herbert Sime, by Sidney Herbert Sime.jpg"),
("gnoles","The Lean, High House Of The Gnoles.jpg"),
("romance","Romance Comes Down Out of Hilly Woodlands.jpeg"),
("ship","The Ship of Yoharneth.jpg"),
("soul","The Soul of Andelsprutz.jpg"),
("slid","Slid.jpg"),
("pegana","Pegana.png"),
("mung","Mung and the Beast of Mung.png"),
("gods","Gods of pegana.jpg"),
("sword","Frontispiece--The Sword of Welleran.png")
]},
"hablik":{"title":"ARCHITECTURES OF THE FUTURE","artist":"WENZEL HABLIK","hero":"castle","min_count":4,
"files":[
("portrait","Wenzel Hablik, Selbstporträt 1927.jpg"),
("towers","Wenzel Hablik.jpg"),
("wave","Wenzel Hablik Auftürmende Welle.jpg"),
("harbour","Wenzel Hablik Hafenbauten-Hochhäuser.jpg"),
("winter","Wenzel Hablik Winterwald 1915.jpg"),
("castle","Wenzel Hablik, Křišťálový zámek v moři, 1914, Národní galerie v Praze.jpg"),
("castle2","Wenzel Hablik - Crystal Castle in the Sea - O 4302 - National Gallery Prague.jpg"),
("trees","Wenzel Hablik Da wohnen Menschen auf kristallnen Bäumen.jpg"),
("trees2","Wenzel Hablik Da wohnen Menschen auf kristallnen Bäumen img02.jpg"),
("building","Wenzel Hablik Große bunte utopische Bauten.jpg"),
("architecture","Wenzel Hablik Architektur.jpg")
]},
"schjerfbeck":{"title":"THE FACE OF SILENCE","artist":"HELENE SCHJERFBECK","hero":"convalescent","min_count":5,
"files":[
("portrait","Helene Schjerfbeck, Self-Portrait, Black Background, 1915.jpg"),
("convalescent","Helene Schjerfbeck - The Convalescent.jpg"),
("reading","Helene Schjerfbeck - Girl Reading.jpg"),
("birch","Helene Schjerfbeck - Young Girl Under the Birch Trees.jpg"),
("self1912","Schjerfbeck self portrait 1912.jpg"),
("self1935","Helene Schjerfbeck självporträtt 1935.jpg"),
("self1939","Helene Schjerfbeck självporträtt 1939.jpg"),
("self1944","Schjerfbeck self portrait 1944.jpg"),
("self1895","Schjerfbeck self-portrait 1895.jpg"),
("self1884","Schjerfbeck self portrait 1884.jpg")
]}
}
def fetch(url,limit=30000000):
 req=urllib.request.Request(url,headers={"User-Agent":UA,"Accept":"image/avif,image/webp,image/apng,image/*,*/*;q=0.8"})
 with urllib.request.urlopen(req,timeout=22) as resp:
  if resp.status!=200:raise RuntimeError(str(resp.status))
  raw=resp.read(limit+1)
 if not 500<len(raw)<=limit:raise RuntimeError("Small or oversized response "+str(len(raw)))
 return raw
def urls(name):
 name=name.replace(" ","_")
 digest=hashlib.md5(name.encode("utf-8")).hexdigest()
 raw="https://upload.wikimedia.org/wikipedia/commons/"+digest[0]+"/"+digest[:2]+"/"+urllib.parse.quote(name,safe="()!$'*,;=@-_.~")
 redirect="https://commons.wikimedia.org/wiki/Special:Redirect/file/"+urllib.parse.quote(name,safe="()!$'*,;=@-_.~")
 return [raw,redirect]
def right_meta(name):
 # Wikimedia Commons API metadata is preferred, but if throttled: keep confirmed webpage source and flag review.
 endpoint="https://commons.wikimedia.org/w/api.php?action=query&format=json&prop=imageinfo&iiprop=url%7Csize%7Cextmetadata&titles="+urllib.parse.quote("File:"+name)
 try:
  req=urllib.request.Request(endpoint,headers={"User-Agent":UA,"Accept":"application/json"})
  with urllib.request.urlopen(req,timeout=9) as f:d=json.loads(f.read(60000))
  page=next(iter((d.get("query") or {}).get("pages",{}).values()))
  i=(page.get("imageinfo") or [{}])[0];meta=i.get("extmetadata") or {}
  lic=(meta.get("LicenseShortName") or {}).get("value") or ""
  terms=(meta.get("LicenseUrl") or {}).get("value") or ""
  return {"license":lic,"license_url":terms,"api_width":i.get("width"),"api_height":i.get("height"),"metadata_verified":bool(lic)}
 except Exception as e:
  return {"metadata_verified":False,"metadata_error":str(e)[:180],"license":"REVIEW_WIKIMEDIA_COMMONS_ORIGINAL_PD_WEBPAGE"}
def inspect_file(name,key,artist,out):
 err=[]
 for url in urls(name):
  try:
   b=fetch(url)
   with Image.open(io.BytesIO(b)) as img:img.verify()
   with Image.open(io.BytesIO(b)) as img:
    w,h=img.size
    kind=img.format
   if min(w,h)<600 or max(w,h)<1000 or len(b)<50000:raise ValueError(f"Not sufficiently legible {w}x{h}, {len(b)}bytes")
   metadata=right_meta(name)
   if metadata.get("metadata_verified"):
    label=metadata["license"].casefold()
    if not any(x in label for x in ["public domain","pdm","cc0","cc by","pd-old","pd"]):
     raise ValueError("License NOT verified free to reuse: "+label)
   fn=out/(key+".jpg")
   # normalize format from original, no enhancement or generated artwork.
   with Image.open(io.BytesIO(b)) as img:
    im=img.convert("RGB");im.save(fn,quality=94,subsampling=0)
   return {"key":key,"file":name,"url":url,"commons_page":"https://commons.wikimedia.org/wiki/File:"+urllib.parse.quote(name.replace(" ","_")),
    "pixels_original":[w,h],"format":kind,"sha256_source":hashlib.sha256(b).hexdigest(),
    "sha256_local_jpg":hashlib.sha256(fn.read_bytes()).hexdigest(),"bytes_source":len(b),"provenance":"Wikimedia Commons original public-domain artwork file",
    "metadata":metadata,"artist":artist}
  except Exception as e:err.append(str(e)[:160])
 raise RuntimeError(" | ".join(err))
def main(code):
 cfg=ARTISTS[code]; folder=OUT/code;folder.mkdir(parents=True,exist_ok=True)
 assets=[];errors=[]
 for key,name in cfg["files"]:
  try:
   v=inspect_file(name,key,cfg["artist"],folder);assets.append(v)
   print("V368_SOURCE_VERIFIED",code,key,name,v["pixels_original"],v["metadata"]["license"],flush=True)
  except Exception as e:
   print("V368_SOURCE_SKIP",code,key,str(e)[:230],flush=True)
   errors.append({"key":key,"file":name,"error":str(e)[:310]})
 keys={a["key"] for a in assets}
 ok=cfg["hero"] in keys and len(keys)>=cfg["min_count"]
 # 19 monographs should lead with real artist selfportrait whenever available.
 real_portrait=any(k in keys for k in ["portrait","portrait2","self","self1912","self1935","self1939","self1884","self1895"])
 out={"artist":cfg["artist"],"code":code,"film_title":cfg["title"],"hero":cfg["hero"],"artwork_count":len(assets),
      "verified_assets":assets,"errors":errors,"hero_available":cfg["hero"] in keys,"real_portrait_available":real_portrait,
      "source_pass":ok and real_portrait,
      "commercial_release_ready":ok and real_portrait and all(a["metadata"]["metadata_verified"] for a in assets),
      "status":"SOURCES_PASS_PRIVATE_REVIEW" if ok and real_portrait else "SOURCE_BLOCKED_NO_VIDEO",
      "next":"Cinematic film only if source_pass=true"}
 (folder/"SOURCE_AUDIT.json").write_text(json.dumps(out,ensure_ascii=False,indent=2))
 print("V368_SOURCE_AUDIT",json.dumps({"code":code,"source_pass":out["source_pass"],"keys":sorted(keys),"portrait":real_portrait,"rights":out["commercial_release_ready"],"errors":len(errors)},ensure_ascii=False),flush=True)
if __name__=="__main__":
 import argparse
 p=argparse.ArgumentParser();p.add_argument("--artist",required=True,choices=tuple(ARTISTS));a=p.parse_args()
 main(a.artist)
