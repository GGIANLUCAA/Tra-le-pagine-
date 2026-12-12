#!/usr/bin/env python3
"""Offline inventory + resumable, bounded anonymous test queue.

Discovery URLs are documentation pointers, NEVER executable input.
Evidence is append-only by case revision. A positive sample is not uptime,
unlimited access, accuracy for all inputs, or production/rights approval.
"""
import argparse, csv, json, time, unittest, urllib.request, urllib.error, statistics, socket, ssl, io, re, struct
import xml.etree.ElementTree as ET
import hashlib
import gzip, zlib
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit, parse_qsl
from datetime import datetime, timezone
from engine import REGISTRY, RESTRICTIONS, NoRedirect, UA, MAX_BYTES, lookup
from keyless_operations import OPERATIONS, execute, make_url

ROOT=Path(__file__).parent
E=ROOT/"evidence"
DIRECTORIES=("keyless-discovery-20261204.json","keyless-directory-expansion-20261204.json",
             "expanded-directory-sources-20261204.json","api-meta-search-v2-20261204.json",
             "asian-directory-import-20261204.json")
# Explicitly reviewed cases, never auto-promote a discovered URL. Revisions
# change only after a material correction. Values are public test fixtures.
CASES={
 "pypi_version_v2":("software.pypi","Pillow@11.3.0",1,"pypi"),
 "npm_named_v1":("software.npm","zod",1,"npm"),
 "wikidata_sorolla_v1":("research.wikidata","Joaquín Sorolla",3,"wikidata"),
 "openverse_forest_v1":("media.openverse","forest",3,"openverse"),
 "books_calvino_v1":("research.books","Italo Calvino",3,"openlibrary"),
 "rdap_domain_v1":("network.rdap_com","example.com",1,"verisign"),
 "color_dynamic_v1":("design.color_lookup","663399",1,"thecolorapi"),
 "palette_dynamic_v1":("design.palette_names","663399,ffffff",2,"colorpizza"),
 "viacep_dynamic_v1":("geo.postcode_br","20040002",1,"viacep"),
 "fr_commune_dynamic_v1":("geo.fr_commune","69123",1,"geo_gouv"),
 "pubchem_dynamic_v1":("science.chemical","702",1,"pubchem"),
 "nager_v4_dynamic_v1":("calendar.holidays_v4","2027/FR",3,"nager"),
 "tvmaze_dynamic_v1":("media.tv_search","Sherlock",3,"tvmaze"),
 "musicbrainz_dynamic_v1":("music.artist_search","Ludwig van Beethoven",3,"musicbrainz"),
 "fruit_dynamic_v1":("food.fruit","banana",1,"fruityvice"),
 "lifecycle_dynamic_v1":("software.lifecycle","nodejs",3,"endoflife"),
}
def load(path): return json.loads(path.read_text(encoding="utf-8"))
GET_CASES={x["case_id"]:x for x in load(ROOT/"reviewed_get_cases_v1.json")["items"]}
ALL_CASES=tuple(CASES)+tuple(GET_CASES)
def normalize(url):
    if not isinstance(url,str): return None
    try:
        p=urlsplit(url)
        if p.scheme not in ("https","http") or not p.hostname or p.username or p.password:
            return None
        if any(k.lower() in ("token","api_key","apikey","access_token","key","secret","password","signature","sig") for k,v in parse_qsl(p.query) if v):
            return None
        # Same normalization as directory census: preserve path and query;
        # remove scheme, www, fragment and terminal slash.
        host=p.netloc.lower()
        if host.startswith("www."): host=host[4:]
        return (host+p.path+("?" + p.query if p.query else "")).rstrip("/")
    except ValueError: return None

def state(status,http=None):
    if status=="DATA_OK": return "SAMPLE_OK"
    if status=="METADATA_ONLY": return "METADATA_ONLY"
    if status=="SERVICE_PAUSED": return "SUSPENDED_REMOTE"
    if status in ("AUTH_REQUIRED",) or http==401: return "AUTH_REVIEW"
    if status=="RATE_LIMITED" or http==429: return "QUOTA_HOLD"
    if status=="FORBIDDEN" or http==403: return "ACCESS_HOLD"
    if http in (301,302,307,308,404,410): return "ENDPOINT_REVIEW"
    if status in ("TIMEOUT","NETWORK_ERROR") or (isinstance(http,int) and http>=500): return "CONNECTIVITY_REVIEW"
    if status in ("NOT_TESTED",None): return "PENDING"
    return "RESPONSE_REVIEW"

