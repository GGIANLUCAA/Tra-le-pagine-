#!/usr/bin/env python3
"""Public catalogue inventory, bounded public requests; no credentials."""
import csv,io,json,time,urllib.request,urllib.error,urllib.parse,xml.etree.ElementTree as ET
from pathlib import Path
from collections import Counter
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**kw):return None
def get(url,cap=8_000_000,timeout=20):
    req=urllib.request.Request(url,headers={"User-Agent":"FreeAPIEngine/1.0 (https://github.com/GGIANLUCAA/Tra-le-pagine-)","Accept":"*/*"})
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=timeout) as r:raw=r.read(cap+1)
    if len(raw)>cap:raise ValueError("SIZE_CAP")
    return raw
def j(url,cap=8_000_000):return json.loads(get(url,cap))
def q(url,params):return url+"?"+urllib.parse.urlencode(params)
def fail(e):return {"status":"UNAVAILABLE","error":type(e).__name__,"http":getattr(e,"code",None)}
out=Path("global-expansion");out.mkdir(exist_ok=True)
summary={}
def save(name,rows,kind,extra=None):
    (out/(name+".json")).write_text(json.dumps(rows,ensure_ascii=False),encoding="utf-8")
    summary[name]={"status":"RECEIVED","kind":kind,"count":len(rows),**(extra or {})}
    print("SOURCE_RESULT",name,json.dumps(summary[name]),flush=True)
def error(name,e):
    summary[name]=fail(e);print("SOURCE_RESULT",name,json.dumps(summary[name]),flush=True)
# Official Tokyo export: catalogue metadata only, not dataset content.
try:
    raw=get("https://data.storage.data.metro.tokyo.lg.jp/digitalservice/130001_tokyo_opendata_api_list.csv",130_000_000,45)
    csv.field_size_limit(2_000_000)
    try:s=raw.decode("utf-8-sig")
    except UnicodeDecodeError:s=raw.decode("cp932")
    reader=csv.DictReader(io.StringIO(s))
    headers=reader.fieldnames or []
    rows=[];urls=set();data_ids=set();count=0
    for row in reader:
        count+=1
        found=[]
        for k,v in row.items():
            if isinstance(v,str) and v.startswith("https://service.api.metro.tokyo.lg.jp/"):
                try:
                    p=urllib.parse.urlsplit(v)
                    if p.hostname=="service.api.metro.tokyo.lg.jp" and not p.username and not p.password:
                        found.append(v[:1500]);urls.add(v)
                except ValueError:pass
        # only relevant metadata, no contact or personal identifiers
        slim={k:v[:300] for k,v in row.items() if isinstance(k,str) and isinstance(v,str) and any(t in k.lower() for t in ("datasetid","dataset_id","resourceid","resource_id","データセットid","データセット名","api名","title","category")) and not any(t in k.lower() for t in ("contact","担当","連絡","メール","電話"))}
        if found:rows.append({"endpoint_urls":found,**slim,"execution_allowed":False})
    save("tokyo",rows,"official_endpoint_catalogue",{"csv_rows":count,"unique_endpoint_urls":len(urls),"columns":headers[:40],"source":"https://data.storage.data.metro.tokyo.lg.jp/digitalservice/130001_tokyo_opendata_api_list.csv","attribution":"Tokyo Metropolitan Government Open Data Catalogue, CC BY 4.0; selected endpoint and metadata fields","not_runtime_tested":True})
except (OSError,ValueError,TypeError,KeyError,csv.Error) as e:error("tokyo",e)
# China's publicly advertised service; parse security declarations separately.
try:
    spec=j("https://uapis.cn/openapi.json")
    rows=[]
    for path,obj in spec["paths"].items():
        if not isinstance(obj,dict):continue
        for method,op in obj.items():
            if method not in ("get","post","put","delete","patch") or not isinstance(op,dict):continue
            security=op.get("security",spec.get("security"))
            state="UNSPECIFIED_AUTH" if security is None else "DECLARED_NO_AUTH" if security==[] else "DECLARED_OPTIONAL_AUTH" if isinstance(security,list) and {} in security else "AUTH_REQUIRED"
            rows.append({"path":path,"method":method.upper(),"operation_id":op.get("operationId"),"tags":op.get("tags"),"auth":state,"execution_allowed":False})
    save("uapi_china",rows,"openapi_operations",{"auth_counts":dict(Counter(r["auth"] for r in rows)),"source":"https://uapis.cn/openapi.json","note":"Provider pricing documents anonymous quota; check operation individually."})
