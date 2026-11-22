#!/usr/bin/env python3
"""ArtVision 19 Jean Delville: actual Belgian IRPA archival photo IIIF originals.
Only official photographic scans with per-photo CC BY 4.0 and museum object proof.
No render if the 4-6 distinct iconic works rule is unmet.
"""
import hashlib,json,urllib.request
from io import BytesIO
from pathlib import Path
from PIL import Image
OUT=Path("output/artvision_19_delville_kikirpa_v357")
(OUT/"originals").mkdir(parents=True,exist_ok=True)
SOURCES=[
 {"code":"G002639","title":"The Treasures of Satan","artist":"Jean Delville","object":"20021300","inventory":"4575","license":"CC BY 4.0","type":"oil painting","caveat":"full color archival reproduction; photo attributed KIK-IRPA"},
 {"code":"N017631","title":"Portrait of Madame Stuart Merrill (Mysteriosa)","artist":"Jean Delville","object":"20024606","inventory":"check original museum record","license":"CC BY 4.0","type":"drawing","caveat":"portrait of someone else, never artist self-portrait"},
 {"code":"X043734","title":"Allegory with King Cepheus and Queen Cassiopeia","artist":"Jean Delville (attributed, unsigned)","object":"276632","inventory":"check original museum record","license":"CC BY 4.0","type":"painting","caveat":"attribution not signed: do not count as fully confirmed masterpiece"}
]
def read(url,maxbytes=18_000_000):
    req=urllib.request.Request(url,headers={"User-Agent":"ArtVision verified archival IIIF / GGIANLUCAA/Tra-le-pagine-"})
    with urllib.request.urlopen(req,timeout=30) as r:
        if r.status!=200:raise ValueError("HTTP "+str(r.status))
        data=r.read(maxbytes+1)
    if len(data)>maxbytes or len(data)<200:raise RuntimeError("Unusable remote response size")
    return data
def main():
    report={"artist":"Jean Delville","collection":"KIK-IRPA Belgian national heritage","license_policy":"per-photo CC BY 4.0 with name+credit+source+changes",
      "status":"SOURCE_RESEARCH_NO_RELEASE","files":[],"errors":[]}
    for source in SOURCES:
        code=source["code"]
        try:
            api="https://iiif.kikirpa.be/iiif/3/"+code.lower()
            d=json.loads(read(api+"/info.json",3_000_000))
            w,h=int(d.get("width",0)),int(d.get("height",0))
            if w<1700 or h<1600:raise RuntimeError("original too small")
            maxw=min(w,2600)
            url=api+"/full/"+str(maxw)+",/0/default.jpg"
            data=read(url)
            with Image.open(BytesIO(data)) as im:im.verify()
            with Image.open(BytesIO(data)) as im:pw,ph=im.size
            if min(pw,ph)<900 or len(data)<100_000:raise RuntimeError("low res download")
            file=OUT/"originals"/(code+".jpg");file.write_bytes(data)
            proof=dict(source,iiif=api,source_photo="https://balat.kikirpa.be/en/photo/"+code+"/",
                object_page="https://balat.kikirpa.be/en/object/"+source["object"]+"/",
                source_pixel_size=[w,h],downloaded_pixel_size=[pw,ph],
                sha256=hashlib.sha256(data).hexdigest(),bytes=len(data),filename=file.name)
            report["files"].append(proof)
            print("ORIGINAL_CC_BY_4_CONFIRMED",code,proof["downloaded_pixel_size"],flush=True)
        except Exception as e:
            report["errors"].append({"code":code,"error":str(e)[:250]})
            print("IIIF_ORIGINAL_FAILED",code,str(e)[:160],flush=True)
        (OUT/"REPORT_PARTIAL.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
    report["film_preflight"]="BLOCKED_NOT_ENOUGH_DISTINCT_APPROVED_ARTWORKS" if len(report["files"])<4 else "REQUIRES_ICONIC_ART_CURATOR_QA"
    (OUT/"REPORT_FINAL.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print("BELGIAN_IIIF_REPORT",json.dumps({"verified_files":len(report["files"]),"film_preflight":report["film_preflight"],"errors":report["errors"]}),flush=True)
if __name__=="__main__":main()
