"""Bounded Wikidata-to-Commons image pilot; no durable storage or publication."""
import json
import time
from urllib.parse import urlsplit
from urllib.error import HTTPError
from archive_v2 import commons_exact
from wikidata_candidate import discover
from smk_asset_probe import fetch
from originals_verify import verify

def probe(rows, resolve=commons_exact, download=fetch):
    selected={}
    for row in rows:
        name=row["commons_file"]
        selected.setdefault(name.replace("_"," "),row)
        if len(selected)>=5:
            break
    if not selected:
        return {"references":0,"resolved":0,"rights_eligible":0,"verified":0,"cloud_written":0,"receipts":[]}
    resolved=list(resolve(list(selected)))
    eligible=[r for r in resolved if r.get("download_allowed") is True
        and r.get("rights_evidence") and r["title"].replace("_"," ") in selected]
    metadata=[{"id":r["id"],"title":r["title"],"license":r.get("reported_license"),"license_url":r.get("reported_license_url"),"copyrighted":r.get("reported_copyrighted"),"restrictions":r.get("reported_restrictions"),"eligible":r.get("download_allowed") is True,"image_scheme":urlsplit(r.get("image_url") or "").scheme,"image_host":urlsplit(r.get("image_url") or "").hostname} for r in resolved]
    receipts=[]
    seen=set()
    for r in eligible:
        if len(receipts)>=2:
            break
        u=urlsplit(r.get("image_url") or "")
        if u.scheme!="https" or u.netloc!="upload.wikimedia.org" or not u.path.startswith("/wikipedia/commons/") or u.fragment:
            continue
        if r["image_url"] in seen:
            continue
        seen.add(r["image_url"])
        origin=selected[r["title"].replace("_"," ")]
        try:
            data=download(r["image_url"],5_000_000)
            if len(data)>5_000_000:
                raise ValueError("budget")
            info=verify(data)
            receipts.append(dict(id=r["id"],wikidata_id=origin["id"],title=origin["title"],
                source_url=r["source_url"],image_url=r["image_url"],rights_evidence=r["rights_evidence"],
                status="PREVIEW_VERIFIED",asset_kind="preview",**info))
        except HTTPError as exc:
            receipts.append(dict(id=r["id"],status="HOLD" if exc.code in (403,429) else "ERROR",http=exc.code))
            if exc.code in (403,429):
                break
        except (ValueError,OSError) as exc:
            receipts.append(dict(id=r["id"],status="ERROR",error=type(exc).__name__))
        time.sleep(2)
    good=[r for r in receipts if r["status"]=="PREVIEW_VERIFIED"]
    return {"references":len(selected),"resolved":len(resolved),"rights_eligible":len(eligible),
        "verified":len(good),"distinct":len({r["sha256"] for r in good}),"cloud_written":0,"receipts":receipts,"rights_metadata":metadata}

if __name__=="__main__":
    result=probe(discover("cat",1,10))
    print("WIKIDATA_ASSET_PROBE",json.dumps(result,ensure_ascii=False))
    if not result["verified"]:
        raise SystemExit(2)