except (OSError,ValueError,TypeError,KeyError) as e:error("uapi_china",e)
# Singapore listing: limited pages per cycle; stop immediately on rate limit.
rows={}
try:
    pages=0;total=None
    for page in range(1,21):
        d=j(q("https://api-production.data.gov.sg/v2/public/api/datasets",{"page":page}))["data"]
        total=d.get("totalRowCount") or d.get("rowCount")
        batch=d["datasets"]
        if not batch:break
        before=len(rows)
        for r in batch:
            if isinstance(r,dict) and r.get("datasetId"):
                rows[r["datasetId"]]={k:r.get(k) for k in ("datasetId","name","format","lastUpdatedAt")}
        if len(rows)==before:break
        pages+=1
        if page>=d.get("pages",99999):break
        time.sleep(2.6)
    save("singapore",list(rows.values()),"dataset_index_partial",{"pages_retrieved":pages,"advertised_total":total,"complete":type(total) is int and len(rows)==total})
except (OSError,ValueError,TypeError,KeyError) as e:
    if rows:save("singapore",list(rows.values()),"dataset_index_partial",{"pages_retrieved":pages,"advertised_total":total,"stop":fail(e)})
    else:error("singapore",e)
# One bounded public catalogue call per region, no retries.
portals=[
 ("new_zealand","https://catalogue.data.govt.nz/api/3/action/package_list"),
 ("argentina","https://datos.gob.ar/api/3/action/package_list"),
 ("japan_bodik","https://data.bodik.jp/api/3/action/package_list"),
 ("south_africa","https://data.openup.org.za/api/3/action/package_list"),
 ("humanitarian","https://data.humdata.org/api/3/action/package_list"),
 ("canada","https://open.canada.ca/data/en/api/3/action/package_list"),
 ("switzerland","https://opendata.swiss/api/3/action/package_list"),
 ("italy","https://www.dati.gov.it/opendata/api/3/action/package_list")]
for name,url in portals:
    try:
        d=j(url,32_000_000);r=d["result"]
        if not isinstance(r,list) or not all(isinstance(x,str) for x in r):raise ValueError("SCHEMA")
        save(name,sorted(set(r)),"dataset_identifiers",{"source":url})
    except (OSError,ValueError,TypeError,KeyError) as e:error(name,e)
    time.sleep(1)
# Media endpoints: read-only metadata samples, no copyrighted file downloads.
media=[
 ("ndl_japan",q("https://ndlsearch.ndl.go.jp/api/opensearch",{"title":"日本","cnt":2}),"xml","item"),
 ("gallica",q("https://gallica.bnf.fr/SRU",{"operation":"searchRetrieve","version":"1.2","query":"dc.type any image","maximumRecords":2}),"xml","record"),
 ("doaj",q("https://doaj.org/api/search/journals/medicine",{"pageSize":2}),"json","results"),
 ("library_congress",q("https://www.loc.gov/film-and-videos/",{"fo":"json","q":"public domain","c":2}),"json","results"),
 ("archive_audio",q("https://archive.org/advancedsearch.php",{"q":"mediatype:audio AND licenseurl:*publicdomain*","fl[]":"identifier","rows":2,"output":"json"}),"json","response.docs"),
 ("gutenberg_catalog","https://www.gutenberg.org/cache/epub/feeds/pg_catalog.csv","csv","Title"),
 ("pubmed",q("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi",{"db":"pubmed","term":"history","retmode":"json","retmax":2}),"json","esearchresult.idlist"),
 ("japan_search",q("https://jpsearch.go.jp/api/item/search/jps-cross",{"keyword":"浮世絵","size":2}),"json","list"),
]
for name,url,kind,field in media:
    try:
        raw=get(url,35_000_000 if kind=="csv" else 3_000_000)
        if kind=="xml":
            if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():raise ValueError("XML")
            root=ET.fromstring(raw);n=sum(el.tag.split("}")[-1]==field for el in root.iter())
        elif kind=="csv":
            reader=csv.DictReader(io.StringIO(raw.decode("utf-8-sig")));n=sum(bool(r.get(field)) for r in reader)
            if n: (out/(name+".csv")).write_bytes(raw)
        else:
            d=json.loads(raw)
            for k in field.split("."):d=d[k]
            n=len(d) if isinstance(d,list) else 0
        summary[name]={"status":"DATA_OK" if n else "EMPTY_RESULT","kind":"book_catalog_records" if kind=="csv" else "media_metadata_sample","count":n,"source":url}
        print("SOURCE_RESULT",name,json.dumps(summary[name]),flush=True)
    except (OSError,ValueError,TypeError,KeyError,ET.ParseError,csv.Error) as e:error(name,e)
    time.sleep(1)
(out/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
print("GLOBAL_V2_SUMMARY",json.dumps(summary,ensure_ascii=True),flush=True)
