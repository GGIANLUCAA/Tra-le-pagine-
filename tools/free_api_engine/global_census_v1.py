#!/usr/bin/env python3
"""Global discovery: catalogue metadata and small read-only requests, no media downloads."""
import os,json,time,csv,io,urllib.parse,urllib.request,urllib.error,xml.etree.ElementTree as ET
from pathlib import Path
from collections import Counter
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**kw): return None
def get(url,cap=4_000_000,headers=None):
    req=urllib.request.Request(url,headers={"User-Agent":"FreeAPIEngine/1.0 (https://github.com/GGIANLUCAA/Tra-le-pagine-)","Accept":"*/*",**(headers or {})})
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=18) as res: raw=res.read(cap+1)
    if len(raw)>cap: raise ValueError("SIZE_CAP")
    return raw
def j(url,cap=4_000_000,headers=None):return json.loads(get(url,cap,headers))
def query(base,params):return base+"?"+urllib.parse.urlencode(params)
def clean_url(u):
    if not isinstance(u,str):return None
    p=urllib.parse.urlsplit(u)
    if p.scheme not in ("https","http") or not p.hostname or p.username or p.password:return None
    return u[:1000]
out={"schema":"global-discovery-v1","catalogs":[],"searches":[],"apify":[],"records":[],"notes":"Metadata only; search hits and datasets are not verified keyless API counts. No actor execution or media downloads."}
def fail(name,e):
    return {"source":name,"status":"UNAVAILABLE","error":type(e).__name__,"http":getattr(e,"code",None)}
def record(source,rows,kind):
    out["catalogs"].append({"source":source,"status":"RECEIVED","kind":kind,"count":len(rows)})
    out["records"].append({"source":source,"kind":kind,"rows":rows})
# Only fixed public catalogues. Retain minimal IDs/title/URLs, not incidental personal contacts.
try:
    d=j("https://resource.data.one.gov.hk/opendata/open-data-list/open-data-dataset-list-en.json",40_000_000)
    if isinstance(d,dict):
        ks=list(d.keys())
        print("HK_ROOT_KEYS",ks[:20],flush=True)
        d=next((v for v in d.values() if isinstance(v,list)),None)
    if not isinstance(d,list):raise ValueError("SCHEMA")
    print("HK_ROW_KEYS",list(d[0])[:30] if d and isinstance(d[0],dict) else [],flush=True)
    rows=[]
    for r in d:
        if not isinstance(r,dict):continue
        row={k:v for k,v in r.items() if isinstance(v,(str,int,float)) and any(t in k.lower() for t in ("datasetid","dataset id","title","name","format","url","resourceid","resource id")) and not any(t in k.lower() for t in ("contact","person","email","phone"))}
        rows.append(row)
    record("Hong Kong DATA.GOV.HK",rows,"dataset_index")
except (OSError,ValueError,TypeError,KeyError) as e:out["catalogs"].append(fail("Hong Kong DATA.GOV.HK",e))
try:
    raw=get("https://data.gov.tw/datasets/export/csv",70_000_000)
    reader=csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    print("TAIWAN_COLUMNS",reader.fieldnames,flush=True)
    rows=[]
    for r in reader:
        # Keep only useful catalog fields, never contact details.
        row={k:v for k,v in r.items() if isinstance(k,str) and any(t in k.lower() for t in ("資料集名稱","資料集識別碼","資料集編號","下載","格式","dataset name","dataset id","download","format","計費")) and "聯絡" not in k}
        rows.append(row)
    if not rows or not any(rows):raise ValueError("SCHEMA")
    record("Taiwan data.gov.tw",rows,"dataset_index")
except (OSError,ValueError,TypeError,KeyError,csv.Error) as e:out["catalogs"].append(fail("Taiwan data.gov.tw",e))
try:
    d=j("https://api-production.data.gov.sg/v2/public/api/datasets")
    root=d.get("data",d)
    rows=root if isinstance(root,list) else root.get("datasets")
    if not isinstance(rows,list):raise ValueError("SCHEMA")
    record("Singapore data.gov.sg",[{k:r.get(k) for k in ("datasetId","name","title","format","lastUpdatedAt")} for r in rows if isinstance(r,dict)],"dataset_index_page")
    out["catalogs"][-1]["pagination"]={k:v for k,v in root.items() if isinstance(v,(str,int,bool,type(None))) and ("page" in k.lower() or "total" in k.lower() or "count" in k.lower())} if isinstance(root,dict) else {}
except (OSError,ValueError,TypeError,KeyError) as e:out["catalogs"].append(fail("Singapore data.gov.sg",e))
try:
    d=j("https://data.opencity.in/api/3/action/package_list",8_000_000)
    rows=d["result"]
    if not isinstance(rows,list):raise ValueError("SCHEMA")
    record("India OpenCity CKAN", [r for r in rows if isinstance(r,str)],"dataset_index")
except (OSError,ValueError,TypeError,KeyError) as e:out["catalogs"].append(fail("India OpenCity CKAN",e))
try:
    d=j("https://openapi.twse.com.tw/v1/swagger.json",8_000_000)
    rows=[]
    for path,obj in d["paths"].items():
        if isinstance(obj,dict) and isinstance(obj.get("get"),dict):
            op=obj["get"];s=op.get("security",d.get("security"))
            rows.append({"path":path,"method":"GET","summary":op.get("summary"),"auth":"DECLARED_NO_AUTH" if s==[] else "UNSPECIFIED_AUTH" if s is None else "REVIEW","execution_allowed":False})
    record("Taiwan Stock Exchange",rows,"openapi_get_operations")