def candidate_catalog():
    entries={}
    for file in DIRECTORIES:
        for x in load(E/file)["items"]:
            url=x.get("docs_url")
            k=normalize(url)
            if not k: continue
            if k not in entries:
                entries[k]={"name":x.get("name") or x.get("title") or k,"category":x.get("category") or "unknown",
                            "docs_url":url,"sources":[],"status":"DISCOVERED_UNVERIFIED","probe_allowed":False}
            for s in x.get("sources",[]) if isinstance(x.get("sources"),list) else []:
                if isinstance(s,str) and s not in entries[k]["sources"]: entries[k]["sources"].append(s)
            if file not in entries[k]["sources"]: entries[k]["sources"].append(file)
    return entries

def observation(row,source):
    return {k:row[k] for k in ("status","http_status","elapsed_ms","checked_at","bytes","ms","case_id","validation","failure_class","retry_after","retry_reason","content_type","response_format") if k in row}|{"evidence":source}

def inventory(new_rows=()):
    catalog=candidate_catalog()
    items={}
    def add(id,category,docs,url,kind,row,source,**extra):
        rec=items.setdefault(id,{"id":id,"category":category,"docs_url":docs,"sample_url":url,
                                "kind":kind,"observations":[],"production_approved":False})
        rec.update(extra)
        rec["observations"].append(observation(row,source))
    old=load(E/"keyless-live-evidence-20261204.json")
    for group,run in ((old["original_results"],old["original_run"]),(old["coverage"]["rows"],old["coverage_run"])):
        for row in group:
            r=REGISTRY[row["id"]]
            add("sample:"+r["id"],r["category"],r["docs"],r["url"],"fixed_sample",row,
                "github_actions:"+str(run),existing_adapter=r["existing_adapter"] or None,
                notes=RESTRICTIONS.get(r["id"],"Verify terms and quotas."))
    expansion=load(E/"keyless-expansion-live-20261204.json")
    fixed={r["id"]:r for r in load(ROOT/"expansion_candidates_v1.json")["items"]}
    for row in expansion["rows"]:
        r=fixed[row["id"]]
        add("sample:"+r["id"],r["category"],r["docs"],r["url"],"fixed_sample",row,
            "github_actions:"+str(expansion["run_id"]),validator=r["check"])
    for op,(url,validator,provider) in OPERATIONS.items():
        add("operation:"+op,op.split(".")[0],None,url,"parameterized",{"status":"NOT_TESTED"},"keyless_operations.py",
            provider=provider,validator=validator)
    for row in old["operations"]:
        op=row["operation"]
        add("operation:"+op,op.split(".")[0],None,OPERATIONS[op][0],"parameterized",row,
            "github_actions:"+str(old["operation_run"]))
    rare=load(E/"rare-pilot-followup-20261204.json")
    for row in rare["prior_run"]["results"]+rare["live"]:
        if row["name"]=="Not Human Search": url="https://nothumansearch.ai/api/v1/search"
        else: url=row.get("url")
        add("rare:"+row["name"],"rare",None,url,"fixed_sample",
            dict(row,http_status=row.get("http")), "rare-pilot-followup-20261204.json")
    global_e=load(E/"global-expansion-v2-20261204.json")
    for key,row in global_e["results"].items():
        if row.get("kind")!="media_metadata_sample" and row.get("status")!="UNAVAILABLE": continue
        # Failed index downloads are diagnostic records, not API positives.
        status="DATA_OK" if row["status"]=="DATA_OK" else "NETWORK_ERROR" if row.get("http") is None else "HTTP_ERROR"
        add("global:"+key,"media_or_catalog",None,row.get("source"),"global_sample" if status=="DATA_OK" else "global_diagnostic",
            {"status":status,"http_status":row.get("http")},"github_actions:"+str(global_e["run_id"]))
    for case in GET_CASES.values():
        rid=case["record_id"]
        if rid not in items:
            add(rid,case["category"],case["docs"],case["url"],"fixed_sample",{"status":"NOT_TESTED"},"reviewed_get_cases_v1.json")
        items[rid]["reviewed_case_ids"]=[c["case_id"] for c in GET_CASES.values() if c["record_id"]==rid]
        items[rid]["response_format"]=case.get("format","json")
        if case.get("capability"): items[rid]["capability"]=case["capability"]
        if case.get("comparison_group"): items[rid]["comparison_group"]=case["comparison_group"]
    for row in new_rows:
        cid=row.get("case_id")
        if cid in GET_CASES:
            c=GET_CASES[cid]
            if row.get("request_url")!=c["url"]: continue
            add(c["record_id"],c["category"],c["docs"],c["url"],"fixed_sample",row,"case:"+cid)
            items[c["record_id"]]["sample_url"]=c["url"]
            items[c["record_id"]]["docs_url"]=c["docs"]
            continue
        if cid not in CASES: continue
        op=CASES[row["case_id"]][0]
        if row.get("operation")!=op: continue
        add("operation:"+op,op.split(".")[0],None,OPERATIONS[op][0],"parameterized",row,"case:"+row["case_id"])
    for rec in items.values():
        last=rec["observations"][-1]
        rec["state"]=state(last["status"],last.get("http_status"))
        if rec["kind"]=="parameterized" and rec["state"]=="SAMPLE_OK":
            rec["state"]="PARAMETERIZED_OK"
        rec["ever_positive"]=any(o["status"]=="DATA_OK" for o in rec["observations"])
        rec["selection_role"]="UNRANKED"
        rec["next_action"]={
            "PARAMETERIZED_OK":"Use bounded tested operation; verify terms and reliability separately.",
            "SAMPLE_OK":"Prepare parameterized case with known expected value; no blind retest.",
            "PENDING":"Review and queue a concrete test case.",
            "SUSPENDED_REMOTE":"Respect provider pause; independent local installation is a separate lane.",
            "QUOTA_HOLD":"Respect Retry-After and published quota before a new reviewed test.",
            "ACCESS_HOLD":"Do not bypass restrictions; consult official public access options.",
            "ENDPOINT_REVIEW":"Check official docs and corrected endpoint before retry.",
            "CONNECTIVITY_REVIEW":"Diagnose DNS/TLS/HTTP from another authorized environment; bounded retries.",
            "METADATA_ONLY":"Do not count main feature as operational.",
            "AUTH_REVIEW":"Check official anonymous access; do not obtain credentials automatically.",
            "RESPONSE_REVIEW":"Check content type, schema and known expected value before retry."
        }[rec["state"]]
        k=normalize(rec.get("docs_url"))
        if k in catalog:
            catalog[k].setdefault("matching_test_ids",[]).append(rec["id"])
    for rec in catalog.values():
        if rec.get("matching_test_ids"): rec["status"]="HAS_MATCHING_TEST_RECORD"
    return items,catalog

