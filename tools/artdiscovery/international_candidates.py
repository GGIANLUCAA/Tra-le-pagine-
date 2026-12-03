"""International candidate batch. Reference-only; no image acquisition."""
import re
import xml.etree.ElementTree as ET
from urllib.parse import urlencode, quote
import pilot

def japan_search(term,page,limit):
    size=min(limit,20)
    doc=pilot.api("https://jpsearch.go.jp/api/item/search/jps-cross",
        {"keyword":term,"f-contents":"image","size":size,"from":(page-1)*size})
    rows=doc.get("list")
    if not isinstance(rows,list): raise ValueError("Japan Search invalid response")
    for row in rows:
        ident=row.get("id")
        common=row.get("common") or {}
        if not isinstance(ident,str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,250}",ident):
            continue
        if not isinstance(common,dict): continue
        title=common.get("titleEn") or common.get("title")
        if not isinstance(title,str) or not title.strip(): continue
        yield {"id":"jps:"+ident,"source":"Japan Search","title":title,
               "source_url":"https://jpsearch.go.jp/item/"+quote(ident,safe=""),
               "reported_license":common.get("contentsRightsType"),
               "download_allowed":False,"rights_evidence":None}

def gallica(term,page,limit):
    size=min(limit,20)
    literal=str(term).replace("\\"," ").replace('"'," ").strip()
    url="https://gallica.bnf.fr/SRU?"+urlencode({"operation":"searchRetrieve","version":"1.2",
        "query":'dc.type any image and gallica any "'+literal+'"',
        "startRecord":(page-1)*size+1,"maximumRecords":size})
    raw=pilot.fetch(url,5_000_000)
    if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
        raise ValueError("XML declarations not permitted")
    try: root=ET.fromstring(raw)
    except ET.ParseError as exc: raise ValueError("Gallica invalid XML") from exc
    ns={"srw":"http://www.loc.gov/zing/srw/","dc":"http://purl.org/dc/elements/1.1/"}
    if root.tag!="{http://www.loc.gov/zing/srw/}searchRetrieveResponse" or root.find(".//srw:diagnostics",ns) is not None:
        raise ValueError("Gallica search failed")
    for row in root.findall(".//srw:recordData",ns):
        title=row.findtext(".//dc:title",namespaces=ns)
        links=[x.text or "" for x in row.findall(".//dc:identifier",ns)]
        link=next((x for x in links if re.fullmatch(r"https?://gallica\.bnf\.fr/ark:/12148/[A-Za-z0-9]+",x)),None)
        if not title or not link: continue
        link=link.replace("http://","https://",1)
        yield {"id":"gallica:"+link.rsplit("/",1)[-1],"source":"Gallica (BnF)",
               "title":title,"artist":row.findtext(".//dc:creator",namespaces=ns),
               "source_url":link,"download_allowed":False,"rights_evidence":None}

BATCH={"japan_search":japan_search,"gallica":gallica}