except (OSError,ValueError,TypeError,KeyError) as e:out["catalogs"].append(fail("Taiwan Stock Exchange",e))
try:
    raw=get("https://academictorrents.com/database.xml",40_000_000)
    if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():raise ValueError("XML")
    root=ET.fromstring(raw); rows=[]
    for item in root.iter():
        if item.tag.split("}")[-1]!="item":continue
        row={}
        for el in item:
            k=el.tag.split("}")[-1]
            if k in ("title","link","guid","pubDate"):row[k]=(el.text or "")[:1000]
        if row:rows.append(row)
    record("Academic Torrents",rows,"public_research_torrent_metadata")
except (OSError,ValueError,TypeError,KeyError,ET.ParseError) as e:out["catalogs"].append(fail("Academic Torrents",e))
# Reuse existing Apify token for quota check only; public store for searches, no actors.
token=os.environ.get("APIFY_API_TOKEN")
if token:
    try:
        d=j("https://api.apify.com/v2/users/me/limits",100000,{"Authorization":"Bearer "+token})["data"]
        maximum=d.get("limits",{}).get("maxMonthlyUsageUsd")
        used=d.get("current",{}).get("monthlyUsageUsd")
        out["apify_account"]={"auth":"OK","monthly_limit_reached":used>=maximum if type(used) in (float,int) and type(maximum) in (float,int) else None}
    except (OSError,ValueError,KeyError,TypeError) as e:out["apify_account"]=fail("Apify account",e)
else:out["apify_account"]={"auth":"MISSING"}
actors={}
for q in ("public API discovery","Chinese open data","Japanese data search","India open data","book metadata","image search","open dataset download","TV metadata"):
    try:
        d=j(query("https://api.apify.com/v2/store",{"search":q,"limit":20}))["data"]["items"]
        ids=[]
        for r in d:
            if not isinstance(r,dict) or not r.get("id"):continue
            k=r["id"];ids.append(k)
            actors[k]={i:r.get(i) for i in ("id","name","username","title")}
        out["apify"].append({"query":q,"status":"RECEIVED","count":len(ids),"ids":ids})
    except (OSError,ValueError,KeyError,TypeError) as e:
        out["apify"].append({"query":q,**fail("Apify Store",e)})
        if getattr(e,"code",None)==429:break
    time.sleep(1)
out["apify_actors"]=list(actors.values())
# Existing SerpAPI credentials only, bounded six searches if quota confirmed.
key=os.environ.get("SERPAPI_KEY")
out["serpapi"]={"state":"MISSING","requests":0}
if key:
    try:
        account=j(query("https://serpapi.com/account.json",{"api_key":key}),100000)
        left=account.get("total_searches_left")
        out["serpapi"]={"state":"QUOTA_UNKNOWN","requests":0}
        if type(left) in (float,int) and left>=6:
            out["serpapi"]["state"]="QUOTA_CONFIRMED"
            searches=[
              ("China","免费 API 接口大全 无需注册 无需key JSON 数据 下载","zh-cn","cn"),
              ("Japan","無料 API キー不要 一覧 書籍 画像 公共データ","ja","jp"),
              ("India","भारत open data API no key public catalog","en","in"),
              ("Korea","무료 API 키 없이 공개 데이터 목록","ko","kr"),
              ("Global media","public domain books journals films images public API no key download","en","us"),
              ("Research distribution","public research dataset torrent metadata API RSS open data download","en","us")]
            for label,q,hl,gl in searches:
                out["serpapi"]["requests"]+=1
                try:
                    d=j(query("https://serpapi.com/search.json",{"engine":"google","q":q,"hl":hl,"gl":gl,"num":10,"api_key":key}))
                    if d.get("error"):out["searches"].append({"region":label,"status":"PROVIDER_ERROR"});break
                    rows=[{"title":r.get("title"),"url":clean_url(r.get("link"))} for r in d.get("organic_results",[]) if isinstance(r,dict)]
                    out["searches"].append({"region":label,"status":"RECEIVED","rows":rows})
                except (OSError,ValueError,KeyError,TypeError) as e:
                    out["searches"].append({"region":label,**fail("SerpAPI",e)})
                    if getattr(e,"code",None) in (401,403,429):break
                time.sleep(2)
        elif type(left) in (float,int):out["serpapi"]["state"]="INSUFFICIENT_QUOTA"
    except (OSError,ValueError,KeyError,TypeError) as e:out["serpapi"].update(fail("SerpAPI account",e))
Path("global-census.json").write_text(json.dumps(out,ensure_ascii=False),encoding="utf-8")
summary={"catalogs":out["catalogs"],"apify_account":out["apify_account"],"apify_searches":[{k:v for k,v in r.items() if k!="ids"} for r in out["apify"]],"apify_distinct":len(actors),"serpapi":out["serpapi"],"searches":out["searches"]}
print("GLOBAL_SUMMARY",json.dumps(summary,ensure_ascii=True),flush=True)