def validate(case_id,row):
    if row.get("status")!="DATA_OK": return "TRANSPORT_OR_SCHEMA_FAILURE"
    data=row.get("data")
    try:
        if case_id=="pypi_version_v2":
            ok=data["name"].lower()=="pillow" and data["version"]=="11.3.0"
        elif case_id=="npm_named_v1":
            ok=data["name"]=="zod" and bool(data["version"])
        elif case_id=="wikidata_sorolla_v1":
            ok=any("sorolla" in x.get("label","").casefold() and x.get("id","").startswith("Q") for x in data)
        elif case_id=="openverse_forest_v1":
            ok=any("forest" in x.get("title","").casefold() and str(x.get("foreign_landing_url","")).startswith("https://") for x in data)
        elif case_id=="books_calvino_v1":
            ok=any(any("calvino" in a.casefold() for a in x.get("author_name",[])) and x.get("key") for x in data)
        elif case_id=="rdap_domain_v1":
            ok=data["ldhName"].lower()=="example.com" and any(x.get("eventAction")=="registration" for x in data["events"])
        elif case_id=="color_dynamic_v1":
            ok=data["hex"]["value"].lower()=="#663399" and data["rgb"]["r"]==102 and data["rgb"]["g"]==51 and data["rgb"]["b"]==153
        elif case_id=="palette_dynamic_v1":
            ok={x["hex"].lower() for x in data}=={"#663399","#ffffff"}
        elif case_id=="viacep_dynamic_v1":
            ok=data["cep"]=="20040-002" and data["uf"]=="RJ"
        elif case_id=="fr_commune_dynamic_v1":
            ok=data["code"]=="69123" and data["nom"].lower()=="lyon"
        elif case_id=="pubchem_dynamic_v1":
            ok=data[0]["CID"]==702 and data[0]["MolecularFormula"]=="C2H6O"
        elif case_id=="nager_v4_dynamic_v1":
            ok=any(x.get("date")=="2027-01-01" for x in data)
        elif case_id=="tvmaze_dynamic_v1":
            ok=any(x.get("name","").casefold()=="sherlock" for x in data)
        elif case_id=="musicbrainz_dynamic_v1":
            ok=any("beethoven" in x.get("name","").casefold() and x.get("id") for x in data)
        elif case_id=="fruit_dynamic_v1":
            ok=data["name"].lower()=="banana" and data["nutritions"]["calories"]>0
        elif case_id=="lifecycle_dynamic_v1":
            ok=data["name"]=="nodejs" and bool(data["releases"])
        else: ok=False
    except (TypeError,KeyError,AttributeError,IndexError): ok=False
    return "EXPECTED_VALUE_OK" if ok else "SEMANTIC_MISMATCH"

