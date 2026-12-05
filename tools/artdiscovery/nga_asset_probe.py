"""Bounded NGA open-access IIIF derivative verification from official CSV rows."""
import json
import re
import time
from urllib.parse import urlsplit
from urllib.request import build_opener, Request
from urllib.error import HTTPError, URLError
from originals_verify import NoRedirect, verify

CAP=5_000_000
PATH=re.compile(r"/iiif/[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}/full/!1600,1600/0/default\.jpg")

def permitted(row):
    u=urlsplit(row.get("image_url") or "")
    ident=row.get("id","")
    return (re.fullmatch(r"nga:[0-9]+",ident) is not None
        and row.get("source")=="NGA" and row.get("source_url")=="https://www.nga.gov/artworks/"+ident[4:]
        and type(row.get("reported_openaccess")) is int and row["reported_openaccess"]==1
        and (row.get("reported_maxpixels") is None or type(row.get("reported_maxpixels")) is int and row["reported_maxpixels"]==0)
        and "reported_maxpixels" in row
        and row.get("asset_kind")=="iiif_derivative_candidate"
        and u.scheme=="https" and u.netloc=="api.nga.gov" and not u.query and not u.fragment
        and PATH.fullmatch(u.path) is not None)

def download(url,cap):
    u=urlsplit(url)
    if u.scheme!="https" or u.netloc!="api.nga.gov" or u.query or u.fragment or not PATH.fullmatch(u.path):
        raise ValueError("unexpected IIIF URL")
    with build_opener(NoRedirect()).open(Request(url,headers={
        "User-Agent":"ArtDiscoveryPilot/1.0 (bounded museum API research)","Accept":"image/jpeg"}),timeout=25) as res:
        if res.headers.get_content_type()!="image/jpeg":
            raise ValueError("not JPEG")
        data=res.read(cap+1)
        if len(data)>cap:
            raise ValueError("size cap")
        return data

def diverse_sample(records, *, limit=12, exclude=()):
    """Round-robin candidate themes; one work may match several themes."""
    if type(limit) is not int or not 1<=limit<=24:
        raise ValueError("invalid batch size")
    excluded=set(exclude)
    groups={}
    for row in records:
        if not permitted(row) or row["id"] in excluded:
            continue
        tags=row.get("thematic_candidates") or row.get("tags") or ["unclassified"]
        for tag in dict.fromkeys(tags):
            groups.setdefault(tag,[]).append(row)
    result=[]
    seen=set(excluded)
    # Rare themes first, then rotate to diversify rather than fill one category.
    groups=dict(sorted(groups.items(),key=lambda item:(len(item[1]),item[0])))
    while len(result)<limit:
        changed=False
        for group in groups.values():
            while group and group[0]["id"] in seen:
                group.pop(0)
            if group:
                row=group.pop(0)
                seen.add(row["id"])
                result.append(row)
                changed=True
                if len(result)>=limit:
                    break
        if not changed:
            break
    return result

def probe(records,fetch=download,delay=time.sleep,*,max_items=3,max_bytes=15_000_000):
    if type(max_items) is not int or not 1<=max_items<=24 or type(max_bytes) is not int or not 1<=max_bytes<=60_000_000:
        raise ValueError("invalid acquisition budget")
    receipts=[]
    seen=set()
    total=0
    for row in records:
        if len(receipts)>=max_items or total>=max_bytes:
            break
        if not permitted(row) or row["id"] in seen:
            continue
        seen.add(row["id"])
        try:
            cap=min(CAP,max_bytes-total)
            data=fetch(row["image_url"],cap)
            if len(data)>cap:
                raise ValueError("size cap")
            total+=len(data)
            meta=verify(data)
            if max(meta["pixels"])>1600:
                raise ValueError("unexpected derivative dimensions")
            receipts.append({"id":row["id"],"title":row["title"],"artist":row.get("artist"),
                "image_url":row["image_url"],"source_url":row["source_url"],
                "thematic_candidates":row.get("thematic_candidates",[]),
                "rights_evidence":"NGA official published_images.csv openaccess=1",
                "asset_kind":"iiif_derivative","status":"PREVIEW_VERIFIED",**meta})
        except (HTTPError,URLError,ValueError,OSError) as exc:
            code=getattr(exc,"code",None)
            receipts.append({"id":row["id"],"status":"HOLD" if code in (403,429) else "ERROR",
                "http":code,"error":type(exc).__name__})
            if code in (403,429):
                break
        delay(1)
    good=[x for x in receipts if x["status"]=="PREVIEW_VERIFIED"]
    return {"attempted":len(receipts),"verified":len(good),"distinct":len({x["sha256"] for x in good}),
            "source_bytes":total,"originals_verified":0,"cloud_written":0,"receipts":receipts}
