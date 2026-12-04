"""Bounded Wikidata discovery by depicted subject; no image copying or reuse grant."""
import json
import re
from urllib.parse import quote
import pilot

API = "https://www.wikidata.org/w/api.php"
SUBJECTS = {"cat": "Q146", "dog": "Q144"}
QID = re.compile(r"Q[1-9][0-9]*")

def discover(subject, page=1, limit=6):
    if subject not in SUBJECTS or type(page) is not int or not 1 <= page <= 50 or type(limit) is not int or not 1 <= limit <= 20:
        raise ValueError("unsupported subject or bounds")
    sid = SUBJECTS[subject]
    result = pilot.api(API, {"action":"query","format":"json","formatversion":2,
        "list":"search","srnamespace":0,"srsearch":"haswbstatement:P31=Q3305213 haswbstatement:P180="+sid,
        "srlimit":limit,"sroffset":(page-1)*limit,"maxlag":5})
    hits = result.get("query", {}).get("search")
    if result.get("error") or not isinstance(hits,list):
        raise ValueError("Wikidata search unavailable")
    ids = list(dict.fromkeys(x["title"] for x in hits if isinstance(x,dict)
        and isinstance(x.get("title"),str) and QID.fullmatch(x["title"])))[:limit]
    if not ids:
        return []
    response=pilot.api(API, {"action":"wbgetentities","format":"json","ids":"|".join(ids),
        "props":"labels|claims","languages":"en|it|fr","languagefallback":1,"maxlag":5})
    entities=response.get("entities")
    if response.get("error") or not isinstance(entities,dict):
        raise ValueError("Wikidata entities unavailable")
    def values(entity, prop):
        for claim in entity.get("claims",{}).get(prop,[]):
            if claim.get("rank")=="deprecated":
                continue
            snak=claim.get("mainsnak",{})
            if snak.get("snaktype")=="value":
                yield snak.get("datavalue",{}).get("value")
    def item_ids(entity, prop):
        return {v.get("id") for v in values(entity,prop) if isinstance(v,dict)}
    rows=[]
    for ident in ids:
        e=entities.get(ident,{})
        if "Q3305213" not in item_ids(e,"P31") or sid not in item_ids(e,"P180"):
            continue
        files=[v for v in values(e,"P18") if isinstance(v,str) and 1<=len(v)<=240
            and not any(c in v for c in "|<>\\/\r\n") and re.search(r"\.(jpg|jpeg|png|webp)$",v,re.I)]
        if not files:
            continue
        labels=e.get("labels",{})
        title=next((labels[k].get("value") for k in ("en","it","fr")
            if isinstance(labels.get(k),dict) and labels[k].get("value")),ident)
        rows.append({"id":"wikidata:"+ident,"source":"WIKIDATA","title":title,
            "subject":subject,"source_url":"https://www.wikidata.org/wiki/"+ident,
            "commons_file":files[0],"commons_reference":"https://commons.wikimedia.org/wiki/File:"+quote(files[0].replace(" ","_"),safe=""),
            "download_allowed":False,"rights_evidence":None,"reuse_status":"UNKNOWN"})
    return rows

if __name__=="__main__":
    import time
    first=discover("cat",1,10)
    time.sleep(2)
    second=discover("cat",2,10)
    rows=first+second
    unique=len({r["id"] for r in rows})
    print("WIKIDATA_DISCOVERY",json.dumps({"first":len(first),"second":len(second),"unique":unique,"downloads":0,"records":rows},ensure_ascii=False))
    if not first or not second or unique!=len(rows):
        raise SystemExit(2)
