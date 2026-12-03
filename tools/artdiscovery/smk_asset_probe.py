"""Bounded SMK public-domain preview probe. No original or cloud persistence."""
import json
import re
from urllib.parse import urlsplit
from urllib.request import build_opener, Request
from urllib.error import HTTPError

import pilot
from originals_verify import NoRedirect, verify

RIGHTS = "https://creativecommons.org/publicdomain/mark/1.0/"
CAP = 5_000_000


def eligible(row):
    if row.get("public_domain") is not True or row.get("rights") != RIGHTS:
        return None
    ident = row.get("id")
    url = row.get("image_thumbnail")
    if not isinstance(ident,str) or not re.fullmatch(r"[0-9]+_object",ident):
        return None
    if not isinstance(url,str) or any(c.isspace() for c in url):
        return None
    try:
        u=urlsplit(url)
    except ValueError:
        return None
    if u.scheme!="https" or u.query or u.fragment:
        return None
    if u.netloc=="iip-thumb.smk.dk":
        valid=re.fullmatch(r"/iiif/jp2/[A-Za-z0-9_.-]+/full/!1024,/0/default\.jpg",u.path)
    elif u.netloc=="api.smk.dk":
        valid=re.fullmatch(r"/api/v1/thumbnail/[a-f0-9-]{36}\.jpg",u.path)
    else:
        valid=False
    return url if valid else None


def fetch(url,cap):
    # Caller validates object-specific rights and the exact thumbnail URL.
    with build_opener(NoRedirect()).open(Request(url,headers={
        "User-Agent":"ArtDiscovery bounded museum preview research",
        "Accept":"image/jpeg"}),timeout=20) as response:
        if response.headers.get_content_type()!="image/jpeg":
            raise ValueError("unexpected content type")
        length=response.headers.get("Content-Length")
        if length and int(length)>cap:
            raise ValueError("preview exceeds budget")
        data=response.read(cap+1)
        if len(data)>cap:
            raise ValueError("preview exceeds budget")
        return data


def probe(rows,download=fetch,limit=2):
    if type(limit) is not int or not 1<=limit<=2:
        raise ValueError("bounded probe permits one or two previews")
    receipts=[]
    seen=set()
    for row in rows:
        if len(receipts)>=limit:
            break
        url=eligible(row)
        if not url or url in seen:
            continue
        seen.add(url)
        try:
            data=download(url,CAP)
            if len(data)>CAP:
                raise ValueError("preview exceeds budget")
            info=verify(data)
            receipts.append(dict(id=row["id"],status="PREVIEW_VERIFIED",
                asset_kind="museum_thumbnail",rights=RIGHTS,url=url,**info))
        except HTTPError as exc:
            receipts.append(dict(id=row["id"],status="ERROR",http=exc.code))
            if exc.code in (403,429):
                break
        except (ValueError,OSError) as exc:
            receipts.append(dict(id=row["id"],status="ERROR",error=type(exc).__name__))
    good=[r for r in receipts if r["status"]=="PREVIEW_VERIFIED"]
    return dict(attempted=len(receipts),verified=len(good),
                distinct=len({r["sha256"] for r in good}),
                originals_verified=0,cloud_written=0,receipts=receipts)


if __name__=="__main__":
    doc=pilot.api("https://api.smk.dk/api/v1/art/search/",{
        "keys":"landscape","rows":6,"offset":0,"filters":"[has_image:true]"})
    result=probe(doc["items"])
    print("SMK_PREVIEW_PROBE",json.dumps(result,sort_keys=True))
    if not result["verified"]:
        raise SystemExit(2)