def validate_get(case,payload):
    try:
        for path,rule,expected in case["checks"]:
            value=lookup(payload,path) if path else payload
            if rule=="eq":
                ok=value.casefold()==expected.casefold() if isinstance(value,str) and isinstance(expected,str) else value==expected
            elif rule=="contains": ok=isinstance(value,str) and expected.casefold() in value.casefold()
            elif rule=="present": ok=value is not None and value not in ("",[],{})
            else: ok=False
            if not ok: return False
        return bool(case["checks"])
    except (KeyError,IndexError,TypeError,ValueError,AttributeError): return False

def safe_xml(raw):
    # Allow common XML encodings, but reject internal subsets and all entity
    # declarations. External public/system DTD declarations are stripped,
    # never retrieved. Decode explicitly before checking markup.
    if raw.startswith((b"\xff\xfe",b"\xfe\xff")):
        src=raw.decode("utf-16")
    else:
        enc=re.match(br'\s*<\?xml[^>]*encoding=["\']([^"\']+)["\']',raw[:256],re.I)
        encoding=enc.group(1).decode("ascii").lower() if enc else "utf-8-sig"
        allowed={"utf-8","utf-8-sig","ascii","us-ascii","windows-1251","windows-1252","iso-8859-1","iso-8859-15"}
        if encoding not in allowed: raise ValueError("Unsupported XML encoding")
        src=raw.decode(encoding)
    if "<!ENTITY" in src.upper(): raise ValueError("XML entity declaration refused")
    if "<!DOCTYPE" in src.upper():
        # No internal subset, no arbitrary entity resolution.
        pattern=r'<!DOCTYPE\s+[\w:.-]+(?:\s+(?:SYSTEM\s+["\'][^"\'<>\[\]]*["\']|PUBLIC\s+["\'][^"\'<>\[\]]*["\']\s+["\'][^"\'<>\[\]]*["\']))?\s*>'
        src,n=re.subn(pattern,"",src,count=1,flags=re.I)
        if n!=1 or "<!DOCTYPE" in src.upper(): raise ValueError("Unsafe DTD")
    return ET.fromstring(src)

