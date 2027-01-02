#!/usr/bin/env python3
"""Keyless API inventory and bounded, explicit read-only smoke tests.

No credentials, arbitrary URL fetching, automatic downloads, paid calls or publishing.
Imported directories are discovery evidence only; only curated probes can run.
"""
import argparse
import datetime as dt
import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit
import unittest

# id, category, sample HTTPS GET, expected JSON path, documentation, existing adapter (if known)
ROWS = [
 ("met","art","https://collectionapi.metmuseum.org/public/collection/v1/search?q=painting","objectIDs","https://metmuseum.github.io/","public_archive_sources_v2"),
 ("artic","art","https://api.artic.edu/api/v1/artworks/search?q=painting&limit=1&fields=id,title","data","https://api.artic.edu/docs/","public_archive_sources_v2"),
 ("cleveland","art","https://openaccess-api.clevelandart.org/api/artworks/?q=painting&limit=1","data","https://www.clevelandart.org/open-access-api","public_archive_sources_v2"),
 ("finna","archive","https://api.finna.fi/v1/search?lookfor=painting&limit=1","records","https://api.finna.fi/swagger-ui/","rare_research_sources_v3"),
 ("rijks","art","https://data.rijksmuseum.nl/search/collection?title=Night%20Watch&imageAvailable=true","orderedItems","https://data.rijksmuseum.nl/docs/search","rare_research_sources_v3"),
 ("commons","media","https://commons.wikimedia.org/w/api.php?action=query&list=search&srsearch=painting&srlimit=1&format=json","query.search","https://www.mediawiki.org/wiki/API:Action_API","public_archive_sources_v2"),
 ("loc","archive","https://www.loc.gov/photos/?fo=json&q=painting&c=1","results","https://www.loc.gov/apis/","public_archive_sources_v2"),
 ("archive","archive","https://archive.org/advancedsearch.php?q=painting&fl%5B%5D=identifier&rows=1&output=json","response.docs","https://archive.org/developers/","public_archive_sources_v2"),
 ("openverse_images","media","https://api.openverse.org/v1/images/?q=painting&page_size=1","results","https://api.openverse.org/v1/",""),
 ("openverse_audio","audio","https://api.openverse.org/v1/audio/?q=rain&page_size=1","results","https://api.openverse.org/v1/","rare_research_sources_v3"),
 ("nasa_media","media","https://images-api.nasa.gov/search?q=earth&page_size=1&media_type=image","collection.items","https://images.nasa.gov/docs/images.nasa.gov_api_docs.pdf",""),
 ("wikidata","research","https://www.wikidata.org/w/api.php?action=wbsearchentities&search=Rembrandt&language=en&limit=1&format=json","search","https://www.wikidata.org/wiki/Wikidata:Data_access","rare_research_sources_v3"),
 ("wikipedia_it","research","https://it.wikipedia.org/w/api.php?action=query&list=search&srsearch=arte&srlimit=1&format=json","query.search","https://www.mediawiki.org/wiki/API:Action_API",""),
 ("openlibrary","books","https://openlibrary.org/search.json?q=verne&limit=1&fields=key,title","docs","https://openlibrary.org/dev/docs/api/search","rare_research_sources_v3"),
 ("gutendex","books","https://gutendex.com/books/?search=verne","results","https://gutendex.com/","rare_research_sources_v3"),
 ("librivox","audio","https://librivox.org/api/feed/audiobooks/?format=json&title=alice&limit=1","books","https://librivox.org/api/info","rare_research_sources_v3"),
 ("crossref","research","https://api.crossref.org/works?query=art%20history&rows=1&select=DOI,title","message.items","https://www.crossref.org/documentation/retrieve-metadata/rest-api/","rare_research_sources_v3"),
 ("europe_pmc","science","https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=art&format=json&pageSize=1","resultList.result","https://europepmc.org/RestfulWebService",""),
 ("gbif","nature","https://api.gbif.org/v1/species/search?q=Felis&limit=1","results","https://techdocs.gbif.org/en/openapi/",""),
 ("inaturalist","nature","https://api.inaturalist.org/v1/taxa?q=Felis&per_page=1","results","https://api.inaturalist.org/v1/docs/",""),
 ("usgs","science","https://earthquake.usgs.gov/fdsnws/event/1/query?format=geojson&minmagnitude=4&limit=1","features","https://earthquake.usgs.gov/fdsnws/event/1/",""),
 ("worldbank","economy","https://api.worldbank.org/v2/country/ITA/indicator/SP.POP.TOTL?format=json&per_page=1","1","https://datahelpdesk.worldbank.org/knowledgebase/articles/889392",""),
 ("eurostat","economy","https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/demo_pjan?lang=EN&geo=IT&sex=T&age=TOTAL&time=2024","value","https://ec.europa.eu/eurostat/web/user-guides/data-browser/api-data-access",""),
 ("openalex","research","https://api.openalex.org/works?search=art&per_page=1","results","https://help.openalex.org/api/authentication/",""),
 ("github_public","software","https://api.github.com/repos/python/cpython","full_name","https://docs.github.com/en/rest",""),
 ("pypi","software","https://pypi.org/pypi/requests/json","info.name","https://docs.pypi.org/api/json/",""),
 ("npm","software","https://registry.npmjs.org/lodash/latest","name","https://github.com/npm/registry/blob/main/docs/REGISTRY-API.md",""),
 ("hackernews","technology","https://hacker-news.firebaseio.com/v0/item/8863.json","id","https://github.com/HackerNews/API",""),
 ("openholidays","business","https://openholidaysapi.org/Countries?languageIsoCode=IT","0","https://www.openholidaysapi.org/en/",""),
 ("openfoodfacts","food","https://world.openfoodfacts.org/api/v2/product/3017620422003?fields=product_name","product.product_name","https://openfoodfacts.github.io/openfoodfacts-server/api/",""),
 ("zenodo","research","https://zenodo.org/api/records?q=painting&size=1","hits.hits","https://developers.zenodo.org/",""),
 ("datacite","research","https://api.datacite.org/dois?query=painting&page%5Bsize%5D=1","data","https://support.datacite.org/docs/api",""),
 ("europe_data","open_data","https://data.europa.eu/api/hub/search/search?q=transport&limit=1","result","https://data.europa.eu/en",""),
]
REGISTRY={r[0]:dict(zip(("id","category","url","expected","docs","existing_adapter"),r)) for r in ROWS}
MAX_BYTES=2_000_000
MAX_PROBES=10
UA="FreeAPIEngine/1.0 (https://github.com/GGIANLUCAA/Tra-le-pagine-)"
# Anonymous access is a hypothesis, not a commercial-use clearance.
RESTRICTIONS={"openalex":"Small anonymous budget; check current limits.",
 "openlibrary":"Low-volume lookups only; not a bulk backend.",
 "commons":"Respect Wikimedia etiquette and per-asset rights.",
 "wikidata":"Respect Wikimedia etiquette and attribution/rights.",
 "wikipedia_it":"Respect Wikimedia etiquette and content licensing.",
 "openverse_audio":"Anonymous quota; verify original asset license separately.",
 "openverse_images":"Anonymous quota; verify original asset license separately.",
 "openfoodfacts":"ODbL attribution/share-alike and separate image terms; respect API limits."}
