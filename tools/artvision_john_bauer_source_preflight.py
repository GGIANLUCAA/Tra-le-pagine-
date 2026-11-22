#!/usr/bin/env python3
"""John Bauer 19 artist monograph: Nationalmuseum IIIF authentic source preflight.
Preflight ONLY; do not count a preflight as a produced video.
"""
import hashlib,json,time,urllib.request,io
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"output/artvision_john_bauer_preflight"
OUT.mkdir(parents=True,exist_ok=True)
data=[
 ("forest_troll","A Forest Troll","NMB 342","d8cadee0eb0dd768fedffd6ea91340117bbe1dd66a00eb324a7868f613398207"),
 ("study_troll","Study of a Troll","NMH 251-1937","7b71843c3a8881adcfeef1c0c073afd85b85d046b51ac763727ff43506b85f3b"),
 ("pipsqueak","Ho, What a Pipsqueak! Said the Troll","NMH 118-1982","122292ef9b8a58967c7f5125a7311f543a53b93187811f14053fa165e6fb8a7e"),
 ("four_trolls","The Tale of Four Big Trolls","NMH 58-2019","1b42efdd1ae0cd9cb30eca4d2168d7e383d6228eda07a0da6f8ca464af1c7f68"),
 ("troll","Troll","NMH 496-1953","f40d846de20732e5f5729585bec02bab9ee9ac60cc52ab133e89a2bbab4ff92e"),
 ("otter_fox","Otter and Fox","NMH 1-2021","59672052af0649938baef0856f37d6c9e700f1c4cfba4b3e9dcceb367b025ae7"),
 ("title_page","Title Page, Bland tomtar och troll Vol. 9","NMH 149-1987","dc324ee6247c94287aa30e5cfee0d0bdfe5e6474ce5d5af5655d6e7577248fd4")
]
def get(url):
 req=urllib.request.Request(url,headers={"User-Agent":"ArtVision Museum Digital Scholarship 1.0"})
 with urllib.request.urlopen(req,timeout=23) as r:
  if r.status!=200:raise RuntimeError(str(r.status))
  b=r.read(25_000_001)
 if len(b)>25_000_000:raise ValueError("Oversize image")
 return b
checked=[]
for key,title,inv,h in data:
 root="https://nationalmuseumse.iiifhosting.com/iiif/"+h
 tried=[]
 for uri in [root+"/full/2200,/0/default.jpg",root+"//full/2200,/0/default.jpg",root+"/full/1000,/0/default.jpg",root+"//full/full/0/default.jpg"]:
  try:
   b=get(uri)
   if len(b)<30000:raise RuntimeError("under 30k bytes")
   image=Image.open(io.BytesIO(b));image.verify()
   image=Image.open(io.BytesIO(b))
   if min(image.size)<500:raise RuntimeError("too few pixels "+str(image.size))
   dest=OUT/(key+".jpg")
   dest.write_bytes(b)
   rec={"key":key,"title":title,"inventory":inv,"museum":"Nationalmuseum Sweden",
        "iiif_image":uri,"pixels":list(image.size),"bytes":len(b),
        "sha256":hashlib.sha256(b).hexdigest(),
        "image_status":"PDM needs confirmation against individually cited museum/Catalog photo before public release"}
   checked.append(rec)
   print("IMAGE_VERIFIED",json.dumps(rec,ensure_ascii=False),flush=True)
   break
  except Exception as e:tried.append(str(e)[:120])
 else:print("IMAGE_BLOCKED",key,tried,flush=True)
output={"artist":"John Bauer","source_checked":len(checked),"expected":len(data),"works":checked,
 "owner_publishing":"DISABLED", "status":"PREFLIGHT_ONLY_NO_MP4", "aesthetic":"Only continue render if enough evocative color works, including princess/troll paintings, verified",
 "museum_policy":"https://www.nationalmuseum.se/en/explore-art-and-design/images/rights-and-reproductions"}
(OUT/"JOHN_BAUER_PREFLIGHT.json").write_text(json.dumps(output,ensure_ascii=False,indent=2),encoding="utf8")
if len(checked)<4: raise RuntimeError("NEED ALTERNATIVE MUSEUM SOURCE before attempted movie")
print("JOHN_BAUER_PREFLIGHT_PASS",len(checked),flush=True)