def validate_raw(case,raw):
    fmt=case.get("format","json")
    if fmt=="json": return validate_get(case,json.loads(raw))
    if fmt=="xml":
        try: root=safe_xml(raw)
        except (ValueError,UnicodeError,ET.ParseError): return False
        for node in root.iter():
            if isinstance(node.tag,str): node.tag=node.tag.split("}")[-1]
        if root.tag not in case.get("roots",[]): return False
        for path,rule,expected in case["checks"]:
            matches=root.findall(path)
            vals=["".join(n.itertext()).strip() for n in matches]
            if rule=="present": ok=bool(matches)
            elif rule=="nonempty": ok=any(vals)
            elif rule=="eq": ok=any(v.casefold()==str(expected).casefold() for v in vals)
            elif rule=="contains": ok=any(str(expected).casefold() in v.casefold() for v in vals)
            else: ok=False
            if not ok: return False
        return bool(case["checks"])
    if fmt=="csv":
        reader=csv.DictReader(io.StringIO(raw.decode("utf-8-sig")),delimiter=case.get("delimiter",","))
        rows=list(reader)
        if not rows:return False
        return any(validate_get(case,row) for row in rows[:1000])
    if fmt=="text":
        src=raw.decode("utf-8-sig")
        if re.search(r"<\s*(?:html|!doctype|body)\b",src,re.I):return False
        return validate_get(case,src.strip())
    if fmt=="png":
        if len(raw)<33 or raw[:8]!=b"\x89PNG\r\n\x1a\n" or raw[12:16]!=b"IHDR": return False
        w,h=struct.unpack(">II",raw[16:24])
        return validate_get(case,{"width":w,"height":h}) and b"IEND" in raw[-16:]
    return False

def bounded_decode(raw,encoding):
    if len(raw)>MAX_BYTES: return raw
    encoding=encoding.strip().lower()
    if encoding in ("","identity"): return raw
    if encoding=="gzip":
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
            return stream.read(MAX_BYTES+1)
    raise ValueError("Unsupported Content-Encoding")

def run_get(case_id):
    c=GET_CASES[case_id]
    url=c["url"]
    start=time.monotonic()
    out={"case_id":case_id,"request_url":url,"checked_at":datetime.now(timezone.utc).isoformat(),"status":"NETWORK_ERROR","http_status":None,"validation":"NOT_VALIDATED","response_format":c.get("format","json")}
    if c.get("reason"): out["retry_reason"]=c["reason"]
    try:
        p=urlsplit(url)
        if p.scheme!="https" or not normalize(url) or p.port is not None: raise ValueError("Invalid reviewed HTTPS URL")
        fmt=c.get("format","json")
        accept={"json":"application/json","xml":"application/xml, text/xml, image/svg+xml","csv":"text/csv","text":"text/plain","png":"image/png"}[fmt]
        headers={"Accept":accept,"User-Agent":UA}
        if c.get("accept") in ("application/vnd.api+json","application/geo+json"): headers["Accept"]=c["accept"]
        if c.get("gzip") is True: headers["Accept-Encoding"]="gzip"
        if p.hostname in ("tie.digitraffic.fi","rata.digitraffic.fi","meri.digitraffic.fi"):
            headers["Digitraffic-User"]="FreeAPIEngine/1.0"
        req=urllib.request.Request(url,headers=headers)
        with urllib.request.build_opener(NoRedirect()).open(req,timeout=12) as res:
            out["http_status"]=res.status
            out["content_type"]=res.headers.get("Content-Type","")[:120]
            out["response_format"]=fmt
            wire=res.read(MAX_BYTES+1)
            out["wire_bytes"]=len(wire)
            raw=bounded_decode(wire,res.headers.get("Content-Encoding",""))
        if len(raw)>MAX_BYTES: out["status"]="OVERSIZED"
        else:
            out["response_sha256"]=hashlib.sha256(raw).hexdigest()
            passed=out["http_status"]==200 and validate_raw(c,raw)
            out.update(status="DATA_OK" if passed else "SEMANTIC_MISMATCH",validation="EXPECTED_VALUE_OK" if passed else "SEMANTIC_MISMATCH")
        out["bytes"]=len(raw)
    except urllib.error.HTTPError as e:
        out.update(http_status=e.code,status={401:"AUTH_REQUIRED",403:"FORBIDDEN",429:"RATE_LIMITED"}.get(e.code,"HTTP_ERROR"),failure_class="HTTP_"+str(e.code))
        if e.headers and e.headers.get("Retry-After"): out["retry_after"]=e.headers["Retry-After"][:120]
        if e.code in (301,302,303,307,308) and e.headers:
            target=e.headers.get("Location","")
            # Keep only safe redirect host/path metadata; never auto-follow.
            q=urlsplit(target)
            out["redirect_hint"]=(q.netloc+q.path)[:300]
    except (ValueError,TypeError,UnicodeDecodeError,ET.ParseError,csv.Error,struct.error,gzip.BadGzipFile,zlib.error,EOFError):
        out.update(status="INVALID_RESPONSE",failure_class="INVALID_FORMAT_OR_REQUEST")
    except (OSError,TimeoutError) as e:
        reason=getattr(e,"reason",e)
        out["failure_class"]=("DNS_ERROR" if isinstance(reason,socket.gaierror) else "TLS_ERROR" if isinstance(reason,ssl.SSLError) else "TIMEOUT" if isinstance(reason,TimeoutError) else "CONNECTION_REFUSED" if isinstance(reason,ConnectionRefusedError) else "NETWORK_ERROR")
    out["elapsed_ms"]=round((time.monotonic()-start)*1000)
    return out

