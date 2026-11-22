#!/usr/bin/env python3
"""Alternative independent museum original retrieval, ArtVision 19 artists.
Rijksmuseum Linked Art Search -> VisualItem -> DigitalObject -> official IIIF.
Never substitute small images or bypass rights; SHA original downloads.
"""
import hashlib, json, re, time, urllib.parse, urllib.request
from pathlib import Path
from io import BytesIO
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"output/artvision_19_rijks_v357"
OUT.mkdir(parents=True,exist_ok=True)
(OUT/"originals").mkdir(exist_ok=True)
UA="ArtVision source integrity / github.com/GGIANLUCAA/Tra-le-pagine-"
def get(url,limit=22_000_000):
    req=urllib.request.Request(url,headers={"User-Agent":UA,"Accept":"application/ld+json, application/json,image/jpeg,*/*"})
    with urllib.request.urlopen(req,timeout=35) as response:
        if response.status!=200: raise RuntimeError("HTTP "+str(response.status))
        data=response.read(limit+1)
        if len(data)>limit:raise RuntimeError("Image size limit exceeded")
        return data
def jsonget(url):return json.loads(get(url,1_500_000))
def unwrap_id(d):
    return d.get("id") if isinstance(d,dict) else (d if isinstance(d,str) else "")
def resolve(ref):
    raw=unwrap_id(ref)
    if not raw.startswith("https://id.rijksmuseum.nl/"):raise ValueError("Non-Rijks Rijksmuseum record")
    return jsonget("https://data.rijksmuseum.nl/"+raw.rsplit("/",1)[-1]+"?_profile=la-framed")
def discover(artist):
    query=urllib.parse.urlencode({"creator":artist,"imageAvailable":"true"})
    search="https://data.rijksmuseum.nl/search/collection?"+query
    data=jsonget(search)
    items=data.get("orderedItems") or []
    count=(data.get("partOf") or {}).get("totalItems")
    report={"artist":artist,"query":search,"result_count":count,"tried":[],"success":[]}
    for ix,item in enumerate(items[:32]):
        try:
            obj=resolve(item)
            title=next((x.get("content","") for x in obj.get("identified_by",[]) if x.get("type")=="Name"),"")
            if isinstance(title,list):title=str(title)
            shown=obj.get("shows") or []
            if not shown:raise RuntimeError("No associated visual item")
            vi=resolve(shown[0])
            digital=vi.get("digitally_shown_by") or []
            if not digital:raise RuntimeError("No linked original digital object")
            digit=resolve(digital[0])
            access=digit.get("access_point") or []
            url=unwrap_id(access[0]) if access else ""
            if not url.startswith("https://iiif.micr.io/"):raise RuntimeError("Not official Rijks IIIF")
            image_id=url.split("/")[3]
            info=jsonget("https://iiif.micr.io/"+image_id+"/info.json")
            w,h=info.get("width",0),info.get("height",0)
            if w<1700 or h<1200:raise RuntimeError("Insufficient true original pixels")
            max_area=info.get("maxArea",15_000_000)
            maxw=min(int(w),3400)
            if int(w)*int(h)>max_area and int(h)*maxw/int(w)>max_area/maxw:
                maxw=min(maxw,int((max_area*w/h)**0.5))
            direct="https://iiif.micr.io/"+image_id+"/full/"+str(maxw)+",/0/default.jpg"
            raw=get(direct)
            with Image.open(BytesIO(raw)) as im:
                im.verify()
            with Image.open(BytesIO(raw)) as im:
                pw,ph=im.size
            if min(pw,ph)<900 or len(raw)<130_000:raise RuntimeError("Source too small for cinematic edit")
            info={"artist":artist,"title":title,"object":unwrap_id(item),"museum":"Rijksmuseum",
                "image_url":direct,"source_iiif_info":"https://iiif.micr.io/"+image_id+"/info.json",
                "rights":"Rijksmuseum CC0 open collection policy, object-specific clearance still required",
                "native_pixel_size":[w,h],"downloaded_pixel_size":[pw,ph],"bytes":len(raw),
                "sha256":hashlib.sha256(raw).hexdigest()}
            number=len(report["success"])+1
            filename=str(artist.split()[0]).lower()+"_"+str(number).zfill(2)+".jpg"
            (OUT/"originals"/filename).write_bytes(raw)
            info["filename"]=filename
            report["success"].append(info)
            print("ORIGINAL_CONFIRMED",artist,title,pw,ph,len(raw),flush=True)
            if len(report["success"])>=11:break
        except Exception as e:
            report["tried"].append({"item_id":unwrap_id(item),"error":str(e)[:210]})
            if len(report["tried"])<5:print("SOURCE_RECOVERY_ERROR",artist,ix,str(e)[:160],flush=True)
        if (ix+1)%5==0:
            (OUT/"REPORT_PARTIAL.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
    return report
def main():
    all_report={"status":"PREPARATION_NOT_OWNER_APPROVED","source_policy":"V357","artists":[],"new_mp4":0}
    for artist in ["Jan Toorop","Elihu Vedder"]:
        try:
            result=discover(artist)
            all_report["artists"].append(result)
        except Exception as e:
            all_report["artists"].append({"artist":artist,"error":str(e)[:300]})
        (OUT/"REPORT_PARTIAL.json").write_text(json.dumps(all_report,ensure_ascii=False,indent=2))
    (OUT/"REPORT_FINAL.json").write_text(json.dumps(all_report,ensure_ascii=False,indent=2))
    print("RIJKS_V357_DONE",json.dumps({"artists":[{"artist":a["artist"],"source_count":len(a.get("success",[])),"error":a.get("error")} for a in all_report["artists"]],"new_mp4":0}),flush=True)
if __name__=="__main__":main()