SOURCES=[
 "https://github.com/public-apis/public-apis",
 "https://github.com/cporter202/API-mega-list",
 "https://github.com/public-api-lists/public-api-lists",
 "https://github.com/tgeissel/keyless-apis",
 "https://github.com/BM804/free-public-apis",
]
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None

def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()

def lookup(data,path):
    for key in path.split("."):
        if isinstance(data,list):
            data=data[int(key)]
        elif isinstance(data,dict):
            data=data[key]
        else:
            raise TypeError("Unexpected JSON structure")
    return data

def classify(data,path):
    try:
        value=lookup(data,path)
    except (ValueError,TypeError,KeyError,IndexError):
        return "SCHEMA_MISMATCH"
    return "DATA_OK" if value not in (None,"",[],{}) else "EMPTY_RESULT"

def fetch(url):
    # Only called with curated constants, not imported catalog URLs.
    if url not in {p["url"] for p in REGISTRY.values()}:
        raise ValueError("Unapproved URL")
    request=urllib.request.Request(url,headers={"User-Agent":UA,"Accept":"application/json"})
    with urllib.request.build_opener(NoRedirect).open(request,timeout=10) as response:
        raw=response.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:
            raise ValueError("Response exceeds size limit")
        return response.status,json.loads(raw)

def probe(id,fetcher=fetch):
    row=REGISTRY[id]
    started=time.monotonic()
    out={"id":id,"checked_at":now(),"status":"NETWORK_ERROR","http_status":None,
         "rights_status":"REVIEW_REQUIRED","production_approved":False}
    try:
        code,data=fetcher(row["url"])
        out.update(http_status=code,status=classify(data,row["expected"]) if code==200 else "HTTP_ERROR")
    except urllib.error.HTTPError as e:
        out.update(http_status=e.code,status={401:"AUTH_REQUIRED",403:"FORBIDDEN",429:"RATE_LIMITED"}.get(e.code,"HTTP_ERROR"))
    except (json.JSONDecodeError,UnicodeDecodeError):
        out["status"]="INVALID_JSON"
    except ValueError:
        out["status"]="INVALID_OR_OVERSIZED"
    except (OSError,TimeoutError):
        pass
    out["elapsed_ms"]=round((time.monotonic()-started)*1000)
    return out

