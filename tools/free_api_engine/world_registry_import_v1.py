#!/usr/bin/env python3
"""Read one public registry export, never call imported endpoints."""
import json,urllib.request,hashlib,subprocess,shutil,io
from pathlib import Path
from collections import Counter
from urllib.parse import urlsplit
URL="https://raw.githubusercontent.com/datenoio/dataportals-registry/main/data/datasets/catalogs.jsonl.zst"
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**kw):return None
with urllib.request.build_opener(NoRedirect()).open(urllib.request.Request(URL,headers={"User-Agent":"FreeAPIEngine/1.0"}),timeout=45) as r:
    raw=r.read(50_000_001)
if len(raw)>50_000_000:raise ValueError("compressed size cap")
Path("registry.zst").write_bytes(raw)
p=subprocess.Popen(["zstd","-dc","registry.zst"],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
rows=[];ids=set();urls=set();types=Counter();countries=Counter();endpoint_types=Counter();open_api=0;total_bytes=0
def valid(u):
    if not isinstance(u,str):return False
    try:
        x=urlsplit(u)
        return x.scheme in ("https","http") and bool(x.hostname) and not x.username and not x.password
    except ValueError:return False
try:
    for line in p.stdout:
        total_bytes+=len(line)
        if total_bytes>180_000_000 or len(line)>1_000_000:raise ValueError("uncompressed cap")
        if not line.strip():continue
        d=json.loads(line)
        uid=d.get("uid") or d.get("id")
        if not isinstance(uid,str) or uid in ids:continue
        ids.add(uid)
        mode=d.get("access_mode") or []
        owner=d.get("owner") or {}
        country=(owner.get("location") or {}).get("country") or {}
        country=country.get("id") if isinstance(country,dict) else None
        if country:countries[country]+=1
        typ=d.get("catalog_type") or "unknown";types[typ]+=1
        endpoints=[]
        for e in d.get("endpoints") or []:
            if not isinstance(e,dict) or not valid(e.get("url")):continue
            u=e["url"]
            # Keep published addresses as reference only; skip credentials in queries.
            if any(k in urlsplit(u).query.lower() for k in ("api_key=","apikey=","token=","password=","secret=")):continue
            endpoints.append({"type":e.get("type"),"url":u,"version":e.get("version")})
            urls.add(u);endpoint_types[str(e.get("type"))]+=1
        is_open=mode==["open"] and d.get("api") is True and d.get("status")=="active"
        if is_open:open_api+=1
        rows.append({"uid":uid,"name":d.get("name"),"link":d.get("link") if valid(d.get("link")) else None,"catalog_type":typ,"country":country,"access_mode":mode,"status":d.get("status"),"api":d.get("api"),"api_status":d.get("api_status"),"endpoints":endpoints,"execution_allowed":False})
    if p.wait()!=0:raise ValueError("decompress failed")
finally:
    if p.poll() is None:p.kill();p.wait()
summary={"records":len(rows),"unique_documented_endpoint_urls":len(urls),"catalogs_with_endpoint":sum(bool(r["endpoints"]) for r in rows),"active_open_api_declared":open_api,"country_codes_in_owner_metadata":len(countries),"catalog_types":dict(types),"top_endpoint_types":endpoint_types.most_common(20),"source":URL,"source_sha256":hashlib.sha256(raw).hexdigest(),"attribution":"Dateno dataportals-registry, CC BY 4.0, https://github.com/datenoio/dataportals-registry; extracted selected fields","note":"Open access declarations do not establish no registration, cost, uptime or anonymous execution. No upstream calls."}
Path("registry-census.json").write_text(json.dumps({"summary":summary,"items":rows},ensure_ascii=False),encoding="utf-8")
print("REGISTRY_SUMMARY",json.dumps(summary),flush=True)
