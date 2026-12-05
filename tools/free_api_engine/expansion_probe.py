#!/usr/bin/env python3
"""Fixed-sample keyless expansion: JSON, XML, CSV and generated images."""
import json, csv, io, time, urllib.request, urllib.error, unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from datetime import datetime,timezone
from collections import Counter
from urllib.parse import urlsplit
from concurrent.futures import ThreadPoolExecutor
from engine import lookup,NoRedirect,UA

ROOT=Path(__file__).parent
LIMIT=2_000_000
def check(raw,rule):
    kind,_,field=rule.partition(":")
    if kind=="json":
        v=lookup(json.loads(raw),field)
        return v is not None and v!="" and v!=[] and v!={}
    if kind=="png":
        return len(raw)>32 and raw[:8]==b'\x89PNG\r\n\x1a\n' and raw[12:16]==b'IHDR'
    if kind=="xml":
        if b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper():return False
        root=ET.fromstring(raw)
        parts=field.split(".")
        if root.tag.split("}")[-1]!=parts[0]:return False
        for part in parts[1:]:
            root=next((x for x in root if x.tag.split("}")[-1]==part),None)
            if root is None:return False
        return True
    if kind=="csv":
        reader=csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
        row=next(reader,None)
        return bool(row and row.get(field))
    return False

def probe(row):
    t=time.monotonic()
    report={"id":row["id"],"category":row["category"],"checked_at":datetime.now(timezone.utc).isoformat(),"status":"NETWORK_ERROR","http_status":None,"bytes":None}
    try:
        p=urlsplit(row["url"])
        if p.scheme!="https" or not p.hostname or p.username or p.password or p.port:raise ValueError("invalid fixed URL")
        req=urllib.request.Request(row["url"],headers={"User-Agent":UA,"Accept":"*/*"})
        with urllib.request.build_opener(NoRedirect()).open(req,timeout=12) as res:
            report["http_status"]=res.status
            raw=res.read(LIMIT+1)
        report["bytes"]=len(raw)
        if len(raw)>LIMIT:report["status"]="OVERSIZED"
        else:
            try:report["status"]="DATA_OK" if check(raw,row["check"]) else "SEMANTIC_MISMATCH"
            except (ValueError,TypeError,KeyError,IndexError,ET.ParseError,UnicodeError,csv.Error):report["status"]="SEMANTIC_MISMATCH"
    except urllib.error.HTTPError as e:report.update(http_status=e.code,status={401:"AUTH_REQUIRED",403:"FORBIDDEN",429:"RATE_LIMITED"}.get(e.code,"HTTP_ERROR"))
    except (OSError,ValueError,TimeoutError):pass
    report["elapsed_ms"]=round((time.monotonic()-t)*1000)
    return report

def group(rows):
    # Sequential calls per host family; never retry a blocked endpoint.
    results=[]
    for row in rows:
        result=probe(row);results.append(result)
        if result["http_status"]==429:
            for remaining in rows[len(results):]:
                results.append({"id":remaining["id"],"category":remaining["category"],"status":"SKIPPED_RATE_LIMIT","http_status":None})
            break
        time.sleep(2)
    return results

class Tests(unittest.TestCase):
    def test_json(self):self.assertTrue(check(b'{"data":[{"value":0}]}',"json:data.0.value"))
    def test_xml(self):self.assertTrue(check(b'<feed xmlns="urn:a"><entry/></feed>',"xml:feed.entry"))
    def test_xml_invalid(self):self.assertFalse(check(b'<!DOCTYPE a><a/>',"xml:a"))
    def test_csv(self):self.assertTrue(check(b'NAME,VALUE\nx,1\n',"csv:VALUE"))
    def test_png(self):self.assertFalse(check(b'html',"png"))

if __name__=="__main__":
    import sys
    if "--self-test" in sys.argv:
        raise SystemExit(0 if unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests)).wasSuccessful() else 1)
    rows=json.loads((ROOT/"expansion_candidates_v1.json").read_text())["items"]
    assert len(rows)<=60 and len({r["id"] for r in rows})==len(rows)
    hosts={}
    for row in rows:
        host=urlsplit(row["url"]).hostname
        family="open-meteo.com" if host.endswith(".open-meteo.com") else "wikimedia" if host.endswith(".wikidata.org") else host
        hosts.setdefault(family,[]).append(row)
    with ThreadPoolExecutor(max_workers=4) as pool:
        results=[r for batch in pool.map(group,hosts.values()) for r in batch]
    report={"schema":"keyless-expansion-report-v1","counts":dict(Counter(r["status"] for r in results)),"rows":results,"credentials_used":False,"note":"Sample checks only, no uptime or unrestricted use claim."}
    Path("keyless-expansion-report.json").write_text(json.dumps(report,indent=2))
    print("EXPANSION_SUMMARY",json.dumps(report),flush=True)
