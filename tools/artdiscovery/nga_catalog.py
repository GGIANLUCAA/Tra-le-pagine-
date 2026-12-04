"""NGA official CSV join, bounded metadata sample; no downloads of image bytes."""
import csv
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

TERMS={"donne":("woman","women","girl","lady"),"bambini":("child","children","boy","girl"),
       "anziani":("old man","old woman","elderly"),"animali":("cat","dog","horse","bird"),
       "paesaggi":("landscape","river","mountain","forest"),"mistero":("night","dream","allegory")}
UUID=re.compile(r"[0-9a-fA-F-]{32,36}")

def rows(path, fields):
    with Path(path).open(encoding="utf-8-sig",newline="") as file:
        reader=csv.DictReader(file)
        if not reader.fieldnames or not fields.issubset({x.lower() for x in reader.fieldnames}):
            raise ValueError("unexpected NGA CSV schema")
        for raw in reader:
            yield {k.lower():v or "" for k,v in raw.items() if isinstance(k,str)}

def discover(objects,images,*,limit=60):
    if limit is not None and (type(limit) is not int or not 1<=limit<=300):
        raise ValueError("invalid limit")
    # Full local import is metadata only, bounded by the official CSV size.
    for path in (objects,images):
        if Path(path).stat().st_size>100_000_000:
            raise ValueError("NGA CSV exceeds local metadata budget")
    works={}
    for row in rows(objects,{"objectid","title","classification","attribution"}):
        ident=row["objectid"]
        if not ident.isdigit() or row["classification"].strip().casefold()!="painting":
            continue
        title=row["title"].strip()
        tags=[k for k,terms in TERMS.items() if any(re.search(r"\b"+re.escape(t)+r"\b",title.casefold()) for t in terms)]
        if title and tags:
            works[ident]=(title,row["attribution"],tags)
    selected={}
    for row in rows(images,{"depictstmsobjectid","uuid","iiifurl","openaccess","viewtype","maxpixels"}):
        ident=row["depictstmsobjectid"]
        if ident not in works or ident in selected or row["openaccess"]!="1" or row["viewtype"].casefold()!="primary" or row["maxpixels"].strip() not in ("","0"):
            continue
        u=urlsplit(row["iiifurl"])
        if not UUID.fullmatch(row["uuid"]) or u.scheme!="https" or u.netloc!="api.nga.gov" or u.query or u.fragment or u.path.rstrip("/")!="/iiif/"+row["uuid"]:
            continue
        title,artist,tags=works[ident]
        selected[ident]={"id":"nga:"+ident,"source":"NGA","title":title,"artist":artist,"tags":tags,
            "source_url":"https://www.nga.gov/artworks/"+ident,"image_url":row["iiifurl"].rstrip("/")+"/full/!1600,1600/0/default.jpg",
            "reported_openaccess":1,"reported_maxpixels":int(row["maxpixels"]) if row["maxpixels"].strip() else None,"asset_kind":"iiif_derivative_candidate",
            "download_allowed":False,"rights_evidence":None}
        if limit is not None and len(selected)>=limit:
            break
    return {"matched_paintings":len(works),"selected":len(selected),"records":list(selected.values()),"downloads":0,"cloud_written":0}

def catalog_rows(objects, images, *, limit=None):
    """Import all eligible metadata from the local official cache by default; image acquisition remains separately bounded."""
    from nga_asset_probe import permitted
    for row in discover(objects,images,limit=limit)["records"]:
        if not permitted(row):
            continue
        yield {**row,"download_allowed":True,
               "rights_evidence":"NGA official published_images.csv openaccess=1",
               "discovery_queries":[{"genre":tag,"term":tag,"source":"nga","page":1}
                                    for tag in row["tags"]]}

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--objects",type=Path,required=True)
    parser.add_argument("--images",type=Path,required=True)
    args=parser.parse_args()
    print("NGA_METADATA",json.dumps(discover(args.objects,args.images),ensure_ascii=False))
