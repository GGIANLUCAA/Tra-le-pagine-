"""Verify original Met JPEGs locally, with no cloud writes.

This is a bounded preflight for future private storage. A receipt proves source
bytes acquired and decoded, not persistence in R2 or Hugging Face.
"""
import argparse
import hashlib
import io
import json
import re
import time
import warnings
from pathlib import Path
from urllib.parse import urlsplit
from urllib.error import HTTPError
from urllib.request import build_opener, HTTPRedirectHandler, Request

HOST="images.metmuseum.org"
MAX_FILE=25_000_000

def allowed(url):
    u=urlsplit(url)
    return (u.scheme=="https" and u.netloc==HOST and not u.query and not u.fragment
            and u.path.lower().endswith((".jpg",".jpeg")))

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None

def download(url,cap):
    if not allowed(url): raise ValueError("unexpected source URL")
    with build_opener(NoRedirect()).open(Request(url,headers={
        "User-Agent":"ArtDiscovery original-image verification (bounded research)",
        "Accept":"image/jpeg"}),timeout=25) as response:
        if response.headers.get_content_type()!="image/jpeg":
            raise ValueError("unexpected content type")
        length=response.headers.get("Content-Length")
        if length and int(length)>cap: raise ValueError("file exceeds remaining budget")
        data=response.read(cap+1)
        if len(data)>cap: raise ValueError("file exceeds remaining budget")
        return data

def verify(data):
    from PIL import Image
    with warnings.catch_warnings():
        warnings.simplefilter("error",Image.DecompressionBombWarning)
        with Image.open(io.BytesIO(data)) as im:
            if im.format!="JPEG": raise ValueError("not a JPEG")
            size=list(im.size)
            im.verify()
        with Image.open(io.BytesIO(data)) as im:
            im.load()
    return {"sha256":hashlib.sha256(data).hexdigest(),"bytes":len(data),"pixels":size}

def run(plan, directory, *, limit=5, budget=50_000_000, fetch=download):
    if not 1<=limit<=100 or not 1<=budget<=500_000_000:
        raise ValueError("invalid pilot budget")
    directory.mkdir(mode=0o700,parents=True,exist_ok=True)
    total=0; receipts=[]; seen=set(); attempts=0
    for row in plan["items"]:
        if attempts>=limit or total>=budget: break
        if (not re.fullmatch(r"met:[0-9]+",row.get("id","")) or
            row.get("rights_evidence")!="MET Open Access isPublicDomain=true" or
            not allowed(row.get("original_url") or "")):
            continue
        url=row["original_url"]
        if url in seen: continue
        seen.add(url); attempts+=1
        try:
            cap=min(MAX_FILE,budget-total)
            data=fetch(url,cap)
            if len(data)>cap: raise ValueError("file exceeds remaining budget")
            total+=len(data)
            meta=verify(data)
            out=directory/(meta["sha256"]+".jpg")
            if not out.exists():
                with out.open("xb") as f: f.write(data)
            if verify(out.read_bytes())!=meta: raise ValueError("local readback mismatch")
            receipts.append({"id":row["id"],"original_url":url,**meta,
                             "source_url":row.get("source_url"),
                             "rights_evidence":row["rights_evidence"],
                             "title":row.get("title"),"artist":row.get("artist"),
                             "object_key":"originals/sha256/"+meta["sha256"]+".jpg",
                             "asset_kind":"original","status":"ORIGINAL_LOCAL_VERIFIED"})
        except HTTPError as e:
            receipts.append({"id":row["id"],"status":"HOLD" if e.code in (403,429) else "ERROR","http":e.code})
            if e.code in (403,429):
                break
        except Exception as e:
            receipts.append({"id":row["id"],"status":"ERROR","error":str(e)})
    good=[r for r in receipts if r["status"]=="ORIGINAL_LOCAL_VERIFIED"]
    return {"schema":1,"attempted":attempts,"originals_verified":len(good),
            "distinct_originals":len({r["sha256"] for r in good}),
            "source_bytes_received":total,"cloud_written":0,"receipts":receipts}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--plan",type=Path,required=True)
    p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--limit",type=int,default=5)
    p.add_argument("--budget",type=int,default=50_000_000)
    a=p.parse_args()
    root=Path(__file__).resolve().parents[2]
    if any(x.resolve().is_relative_to(root) for x in (a.directory,a.out)):
        p.error("original bytes and receipts must remain outside repository")
    if a.out.resolve()==a.plan.resolve(): p.error("distinct output required")
    result=run(json.loads(a.plan.read_text()),a.directory,limit=a.limit,budget=a.budget)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    tmp=a.out.with_suffix(".tmp")
    tmp.write_text(json.dumps(result,indent=2));tmp.replace(a.out)
    print(json.dumps({k:v for k,v in result.items() if k!="receipts"}))
    if not result["originals_verified"]: raise SystemExit(2)

if __name__=="__main__":
    main()
