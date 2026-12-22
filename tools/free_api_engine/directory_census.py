#!/usr/bin/env python3
"""Census of public directories, not automatic execution of discovered services."""
import json, time, urllib.parse, urllib.request, urllib.error
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).parent
UA="FreeAPIEngine-Census/1.0 (https://github.com/GGIANLUCAA/Tra-le-pagine-)"
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**kw): return None
def get(host,path,params):
    url="https://"+host+path+"?"+urllib.parse.urlencode(params)
    req=urllib.request.Request(url,headers={"User-Agent":UA,"Accept":"application/json"})
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=25) as r:
        raw=r.read(30_000_001)
    if len(raw)>30_000_000:raise ValueError("directory too large")
    return json.loads(raw)
def norm(url):
    if not isinstance(url,str):return None
    p=urllib.parse.urlsplit(url)
    if p.scheme not in ("http","https") or not p.hostname or p.username or p.password:return None
    return p.hostname.lower().removeprefix("www.")+p.path.rstrip("/") + ("?"+p.query if p.query else "")
def safe(row,fields):
    return {f:row.get(f) for f in fields if isinstance(row.get(f),(str,int,float,bool,type(None)))}
report={"schema":"keyless-directory-census-v1","sources":[],"rows":[],"unverified":[]}
existing=set()
for name in ("keyless-discovery-20261204.json","keyless-directory-expansion-20261204.json","expanded-directory-sources-20261204.json"):
    p=ROOT/"evidence"/name
    if p.exists():
        for row in json.loads(p.read_text())["items"]:
            k=norm(row.get("docs_url"))
            if k:existing.add(k)
baseline=len(existing)
for typ in ("api","mcp"):
    stats={"source":"API Atlas","type":typ,"status":"PARTIAL","pages":0,"count":0,"new_docs":0}
    cursor=None;seen_cursors=set()
    try:
        for i in range(10):
            params={"type":typ,"auth":"No authentication","limit":2000}
            if cursor:params["cursor"]=cursor
            data=get("www.atlasapi.space","/api/v1/catalog",params)
            entries=data["entries"]
            if not isinstance(entries,list):raise ValueError("unexpected entries")
            stats["pages"]+=1
            for row in entries:
                if not isinstance(row,dict):continue
                if row.get("auth")!="No authentication":continue
                stats["count"]+=1
                record=safe(row,("id","slug","name","type","category","auth","pricing","baseUrl","docsUrl","githubUrl","freeTier"))
                record.update(source="API Atlas",status="DECLARED_NO_AUTH_UNVERIFIED",execution_allowed=False)
                report["rows"].append(record)
                k=norm(row.get("docsUrl") or row.get("baseUrl") or row.get("githubUrl"))
                if k and k not in existing:
                    existing.add(k);stats["new_docs"]+=1
            cursor=data.get("nextCursor")
            if not cursor:stats["status"]="COMPLETE";break
            if cursor in seen_cursors:raise ValueError("repeated cursor")
            seen_cursors.add(cursor);time.sleep(2)
    except (ValueError,TypeError,KeyError,OSError) as exc:
        stats.update(status="PARTIAL_OR_UNAVAILABLE",error=type(exc).__name__)
        if isinstance(exc,urllib.error.HTTPError):stats["http_status"]=exc.code
    report["sources"].append(stats)
    time.sleep(2)
stats={"source":"Free Public APIs","status":"UNAVAILABLE","count":0}
try:
    data=get("www.freepublicapis.com","/api/apis",{"limit":2000,"sort":"all"})
    if isinstance(data,dict):
        stats["response_keys"]=list(data.keys())
        data=data.get("apis") or data.get("data") or data.get("items") or []
    if not isinstance(data,list):raise ValueError("unexpected directory")
    stats["count"]=len(data);stats["status"]="RECEIVED"
    if data and isinstance(data[0],dict):stats["record_keys"]=list(data[0].keys())
    # Preserve source fields in artifact; do not infer no authentication from omission.
    report["unverified"]=[safe(row,("id","name","title","url","website","docsUrl","auth","authentication","pricing","health","category","freeTier")) for row in data if isinstance(row,dict)]
    Path("freepublicapis-source.json").write_text(json.dumps(data,ensure_ascii=False),encoding="utf-8")
except (ValueError,TypeError,KeyError,OSError) as exc:
    stats["error"]=type(exc).__name__
    if isinstance(exc,urllib.error.HTTPError):stats["http_status"]=exc.code
report["sources"].append(stats)
report["summary"]={"baseline_normalized_docs":baseline,"total_normalized_docs":len(existing),"atlas_declared_noauth_by_type":dict(Counter(r.get("type") for r in report["rows"])),"note":"Document links and catalog declarations only; no upstream operation tests. MCP entries are not APIs and may require installation."}
Path("directory-census.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print("CENSUS_SUMMARY",json.dumps({"sources":report["sources"],"summary":report["summary"]}),flush=True)
