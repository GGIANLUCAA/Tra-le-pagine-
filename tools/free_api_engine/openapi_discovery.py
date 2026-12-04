#!/usr/bin/env python3
"""OpenAPI discovery pilot: classify spec security, never execute upstream operations."""
import argparse,json,re,time,unittest,urllib.request,urllib.error
from pathlib import Path
from urllib.parse import urlsplit,quote,urlunsplit
from http.client import HTTPException
from collections import Counter

INDEX="https://api.apis.guru/v2/list.json"
MAX=8_000_000
METHODS={"get","head","options","post","put","patch","delete","trace"}
PREFER=("artic.edu","openverse.org","nasa.gov","wikimedia.org","wikidata.org","wikipedia.org","gbif.org","worldbank.org","open-meteo.com","frankfurter.dev","nager.at","crossref.org","openlibrary.org","pypi.org","github.com","stripe.com","openai.com","data.gov","nytimes.com","spotify.com","weather.gov","europeana.eu","openfoodfacts.org","api.apis.guru","datacite.org","zenodo.org","europepmc.org")
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**kw): return None
def auth(spec,op):
    if "security" in op: value=op["security"]
    elif "security" in spec: value=spec["security"]
    else: return "UNSPECIFIED_AUTH"
    if not isinstance(value,list) or any(not isinstance(x,dict) for x in value):return "INVALID_SECURITY"
    if not value:return "DECLARED_NO_AUTH"
    if {} in value:return "DECLARED_OPTIONAL_AUTH"
    return "AUTH_REQUIRED"
def inspect(spec):
    if not isinstance(spec,dict) or not ("openapi" in spec or "swagger" in spec):raise ValueError("not a spec")
    rows=[]
    for path,obj in spec.get("paths",{}).items():
        if not isinstance(obj,dict):continue
        for method,op in obj.items():
            if method not in METHODS or not isinstance(op,dict):continue
            state=auth(spec,op)
            rows.append({"method":method.upper(),"path":path,"operation_id":op.get("operationId"),"auth":state,"review_priority":method=="get" and state in ("DECLARED_NO_AUTH","DECLARED_OPTIONAL_AUTH","UNSPECIFIED_AUTH"),"execution_allowed":False})
    return rows
def fetch(url):
    if not isinstance(url,str) or any(ord(ch)<32 or ord(ch)==127 for ch in url):
        raise ValueError('Invalid documentation URL')
    p=urlsplit(url)
    if p.scheme!="https" or p.hostname!="api.apis.guru" or p.username or p.password or p.port or not p.path.startswith("/v2/"):
        raise ValueError("Unapproved documentation host")
    limit=40_000_000 if url==INDEX else MAX
    url=urlunsplit((p.scheme,p.netloc,quote(p.path,safe="/:%@!    req=urllib.request.Request(url,headers=\x27()*+,;=-._~"),p.query,""))
    req=urllib.request.Request(url,headers={"Accept":"application/json","User-Agent":"FreeAPIEngine-OpenAPI-Pilot/1.0"})
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=12) as res:
        data=res.read(limit+1)
    if len(data)>limit:raise ValueError("oversized")
    return json.loads(data)
def run():
    index=fetch(INDEX)
    if not isinstance(index,dict):raise ValueError("bad index")
    keys=sorted(index)
    print("DIRECTORY_INDEX_COUNT",len(keys),flush=True)
    chosen=[]
    for domain in PREFER:
        matches=[k for k in keys if k.split(":")[0]==domain or k.split(":")[0].endswith("."+domain)]
        if matches and matches[0] not in chosen:chosen.append(matches[0])
    chosen=chosen[:20]
    report={"schema":"openapi-discovery-pilot-v1","index_count":len(keys),"selected":chosen,"specs":[],"operations":[],"upstream_calls":0,"limitations":"Specs can be incomplete, old or incorrect; authentication declarations are not runtime tests or commercial rights."}
    for key in chosen:
        try:
            item=index[key];version=item["preferred"];url=item["versions"][version]["swaggerUrl"]
            rows=inspect(fetch(url))
            report["specs"].append({"key":key,"status":"PARSED","version":version,"source":url,"counts":dict(Counter(r["auth"] for r in rows)),"get_candidates":sum(r["review_priority"] for r in rows)})
            report["operations"].extend(dict(r,spec_key=key) for r in rows)
        except (ValueError,TypeError,KeyError,OSError,HTTPException) as exc:
            report["specs"].append({"key":key,"status":"UNAVAILABLE","error_type":type(exc).__name__})
            if isinstance(exc,urllib.error.HTTPError) and exc.code==429:break
        time.sleep(1)
    report["summary"]={"parsed":sum(s["status"]=="PARSED" for s in report["specs"]),"operations":len(report["operations"]),"get_candidates":sum(r["review_priority"] for r in report["operations"]),"auth_counts":dict(Counter(r["auth"] for r in report["operations"]))}
    return report
class Tests(unittest.TestCase):
    def test_inheritance(self):self.assertEqual(auth({"security":[{"key":[]}]},{}),"AUTH_REQUIRED")
    def test_override(self):self.assertEqual(auth({"security":[{"key":[]}]},{"security":[]}),"DECLARED_NO_AUTH")
    def test_optional(self):self.assertEqual(auth({},{"security":[{"key":[]},{}]}),"DECLARED_OPTIONAL_AUTH")
    def test_unknown(self):self.assertEqual(auth({},{}),"UNSPECIFIED_AUTH")
    def test_invalid(self):self.assertEqual(auth({},{"security":None}),"INVALID_SECURITY")
    def test_no_execution(self):
        rows=inspect({"openapi":"3.0.0","paths":{"/x":{"get":{"security":[]},"post":{"security":[]}}}})
        self.assertEqual(sum(r["review_priority"] for r in rows),1)
        self.assertTrue(all(not r["execution_allowed"] for r in rows))
    def test_host(self):
        with self.assertRaises(ValueError):fetch("https://example.com/v2/test")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--out",type=Path,default=Path("openapi-discovery.json"))
    a=p.parse_args()
    if a.self_test:raise SystemExit(0 if unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests)).wasSuccessful() else 1)
    report=run()
    a.out.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    print("OPENAPI_SUMMARY",json.dumps({k:v for k,v in report.items() if k!="operations"}))