def run_case(case_id):
    if case_id in GET_CASES: return run_get(case_id)
    op,value,limit,_=CASES[case_id]
    result=execute(op,value,limit)
    validation=validate(case_id,result)
    data=result.pop("data",None)
    result["validation"]=validation
    if result["status"]=="DATA_OK" and validation!="EXPECTED_VALUE_OK":
        result["status"]="SEMANTIC_MISMATCH"
    result["case_id"]=case_id
    result["sample_value"]=value
    result["request_url"]=make_url(op,value,limit)[0]
    return result

def queued(previous):
    # Every completed revision (including failures) is skipped on subsequent runs.
    # A new attempt requires a reviewed revised case, not an automatic retry.
    seen={x["case_id"] for x in previous}
    return [k for k in ALL_CASES if k not in seen]
def batch(previous,limit,workers):
    groups=defaultdict(list)
    for case_id in queued(previous)[:limit]:
        groups[urlsplit(GET_CASES[case_id]["url"]).hostname if case_id in GET_CASES else urlsplit(make_url(*CASES[case_id][:3])[0]).hostname].append(case_id)
    def group(ids):
        out=[]
        for i,k in enumerate(ids):
            if i: time.sleep(2)
            result=run_case(k);out.append(result)
            if result.get("http_status") in (401,403,429): break
        return out
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return [r for g in pool.map(group,groups.values()) for r in g]

def comparisons(rows):
    # Compare only the explicitly matched fixtures, never unrelated calls.
    by_case={r["case_id"]:r for r in rows}
    groups=defaultdict(lambda:defaultdict(dict))
    for c in GET_CASES.values():
        group,fixture=c.get("comparison_group"),c.get("fixture")
        if not group or not fixture: continue
        row=by_case.get(c["case_id"])
        groups[group][c["record_id"]][fixture]={
            "case_id":c["case_id"],"status":row["status"] if row else "PENDING",
            "elapsed_ms":row.get("elapsed_ms") if row else None}
    reports={}
    for group,providers in groups.items():
        common=set.intersection(*(set(fixtures) for fixtures in providers.values()))
        entries=[]
        for provider,fixtures in providers.items():
            shared=[fixtures[k] for k in sorted(common)]
            passed=[r for r in shared if r["status"]=="DATA_OK"]
            ms=[r["elapsed_ms"] for r in passed if r["elapsed_ms"] is not None]
            entries.append({"record_id":provider,"common_fixtures":len(common),
                "passed":len(passed),"completed":sum(r["status"]!="PENDING" for r in shared),
                "median_positive_ms":statistics.median(ms) if ms else None,
                "fixtures":fixtures})
        reports[group]={"shared_inputs":sorted(common),"providers":entries,
           "decision":"REVIEW_REQUIRED", "note":"Sample checks, not a coverage or uptime ranking. Compare quotas, independent upstream sources, extra features and terms before selecting a primary. Never discard automatically."}
    return reports

