"""Museum/library adapters; reference-only unless a verified asset gate permits acquisition."""
import re
import pilot

def wellcome(term, page, limit):
    doc=pilot.api("https://api.wellcomecollection.org/catalogue/v2/works",{
        "query":term,"page":page,"pageSize":min(limit,20),"include":"contributors,production,images"})
    if not isinstance(doc.get("results"),list):
        raise ValueError("Wellcome invalid response")
    for row in doc["results"]:
        ident=row.get("id","")
        title=row.get("title")
        if not isinstance(ident,str) or not re.fullmatch(r"[a-z0-9]{8}",ident) or not isinstance(title,str) or not title.strip():
            continue
        yield {"id":"wellcome:"+ident,"source":"Wellcome Collection","title":title,
               "source_url":"https://wellcomecollection.org/works/"+ident,
               "download_allowed":False,"rights_evidence":None}

def princeton(term,page,limit):
    doc=pilot.api("https://data.artmuseum.princeton.edu/search",{
        "q":term,"type":"artobjects","size":min(limit,20),"from":(page-1)*min(limit,20)})
    hits=doc.get("hits",{}).get("hits")
    if not isinstance(hits,list) or doc.get("timed_out") is True:
        raise ValueError("Princeton invalid or timed-out response")
    for hit in hits:
        row=hit.get("_source") or {}
        ident=str(row.get("objectid") or "")
        title=row.get("displaytitle")
        if not ident.isdigit() or not isinstance(title,str) or not title.strip():
            continue
        yield {"id":"princeton:"+ident,"source":"Princeton University Art Museum",
               "title":title,"artist":row.get("displaymaker"),"date":row.get("displaydate"),
               "source_url":"https://artmuseum.princeton.edu/collections/objects/"+ident,
               "download_allowed":False,"rights_evidence":None}

def internet_archive(term,page,limit):
    # Quote literal search text; do not allow user terms to inject query clauses.
    query='"'+str(term).replace('\\',' ').replace('"',' ').strip()+'" AND mediatype:image'
    doc=pilot.api("https://archive.org/advancedsearch.php",{
        "q":query,"fl[]":"identifier,title","rows":min(limit,20),"page":page,
        "sort[]":"identifier asc","output":"json"})
    rows=doc.get("response",{}).get("docs")
    if not isinstance(rows,list):
        raise ValueError("Internet Archive invalid response")
    for row in rows:
        ident=row.get("identifier")
        title=row.get("title")
        if not isinstance(ident,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,199}",ident):
            continue
        if not isinstance(title,str) or not title.strip():
            continue
        yield {"id":"ia:"+ident,"source":"Internet Archive","title":title,
               "source_url":"https://archive.org/details/"+ident,
               "download_allowed":False,"rights_evidence":None}

def smk(term,page,limit,*,acquire=True):
    from urllib.parse import urlencode
    from smk_asset_probe import eligible, RIGHTS
    size=min(limit,20)
    doc=pilot.api("https://api.smk.dk/api/v1/art/search/",{
        "keys":term,"rows":size,"offset":(page-1)*size,
        "filters":"[has_image:true]"})
    if not isinstance(doc.get("items"),list):
        raise ValueError("SMK invalid response")
    for row in doc["items"]:
        ident=row.get("id","")
        number=row.get("object_number")
        if not isinstance(ident,str) or not re.fullmatch(r"[0-9]+_object",ident):
            continue
        if not isinstance(number,str) or not number.strip():
            continue
        titles=[t for t in (row.get("titles") or []) if isinstance(t,dict)]
        ordered=sorted(titles,key=lambda t:not str(t.get("language","")).lower().startswith("en"))
        title=next((v for t in ordered for v in (t.get("translation"),t.get("title"))
                    if isinstance(v,str) and v.strip()),None)
        if not title: continue
        artist="; ".join(p["creator"] for p in (row.get("production") or [])
                        if isinstance(p,dict) and isinstance(p.get("creator"),str))
        preview = eligible(row) if acquire else None
        yield {"id":"smk:"+ident,"source":"SMK National Gallery of Denmark",
               "title":title,"artist":artist,"source_url":"https://api.smk.dk/api/v1/art/?"+urlencode({"object_number":number}),
               "reported_public_domain":row.get("public_domain"),
               "reported_license":row.get("rights"),"image_url":preview,
               "asset_kind":"museum_thumbnail" if preview else None,
               "download_allowed":bool(preview),
               "rights_evidence":("SMK public_domain=true; "+RIGHTS) if preview else None}

def smk_reference(term,page,limit):
    yield from smk(term,page,limit,acquire=False)

CANDIDATES={"wellcome":wellcome,"princeton":princeton,"internet_archive":internet_archive,"smk":smk_reference}
