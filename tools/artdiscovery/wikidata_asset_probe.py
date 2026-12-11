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


def exact_public_art_batch():
    """One bounded public-art acquisition test; temporary files only, no storage writes."""
    import hashlib, io, os, re, tempfile
    from pathlib import Path
    from urllib.parse import urlencode, quote, urlsplit
    from urllib.request import Request, urlopen
    from urllib.error import URLError
    from PIL import Image
    targets=[
      ("soul-of-the-rose","John_William_Waterhouse_-_The_Soul_of_the_Rose,_1903.jpg","john-william-waterhouse",["the-soul-of-the-rose","my-sweet-rose"],1908),
      ("windflowers","Windswept_by_John_William_Waterhouse.jpg","john-william-waterhouse",["windflowers","windswept"],None),
      ("boreas","John_William_Waterhouse_-_Boreas_(1903).jpg","john-william-waterhouse",["boreas"],1903),
      ("rosebuds-1909","Waterhouse-gather_ye_rosebuds-1909.jpg","john-william-waterhouse",["gather-ye-rosebuds-while-ye-may"],1909),
      ("bouquet","Godward-The_Bouquet-1899.jpg","john-william-godward",["the-bouquet"],1899),
      ("loves-messenger","Loves_Messenger_Stillman_DAM.jpg","marie-spartali-stillman",["love-s-messenger","loves-messenger"],1885),
      ("music-lesson","Music_Lesson,_1877_by_Frederic_Leighton.jpg","frederic-leighton",["the-music-lesson","music-lesson"],1877),
      ("april-love","Arthur_Hughes_-_April_Love_-_Google_Art_Project.jpg","arthur-hughes",["april-love"],None),
    ]
    user_agent="ArtDiscoveryPublicArtProbe/1.0 (https://github.com/GGIANLUCAA/Tra-le-pagine-)"
    cooldown=set()
    seen=set()
    receipts=[]
    total=0
    def read(url, cap):
        host=urlsplit(url).hostname
        if host not in ("commons.wikimedia.org","upload.wikimedia.org","datasets-server.huggingface.co","huggingface.co") or urlsplit(url).scheme!="https":
            raise ValueError("unapproved host")
        if host in cooldown: raise ValueError("host on cooldown")
        try:
            with urlopen(Request(url,headers={"User-Agent":user_agent}),timeout=16) as res:
                if urlsplit(res.geturl()).scheme!="https": raise ValueError("invalid redirect")
                data=res.read(cap+1)
                if len(data)>cap: raise ValueError("byte cap")
                return data
        except HTTPError as exc:
            if exc.code in (403,429): cooldown.add(host)
            raise
        except URLError:
            cooldown.add(host)
            raise
    def json_get(url,params):
        return json.loads(read(url+"?"+urlencode(params),3_000_000))
    def error(exc): return {"error":type(exc).__name__,"http":getattr(exc,"code",None)}
    api="https://commons.wikimedia.org/w/api.php"
    names=["File:"+t[1].replace("_"," ") for t in targets]
    rights={}
    try:
        meta=json_get(api,{"action":"query","format":"json","formatversion":2,
          "prop":"imageinfo","iiprop":"url|mime|size|extmetadata","titles":"|".join(names),"redirects":1})
        for page in meta.get("query",{}).get("pages",[]):
            if not page.get("imageinfo"): continue
            info=page["imageinfo"][0]; ext=info.get("extmetadata",{})
            license=ext.get("LicenseShortName",{}).get("value","")
            copyright=ext.get("Copyrighted",{}).get("value","").lower()
            restrictions=ext.get("Restrictions",{}).get("value","")
            rights[page["title"]]=(info,license,copyright,restrictions)
    except Exception as exc:
        print("EXACT_COMMONS_METADATA",json.dumps(error(exc)))
    def verify_image(data, path):
        nonlocal total
        if total+len(data)>100_000_000: raise ValueError("total cap")
        with Image.open(io.BytesIO(data)) as im:
            if im.format not in ("JPEG","PNG","WEBP"): raise ValueError("unsupported format")
            w,h=im.size
            if min(w,h)<350 or w*h>100_000_000: raise ValueError("dimensions")
            im.verify()
        with Image.open(io.BytesIO(data)) as im: im.load()
        sha=hashlib.sha256(data).hexdigest()
        if sha in seen: raise ValueError("duplicate")
        seen.add(sha);total+=len(data);path.write_bytes(data)
        assert hashlib.sha256(path.read_bytes()).hexdigest()==sha
        return {"sha256":sha,"bytes":len(data),"width":w,"height":h}
    with tempfile.TemporaryDirectory() as tmp:
      for key,file,artist,slugs,year in targets:
        row={"work":key,"status":"HOLD","attempts":[]}
        ent=rights.get("File:"+file.replace("_"," "))
        if ent:
            info,lic,copy,restrictions=ent
            row["commons_license"]=lic
            if ("public domain" in lic.lower() or lic.lower() in ("pd","cc0","pdm")) and copy=="false" and not restrictions and info.get("mime") in ("image/jpeg","image/png"):
                try:
                    data=read(info["url"],25_000_000)
                    row.update(verify_image(data,Path(tmp)/(key+".img")),status="VERIFIED_TEMPORARY_COMMONS",source=info.get("descriptionurl"))
                except Exception as exc: row["attempts"].append({"provider":"commons",**error(exc)})
            else: row["attempts"].append({"provider":"commons","error":"rights_not_eligible"})
        else: row["attempts"].append({"provider":"commons","error":"metadata_missing"})
        # Independent dataset fallback: exact slug+artist+year, no artwork substitutions.
        # Dataset-level licence does not certify individual reproduction rights.
        if row["status"]=="HOLD" and "datasets-server.huggingface.co" not in cooldown:
            try:
                response=json_get("https://datasets-server.huggingface.co/search",{
                  "dataset":"Shuaimyself/MMArt","config":"default","split":"train",
                  "query":artist+"_"+slugs[0],"length":10})
                candidates=[]
                for item in response.get("rows",[]):
                    rr=item.get("row",{})
                    title=str(rr.get("title","")).lower().removesuffix(".jpg").removesuffix(".jpeg")
                    if rr.get("artist")!=artist:continue
                    stem=title.removeprefix(artist+"_")
                    for slug in slugs:
                        if stem==slug or re.fullmatch(re.escape(slug)+r"-[0-9]{4}",stem):
                            if year is not None and not (str(rr.get("date","")).split(".")[0]==str(year) or stem.endswith("-"+str(year))):continue
                            if rr.get("image",{}).get("src"):candidates.append(rr)
                            break
                row["hf_matches"]=len(candidates)
                if len(candidates)==1:
                    candidate=candidates[0];data=read(candidate["image"]["src"],25_000_000)
                    row.update(verify_image(data,Path(tmp)/(key+".img")),status="VERIFIED_TEMPORARY_HF_RIGHTS_HOLD",source="Shuaimyself/MMArt",dataset_image_id=candidate.get("image_id"))
                else: row["attempts"].append({"provider":"hf","error":"no_unique_exact_match"})
            except Exception as exc: row["attempts"].append({"provider":"hf",**error(exc)})
        receipts.append(row)
        print("EXACT_ART_RECEIPT",json.dumps(row,ensure_ascii=False),flush=True)
        time.sleep(1)
      good=[r for r in receipts if r["status"].startswith("VERIFIED_TEMPORARY")]
      print("EXACT_ART_BATCH",json.dumps({"requested":len(targets),"downloaded_verified":len(good),"commons_verified":sum(r["status"]=="VERIFIED_TEMPORARY_COMMONS" for r in good),"hf_rights_hold":sum(r["status"]=="VERIFIED_TEMPORARY_HF_RIGHTS_HOLD" for r in good),"bytes":total,"durable_files":0,"cloud_written":0,"cooldown":sorted(cooldown)}),flush=True)
      return len(good)==len(targets)

if __name__=="__main__":
    import os
    from pathlib import Path
    event={}
    if os.environ.get("GITHUB_EVENT_PATH"):
        event=json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
    message=(event.get("head_commit") or {}).get("message","")
    if "[exact-public-art-batch]" in message:
        if not exact_public_art_batch(): raise SystemExit(2)
    else:
        result=probe(discover("cat",1,10))
        print("WIKIDATA_ASSET_PROBE",json.dumps(result,ensure_ascii=False))
        if not result["verified"]:
            raise SystemExit(2)