def report(rows,out):
    items,catalog=inventory(rows)
    out.mkdir(parents=True,exist_ok=True)
    records=list(items.values())
    successful_cases=[r for r in rows if r.get("status")=="DATA_OK" and r.get("request_url")]
    stats={"test_records":len(records),
           "positive_distinct_test_urls":len({r["request_url"] for r in successful_cases}),
           "positive_distinct_test_hosts":len({urlsplit(r["request_url"]).hostname for r in successful_cases}),
           "positive_cases_by_category":dict(Counter((GET_CASES[r["case_id"]]["category"] if r["case_id"] in GET_CASES else CASES[r["case_id"]][0].split(".")[0]) for r in successful_cases)),"states":dict(Counter(r["state"] for r in records)),
           "directory_pointers":len(catalog),"directory_pointer_states":dict(Counter(r["status"] for r in catalog.values())),
           "case_results":len(rows),"pending_reviewed_cases":len(queued(rows)),
           "new_case_states":dict(Counter(r["status"] for r in rows))}
    (out/"registry.json").write_text(json.dumps({"generated_at":datetime.now(timezone.utc).isoformat(),
      "summary":stats,"records":records,"discovery_candidates":list(catalog.values()),
      "limits":"Not a count of unique providers. Discovery catalogues and documented endpoints are not live tested. All publication and rights gates unchanged."},ensure_ascii=False,indent=2),encoding="utf-8")
    (out/"case-results.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding="utf-8")
    compared=comparisons(rows)
    (out/"comparisons.json").write_text(json.dumps(compared,ensure_ascii=False,indent=2),encoding="utf-8")
    print("COMPARISON_SUMMARY "+json.dumps(compared,ensure_ascii=True),flush=True)
    for filename,selected in (("ready.csv",[r for r in records if r["state"]=="PARAMETERIZED_OK"]),
                              ("samples.csv",[r for r in records if r["state"]=="SAMPLE_OK"]),
                              ("diagnostics.csv",[r for r in records if r["state"] not in ("PARAMETERIZED_OK","SAMPLE_OK")])):
        fields=["id","category","kind","state","response_format","capability","docs_url","sample_url","selection_role","next_action","production_approved"]
        with (out/filename).open("w",encoding="utf-8",newline="") as f:
            w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore");w.writeheader();w.writerows(selected)
    print("REGISTRY_SUMMARY "+json.dumps(stats),flush=True)
    print("CASE_RESULTS "+json.dumps(rows,ensure_ascii=True),flush=True)
    return stats

class Tests(unittest.TestCase):
    def test_normalize(self):
        self.assertEqual(normalize("https://www.example.org/docs/#x"),"example.org/docs")
        self.assertIsNone(normalize("https://example.org/?api_key=abc"))
        self.assertIsNone(normalize("https://u:p@example.org/"))
    def test_status(self):
        for status,http,expect in [("DATA_OK",200,"SAMPLE_OK"),("HTTP_ERROR",403,"ACCESS_HOLD"),("HTTP_ERROR",429,"QUOTA_HOLD"),("HTTP_ERROR",410,"ENDPOINT_REVIEW"),("SERVICE_PAUSED",503,"SUSPENDED_REMOTE"),("NETWORK_ERROR",None,"CONNECTIVITY_REVIEW")]:
            self.assertEqual(state(status,http),expect)
    def test_false_success(self):
        self.assertEqual(validate("npm_named_v1",{"status":"DATA_OK","data":{"name":"wrong","version":"1"}}),"SEMANTIC_MISMATCH")
        self.assertEqual(validate("npm_named_v1",{"status":"DATA_OK","data":{"name":"zod","version":"1"}}),"EXPECTED_VALUE_OK")
    def test_resume(self):
        self.assertNotIn("npm_named_v1",queued([{"case_id":"npm_named_v1","status":"NETWORK_ERROR"}]))
        self.assertEqual(len(queued([])),len(ALL_CASES))
    def test_get_semantics(self):
        case=GET_CASES["ibge_state_v1"]
        self.assertTrue(validate_get(case,{"id":35,"sigla":"SP"}))
        self.assertFalse(validate_get(case,{"id":35,"sigla":"RJ"}))
    def test_scalar_json(self):
        self.assertTrue(validate_get({"checks":[["","eq",14]]},14))
        self.assertFalse(validate_get({"checks":[["","eq",14]]},15))
    def test_manifest(self):
        self.assertEqual(len(set(ALL_CASES)),len(ALL_CASES))
        for c in GET_CASES.values():
            self.assertTrue(c["url"].startswith("https://") and normalize(c["url"]) and c["checks"])
    def test_comparison(self):
        results=comparisons([{"case_id":"color_api_red_v2","status":"DATA_OK","elapsed_ms":50}])
        self.assertIn("ff0000",results["color_name_lookup"]["shared_inputs"])
        self.assertEqual(results["color_name_lookup"]["decision"],"REVIEW_REQUIRED")
    def test_xml_content(self):
        c={"format":"xml","roots":["OAI-PMH"],"checks":[["./Identify/repositoryName","contains","Library"]]}
        self.assertTrue(validate_raw(c,b'<OAI-PMH xmlns="urn:oai"><Identify><repositoryName>National Library</repositoryName></Identify></OAI-PMH>'))
        self.assertFalse(validate_raw(c,b'<OAI-PMH><error>not available</error></OAI-PMH>'))
        self.assertFalse(validate_raw(c,b'<!DOCTYPE OAI-PMH><OAI-PMH/>'))
        self.assertTrue(validate_raw(c,b'<!DOCTYPE OAI-PMH SYSTEM "http://example.org/oai.dtd"><OAI-PMH><Identify><repositoryName>National Library</repositoryName></Identify></OAI-PMH>'))
        self.assertFalse(validate_raw(c,b'<!DOCTYPE OAI-PMH [<!ENTITY x SYSTEM "file:///etc/passwd">]><OAI-PMH><Identify><repositoryName>&x;</repositoryName></Identify></OAI-PMH>'))
        self.assertEqual(safe_xml(b'<?xml version="1.0" encoding="windows-1251"?><x>\xc0</x>').text,"А")
    def test_csv_content(self):
        c={"format":"csv","checks":[["date","eq","2025-01-01"],["value","present",None]]}
        self.assertTrue(validate_raw(c,b'date,value\n2025-01-01,3\n'))
        self.assertFalse(validate_raw(c,b'date,value\n2025-01-02,3\n'))
    def test_text_content(self):
        c={"format":"text","checks":[["","contains","answer"]]}
        self.assertTrue(validate_raw(c,b'answer 42'))
        self.assertFalse(validate_raw(c,b'<html>answer</html>'))
    def test_bounded_gzip(self):
        self.assertEqual(bounded_decode(gzip.compress(b"hello"),"gzip"),b"hello")
        self.assertEqual(len(bounded_decode(gzip.compress(b"x"*(MAX_BYTES+2)),"gzip")),MAX_BYTES+1)
        with self.assertRaises(ValueError): bounded_decode(b"hello","br")
    def test_inventory(self):
        items,catalog=inventory()
        self.assertGreater(len(catalog),1500)
        self.assertTrue(all(not r["probe_allowed"] for r in catalog.values()))
        self.assertTrue(all(not r["production_approved"] for r in items.values()))
        self.assertEqual(items["operation:art.search"]["state"],"PARAMETERIZED_OK")
        self.assertEqual(items["rare:Octocrawl"]["state"],"SUSPENDED_REMOTE")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--live",action="store_true",help="Run reviewed new case revisions only")
    p.add_argument("--limit",type=int,default=5)
    p.add_argument("--workers",type=int,default=4)
    p.add_argument("--out",type=Path,default=Path("api-registry"))
    p.add_argument("--resume",type=Path,help="Prior case-results.json")
    a=p.parse_args()
    if a.self_test:
        raise SystemExit(0 if unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests)).wasSuccessful() else 1)
    if not 1<=a.limit<=100 or not 1<=a.workers<=8: p.error("limit 1..100, workers 1..8")
    previous=load(a.resume) if a.resume else []
    if not isinstance(previous,list) or any(not isinstance(x,dict) or x.get("case_id") not in ALL_CASES for x in previous): p.error("Invalid resume evidence")
    if a.live: previous+=batch(previous,a.limit,a.workers)
    report(previous,a.out)