def inventory():
    return [{"id":r["id"],"category":r["category"],"docs":r["docs"],
             "existing_adapter":r["existing_adapter"] or None,
             "auth_status":"KEYLESS_CANDIDATE","live_status":"NOT_TESTED",
             "commercial_status":"REVIEW_REQUIRED","note":RESTRICTIONS.get(r["id"],"Verify terms and quotas.")}
            for r in REGISTRY.values()]

def import_catalog(path):
    """Import a local Public APIs Markdown README as discovery candidates, no network."""
    if Path(path).stat().st_size>5_000_000:
        raise ValueError("Catalogue too large")
    result={}
    category="unknown"
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.startswith("### "):
            category=line[4:].strip()
        match=re.match(r"^\|\s*\[([^\]]+)\]\((https://[^)\s]+)\)\s*\|\s*[^|]*\|\s*No\s*\|\s*Yes\s*\|",line,re.I)
        if not match:
            continue
        name,url=match.groups()
        p=urlsplit(url)
        if not p.hostname or p.username or p.password:
            continue
        key=(p.hostname.lower(),name.casefold())
        result[key]={"name":name[:120],"docs_candidate":url[:600],"category":category[:80],
                     "status":"DISCOVERED_UNVERIFIED","probe_allowed":False}
    return list(result.values())

class Tests(unittest.TestCase):
    def test_registry(self):
        self.assertEqual(len(REGISTRY),len(ROWS))
        self.assertTrue(all(urlsplit(r["url"]).scheme=="https" for r in REGISTRY.values()))
    def test_response(self):
        self.assertEqual(probe("artic",lambda u:(200,{"data":[{"id":1}]}))["status"],"DATA_OK")
        self.assertEqual(probe("artic",lambda u:(200,{"data":[]}))["status"],"EMPTY_RESULT")
        self.assertEqual(probe("artic",lambda u:(200,{"error":"fake"}))["status"],"SCHEMA_MISMATCH")
    def test_http(self):
        for code,expected in [(401,"AUTH_REQUIRED"),(403,"FORBIDDEN"),(429,"RATE_LIMITED")]:
            def fake(u):
                raise urllib.error.HTTPError(u,code,"",{},None)
            self.assertEqual(probe("artic",fake)["status"],expected)
    def test_nested(self):
        self.assertEqual(classify([{},[{"value":12}]],"1"),"DATA_OK")
    def test_block_arbitrary(self):
        with self.assertRaises(ValueError):
            fetch("https://example.com/")
    def test_catalog(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"README.md"
            p.write_text("### Art\n| [Example](https://example.org/docs) | desc | No | Yes | Yes |\n| [Example](https://example.org/docs) | desc | No | Yes | Yes |\n| [Other](https://example.net/) | desc | apiKey | Yes | Yes |",encoding="utf-8")
            self.assertEqual(len(import_catalog(p)),1)
            self.assertFalse(import_catalog(p)[0]["probe_allowed"])

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--self-test",action="store_true")
    parser.add_argument("--probe",nargs="+",choices=sorted(REGISTRY))
    parser.add_argument("--import-readme")
    parser.add_argument("--out",type=Path)
    args=parser.parse_args()
    if args.self_test:
        suite=unittest.defaultTestLoader.loadTestsFromTestCase(Tests)
        raise SystemExit(0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1)
    ids=list(dict.fromkeys(args.probe or []))
    if len(ids)>MAX_PROBES:
        parser.error("Maximum 10 distinct curated probes per explicit invocation")
    report={"schema":"free-api-engine-v1","generated_at":now(),"catalog_sources":SOURCES,
            "inventory":inventory(),"historical_catalog":"docs/CATALOGO_API_PUBBLICHE_V2.md",
            "historical_test":"https://github.com/GGIANLUCAA/Tra-le-pagine-/pull/211",
            "probes":[],"imported_candidates":[]}
    if args.import_readme:
        report["imported_candidates"]=import_catalog(args.import_readme)
    for i,id in enumerate(ids):
        if i:
            time.sleep(2)
        report["probes"].append(probe(id))
    by_id={p["id"]:p for p in report["probes"]}
    for row in report["inventory"]:
        if row["id"] in by_id:
            row["live_status"]=by_id[row["id"]]["status"]
    output=json.dumps(report,indent=2,ensure_ascii=False)+"\n"
    if args.out:
        args.out.parent.mkdir(parents=True,exist_ok=True)
        args.out.write_text(output,encoding="utf-8")
    print(output)

if __name__=="__main__":
    main()
