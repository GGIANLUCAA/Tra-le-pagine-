#!/usr/bin/env python3
"""Read public API directories, keep declarations distinct from runtime evidence."""
import json, urllib.request, urllib.error, urllib.parse, time
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).parent
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**kw): return None
def get(url):
    req=urllib.request.Request(url,headers={"Accept":"application/json","User-Agent":"FreeAPIEngine/1.0 (https://github.com/GGIANLUCAA/Tra-le-pagine-)"})
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=18) as res:
        raw=res.read(16_000_001)
    if len(raw)>16_000_000:raise ValueError("oversized")
    return json.loads(raw)
def norm(u):
    if not isinstance(u,str):return None
    p=urllib.parse.urlsplit(u)
    if p.scheme not in ("http","https") or not p.hostname or p.username or p.password:return None
    return p.hostname.lower().removeprefix("www.")+p.path.rstrip("/") + ("?"+p.query if p.query else "")
def docs(row):
    return next((row[k] for k in ("documentation","docs_url","docsUrl","docs","website","link","url","Link") if isinstance(row.get(k),str) and norm(row[k])),None)
def auth(row):
    for k in ("auth","authentication","Auth","authType","auth_type"):
        v=row.get(k)
        if isinstance(v,str):
            x=v.strip().lower()
            if x in ("no","none","no auth","no authentication","no key","keyless","not required"):return "DECLARED_NO_AUTH"
            return "OTHER_OR_UNKNOWN"
    return "UNKNOWN"
existing=set()
for name in ("keyless-discovery-20261204.json","keyless-directory-expansion-20261204.json","expanded-directory-sources-20261204.json"):
    for row in json.loads((ROOT/"evidence"/name).read_text())["items"]:
        k=norm(row.get("docs_url"))
        if k:existing.add(k)
baseline=len(existing)
report={"schema":"api-meta-search-v2","sources":[],"records":[],"samples":[]}
def save(source,rows,default=None):
    if not isinstance(rows,list):raise ValueError("expected rows")
    stats={"source":source,"status":"RECEIVED","rows":len(rows),"new_declared_docs":0}
    c=Counter()
    for row in rows:
        if not isinstance(row,dict):continue
        state=auth(row)
        if state=="UNKNOWN" and default:state=default
        c[state]+=1
        u=docs(row)
        item={"source":source,"name":row.get("name") or row.get("title") or row.get("API"),"docs_url":u,"category":row.get("category"),"auth_state":state,"execution_allowed":False}
        for k in ("slug","id","up","checked_at","health","avg_reliability","cors","test_url","endpoint","methods"):
            if k in row:item[k]=row[k]
        report["records"].append(item)
        key=norm(u)
        if key and state=="DECLARED_NO_AUTH" and key not in existing:
            existing.add(key);stats["new_declared_docs"]+=1
    stats["auth_counts"]=dict(c)
    stats["sample_keys"]=list(rows[0]) if rows and isinstance(rows[0],dict) else []
    report["sources"].append(stats)
def error(source,e):
    report["sources"].append({"source":source,"status":"UNAVAILABLE","error":type(e).__name__,"http":getattr(e,"code",None)})
try:
    d=get("https://freeapi.today/api.json")
    save("Free API Today",d["entries"],"DECLARED_NO_AUTH")
    report["sources"][-1].update(generated_at=d.get("generated_at"),status_source=d.get("status_source"),up_count=sum(r.get("up") is True for r in d["entries"]),attribution="Free API Today, https://freeapi.today/open-data/; CC BY 4.0; selected fields extracted.")
except (OSError,ValueError,TypeError,KeyError) as e:error("Free API Today",e)
time.sleep(2)
try:
    d=get("https://www.freepublicapis.com/api/apis?limit=2000&sort=all")
    if isinstance(d,dict):d=d.get("apis") or d.get("data") or d.get("items")
    save("FreePublicAPIs",d,"DIRECTORY_CLAIM_AT_LEAST_ONE_KEYLESS")
    report["sources"][-1]["method_count"]=sum(len(r.get("methods") or []) for r in d if isinstance(r,dict) and isinstance(r.get("methods"),list))
    report["sources"][-1]["health_present"]=sum(r.get("health") is not None for r in d if isinstance(r,dict))
except (OSError,ValueError,TypeError,KeyError) as e:error("FreePublicAPIs",e)
time.sleep(2)
try:
    rows=[]
    for page in range(1,21):
        u="https://publicapis.lol/api/apis?"+urllib.parse.urlencode({"auth":"No","page":page})
        d=get(u)
        batch=d if isinstance(d,list) else d.get("apis") or d.get("entries") or d.get("data")
        if not isinstance(batch,list):raise ValueError("unknown pagination schema")
        if not batch:break
        fingerprint=json.dumps(batch,sort_keys=True)
        if page>1 and fingerprint==previous:break
        previous=fingerprint;rows.extend(batch)
        if isinstance(d,list) or (isinstance(d,dict) and (d.get("totalPages")==page or d.get("hasMore") is False)):break
        time.sleep(2)
    save("PublicAPIs.lol",rows)
except (OSError,ValueError,TypeError,KeyError) as e:
    if rows:save("PublicAPIs.lol partial",rows)
    error("PublicAPIs.lol",e)
time.sleep(2)
for kind in ("datasets","spaces"):
    try:
        rows={}
        for q in ("public-apis","free-api","keyless"):
            data=get("https://huggingface.co/api/"+kind+"?"+urllib.parse.urlencode({"search":q,"limit":100}))
            if not isinstance(data,list):raise ValueError("unexpected list")
            for r in data:
                if isinstance(r,dict) and isinstance(r.get("id"),str):
                    rows[r["id"]]={"id":r["id"],"downloads":r.get("downloads"),"likes":r.get("likes"),"tags":r.get("tags"),"status":"SOURCE_CANDIDATE_ONLY"}
            time.sleep(2)
        report["samples"].extend(dict(r,kind=kind) for r in rows.values())
        report["sources"].append({"source":"Hugging Face "+kind,"status":"RECEIVED","rows":len(rows),"note":"search results, not verified anonymous APIs"})
    except (OSError,ValueError,TypeError,KeyError) as e:error("Hugging Face "+kind,e)
report["summary"]={"baseline_docs":baseline,"new_declared_docs":len(existing)-baseline,"total_declared_docs":len(existing),"records":len(report["records"]),"hf_candidates":len(report["samples"])}
Path("meta-search-report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
print("META_SEARCH_SUMMARY",json.dumps({"sources":report["sources"],"summary":report["summary"]}),flush=True)
# Compact extraction for durable repository import via job logs, no payloads or credentials.
new_seen=set()
for r in report["records"]:
    k=norm(r["docs_url"])
    if k and r["auth_state"]=="DECLARED_NO_AUTH" and k not in new_seen:
        new_seen.add(k)
        print("META_DOC",json.dumps({k:r.get(k) for k in ("name","docs_url","category","source","auth_state")},ensure_ascii=True),flush=True)
