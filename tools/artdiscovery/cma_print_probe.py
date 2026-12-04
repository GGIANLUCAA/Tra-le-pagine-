"""Cleveland official print JPEG pilot, independent of Met originals and HF."""
import json
import re
import time
from urllib.parse import urlsplit
from urllib.error import HTTPError, URLError
from urllib.request import build_opener, Request
from originals_verify import NoRedirect, verify
import pilot

HOST="openaccess-cdn.clevelandart.org"
CAP=15_000_000

def candidate(row):
    accession=row.get("accession_number")
    if row.get("share_license_status")!="CC0" or row.get("type")!="Painting":
        return None
    if not isinstance(accession,str) or not re.fullmatch(r"[A-Za-z0-9.()-]{1,80}",accession):
        return None
    if type(row.get("id")) is not int or row["id"]<=0:
        return None
    images=row.get("images") or {}
    url=(images.get("print") or {}).get("url") or ""
    u=urlsplit(url)
    if u.scheme!="https" or u.netloc!=HOST or u.query or u.fragment or u.path!=f"/{accession}/{accession}_print.jpg":
        return None
    return {"id":"cma:"+str(row["id"]),"title":row.get("title"),
        "image_url":url,"source_url":"https://www.clevelandart.org/art/"+accession,
        "rights_evidence":"CMA CC0","asset_kind":"museum_print_jpeg"}

def download(url,cap):
    u=urlsplit(url)
    if u.scheme!="https" or u.netloc!=HOST or u.query or u.fragment or not u.path.endswith("_print.jpg"):
        raise ValueError("unexpected URL")
    with build_opener(NoRedirect()).open(Request(url,headers={"User-Agent":pilot.UA,"Accept":"image/jpeg"}),timeout=25) as res:
        if res.headers.get_content_type()!="image/jpeg":
            raise ValueError("not JPEG response")
        data=res.read(cap+1)
        if len(data)>cap:
            raise ValueError("byte cap")
        return data

def probe(search=pilot.api,fetch=download,delay=time.sleep):
    rows={}
    errors=[]
    for term in ("woman","children","landscape"):
        try:
            doc=search("https://openaccess-api.clevelandart.org/api/artworks/",
                {"q":term,"type":"Painting","cc0":1,"has_image":1,"limit":8,"skip":0})
            for raw in doc["data"][:8]:
                r=candidate(raw)
                if r:
                    rows.setdefault(r["id"],r)
        except (HTTPError,URLError,ValueError) as exc:
            errors.append({"stage":"metadata","http":getattr(exc,"code",None),"error":type(exc).__name__})
            if getattr(exc,"code",None) in (403,429):
                break
        delay(1)
    receipts=[]
    total=0
    for r in list(rows.values())[:6]:
        if total>=50_000_000:
            break
        try:
            cap=min(CAP,50_000_000-total)
            data=fetch(r["image_url"],cap)
            if len(data)>cap:
                raise ValueError("byte cap")
            total+=len(data)
            meta=verify(data)
            receipts.append({**r,**meta,"status":"PRINT_JPEG_VERIFIED"})
        except (HTTPError,URLError,ValueError,OSError) as exc:
            receipts.append({"id":r["id"],"status":"HOLD" if getattr(exc,"code",None) in (403,429) else "ERROR","http":getattr(exc,"code",None),"error":type(exc).__name__})
            if getattr(exc,"code",None) in (403,429):
                break
        delay(1)
    good=[r for r in receipts if r["status"]=="PRINT_JPEG_VERIFIED"]
    return {"eligible":len(rows),"verified":len(good),"distinct":len({r["sha256"] for r in good}),"source_bytes":total,"cloud_written":0,"original_tiff_verified":0,"receipts":receipts,"errors":errors}

if __name__=="__main__":
    result=probe()
    print("CMA_PRINT_PROBE",json.dumps(result,ensure_ascii=False))
    if not result["distinct"]:
        raise SystemExit(2)
