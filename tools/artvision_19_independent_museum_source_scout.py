#!/usr/bin/env python3
"""Real independent institutional image source preflight; never promotes a film from metadata alone."""
import hashlib,json,time,urllib.parse,urllib.request
from pathlib import Path
from io import BytesIO
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"output/artvision_19_museum_source_scout_20261122";OUT.mkdir(parents=True,exist_ok=True)
ARTISTS=[(10,"Jean Delville"),(20,"Sidney Sime"),(11,"Sascha Schneider"),(9,"Fernand Khnopff"),(6,"Jan Toorop"),(4,"Kazimierz Stabrowski"),(18,"Ivan Milev"),(14,"Jacek Malczewski"),(12,"Arnold Böcklin"),(24,"Karl Wilhelm Diefenbach"),(27,"Elihu Vedder"),(29,"Helene Schjerfbeck"),(3,"Wenzel Hablik")]
UA="ArtVision/3.0 museum public-domain verification; contact github.com/GGIANLUCAA/Tra-le-pagine-"
def fetch(url,limit=1500000):
 req=urllib.request.Request(url,headers={"User-Agent":UA,"Accept":"application/json,image/jpeg,*/*"})
 with urllib.request.urlopen(req,timeout=19) as r:
  if r.status!=200:raise RuntimeError("HTTP "+str(r.status))
  b=r.read(limit+1)
 if len(b)>limit:raise RuntimeError("over limit")
 return b
def jsonget(url):return json.loads(fetch(url))
def cma(name):
 url="https://openaccess-api.clevelandart.org/api/artworks/?"+urllib.parse.urlencode({"q":name,"limit":100,"has_image":1})
 out=[]
 for d in jsonget(url).get("data",[]):
  creators=" ".join(str(c.get("description",""))+" "+str(c.get("name","")) for c in d.get("creators",[]))
  if name.lower() not in creators.lower() or d.get("share_license_status","").upper()!="CC0":continue
  im=d.get("images") or {};u=(im.get("print") or im.get("web") or {}).get("url")
  if u:out.append({"museum":"Cleveland Museum of Art","title":d.get("title"),"date":d.get("creation_date"),"accession":d.get("accession_number"),"url":u,"object_page":d.get("url"),"license":"CC0","artist":creators})
 return out
def met(name):
 url="https://collectionapi.metmuseum.org/public/collection/v1/search?"+urllib.parse.urlencode({"artistOrCulture":"true","q":name,"hasImages":"true"})
 ids=jsonget(url).get("objectIDs") or [];out=[]
 for id in ids[:70]:
  try:
   d=jsonget("https://collectionapi.metmuseum.org/public/collection/v1/objects/"+str(id))
   if name.lower() not in str(d.get("artistDisplayName","")).lower() or d.get("isPublicDomain") is not True:continue
   u=d.get("primaryImage")
   if u:out.append({"museum":"Metropolitan Museum of Art","title":d.get("title"),"date":d.get("objectDate"),"accession":d.get("accessionNumber"),"url":u,"object_page":d.get("objectURL"),"license":"CC0 Met isPublicDomain=true","artist":d.get("artistDisplayName")})
  except Exception as e:print("MET_RECORD_FAILED",id,str(e)[:120],flush=True)
 return out
def aic(name):
 base="https://api.artic.edu/api/v1/artworks/search?"
 query={"q":name,"limit":100,"fields":"id,title,artist_title,date_display,image_id,is_public_domain,thumbnail,artwork_type_title"}
 j=jsonget(base+urllib.parse.urlencode(query));out=[]
 for d in j.get("data",[]):
  if name.lower() not in str(d.get("artist_title","")).lower() or d.get("is_public_domain") is not True or not d.get("image_id"):continue
  u="https://www.artic.edu/iiif/2/"+d["image_id"]+"/full/2000,/0/default.jpg"
  out.append({"museum":"Art Institute of Chicago","title":d.get("title"),"date":d.get("date_display"),"accession":d.get("id"),"url":u,"object_page":"https://www.artic.edu/artworks/"+str(d["id"]),"license":"AIC is_public_domain=true","artist":d.get("artist_title")})
 return out
def main():
 report={"created":"2026-11-22","purpose":"independent museum source discovery; no 429 Commons retry","artists":[],"commercial_release":False,"new_mp4":0}
 for id,name in ARTISTS:
  rows=[];errors=[]
  for provider,fn in (("Cleveland",cma),("Met",met),("Chicago",aic)):
   try:
    got=fn(name);rows+=got;print("MUSEUM_QUERY",name,provider,len(got),flush=True)
   except Exception as e:errors.append({"provider":provider,"error":str(e)[:220]});print("MUSEUM_ERROR",name,provider,str(e)[:160],flush=True)
  approved=[]
  for d in rows[:24]:
   try:
    raw=fetch(d["url"],38_000_000)
    with Image.open(BytesIO(raw)) as img:
     img.verify()
    with Image.open(BytesIO(raw)) as img:
     w,h=img.size
    if min(w,h)<900 or len(raw)<120_000:raise ValueError("source too small")
    d.update(pixels=[w,h],bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
    approved.append(d)
    print("VERIFIED_SOURCE",name,d["title"],w,h,flush=True)
   except Exception as e:errors.append({"provider":d["museum"],"title":d["title"],"error":str(e)[:200]})
  row={"number":id,"artist":name,"official_api_candidate_count":len(rows),"verified_originals":len(approved),
   "approved_sources":approved,"errors":errors,"film_preflight":"SOURCE_PASS_REVIEW_ICONIC_WORKS" if len(approved)>=6 else "BLOCKED_SOURCE_QUALITY_OR_RIGHTS"}
  report["artists"].append(row)
  (OUT/"SOURCE_SCOUT_PARTIAL.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
  if len(approved)>=6:
   report["next_candidate"]={"artist":name,"number":id,"status":"NEEDS_HAND_CURATED_CAMERA_AND_ICONIC_WORK_CHECK"}
   break
  time.sleep(.5)
 (OUT/"SOURCE_SCOUT_REPORT.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
 print("SOURCE_SCOUT_DONE",json.dumps({"tested":[[a["artist"],a["verified_originals"]] for a in report["artists"]],"next":report.get("next_candidate"),"mp4":0},ensure_ascii=False),flush=True)
if __name__=="__main__":main()
