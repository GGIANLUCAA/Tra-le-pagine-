#!/usr/bin/env python3
"""Reusable, credential-free typed reads. No arbitrary URLs, no secrets.

Not a hosted gateway. Commercial use is not approved by technical success.
Run --self-test offline; execute one explicit request per CLI invocation.
"""
import argparse,json,re,time,urllib.parse,urllib.request,urllib.error,unittest
from datetime import datetime,timezone
from pathlib import Path
from engine import NoRedirect,lookup,MAX_BYTES,UA

# Each operation has a fixed host/path, allowed inputs and expected response.
OPERATIONS={
 "art.search":("https://api.artic.edu/api/v1/artworks/search","data","Art Institute Chicago"),
 "research.crossref":("https://api.crossref.org/works","message.items","Crossref"),
 "software.pypi":("https://pypi.org/pypi/","info.name","PyPI"),
 "economy.population":("https://api.worldbank.org/v2/country/","1","World Bank"),
 "currency.ecb":("https://api.frankfurter.dev/v1/latest","rates","Frankfurter"),
 "calendar.holidays":("https://date.nager.at/api/v3/PublicHolidays/","0.date","Nager.Date"),
 "software.npm":("https://registry.npmjs.org/","name","npm"),
 "research.wikidata":("https://www.wikidata.org/w/api.php","search","Wikidata"),
 "media.openverse":("https://api.openverse.org/v1/images/","results","Openverse"),
 "research.books":("https://openlibrary.org/search.json","docs","Open Library"),
 "network.rdap_com":("https://rdap.verisign.com/com/v1/domain/","ldhName","Verisign RDAP"),
 "design.color_lookup":("https://www.thecolorapi.com/id","hex.value","The Color API"),
 "design.palette_names":("https://api.color.pizza/v1/","colors","Color Pizza"),
 "geo.postcode_br":("https://viacep.com.br/ws/","cep","ViaCEP"),
 "geo.fr_commune":("https://geo.api.gouv.fr/communes/","code","French geographic API"),
 "science.chemical":("https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/","PropertyTable.Properties","PubChem"),
 "calendar.holidays_v4":("https://nagerholidays.com/api/v4/Holidays/","0.date","Nager.Date v4"),
 "media.tv_search":("https://api.tvmaze.com/search/shows","0.show.id","TVmaze"),
 "music.artist_search":("https://musicbrainz.org/ws/2/artist/","artists","MusicBrainz"),
 "food.fruit":("https://www.fruityvice.com/api/fruit/","name","Fruityvice"),
 "software.lifecycle":("https://endoflife.date/api/v1/products/","result.name","EndOfLife.date"),
}
def query(value):
    if not isinstance(value,str) or not 1<=len(value.strip())<=100 or any(ord(c)<32 or ord(c)==127 for c in value):
        raise ValueError("Invalid query")
    return value.strip()

def make_url(operation,value,limit=3):
    if operation not in OPERATIONS or type(limit) is not int or not 1<=limit<=5:
        raise ValueError("Invalid operation or limit")
    base,expected,provider=OPERATIONS[operation]
    v=query(value)
    params=None
    if operation=="art.search":
        params={"q":v,"limit":limit,"fields":"id,title,artist_display,date_display,is_public_domain,image_id"}
    elif operation=="research.crossref":
        params={"query.bibliographic":v,"rows":limit,"select":"DOI,title,author,published"}
    elif operation=="software.pypi":
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,80}(?:@[A-Za-z0-9][A-Za-z0-9._+-]{0,40})?",v):
            raise ValueError("Invalid package name/version")
        base+=v.replace("@","/")+"/json"
    elif operation=="economy.population":
        if not re.fullmatch(r"[A-Z]{3}",v):
            raise ValueError("Use ISO3 country code")
        base+=v+"/indicator/SP.POP.TOTL"
        params={"format":"json","per_page":limit}
    elif operation=="currency.ecb":
        if not re.fullmatch(r"[A-Z]{3}",v):
            raise ValueError("Use ISO3 currency code")
        params={"base":"EUR","symbols":v}
    elif operation=="calendar.holidays":
        if not re.fullmatch(r"20[2-9][0-9]/[A-Z]{2}",v):
            raise ValueError("Use YYYY/ISO2, e.g. 2027/IT")
        base+=v
    elif operation=="software.npm":
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,80}",v):
            raise ValueError("Invalid unscoped package")
        base+=v+"/latest"
    elif operation=="research.wikidata":
        params={"action":"wbsearchentities","search":v,"language":"en","limit":limit,"format":"json"}
    elif operation=="media.openverse":
        params={"q":v,"page_size":limit}
    elif operation=="research.books":
        params={"q":v,"limit":limit,"fields":"key,title,author_name,first_publish_year"}
    elif operation=="network.rdap_com":
        v=v.lower()
        if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.com",v):
            raise ValueError("Use one .com domain")
        base+=v
    elif operation in ("design.color_lookup","design.palette_names"):
        if operation=="design.color_lookup":
            if not re.fullmatch(r"[0-9A-Fa-f]{6}",v): raise ValueError("Use 6 hexadecimal digits")
            params={"hex":v}
        else:
            if not re.fullmatch(r"[0-9A-Fa-f]{6}(?:,[0-9A-Fa-f]{6}){0,4}",v): raise ValueError("Use 1..5 comma separated hex colors")
            if len(v.split(","))>limit: raise ValueError("Palette exceeds limit")
            params={"values":v}
    elif operation=="geo.postcode_br":
        if not re.fullmatch(r"[0-9]{8}",v): raise ValueError("Use Brazilian CEP: 8 digits")
        base+=v+"/json/"
    elif operation=="geo.fr_commune":
        if not re.fullmatch(r"(?:[0-9]{5}|2[AB][0-9]{3})",v): raise ValueError("Use French INSEE code")
        base+=v;params={"fields":"nom,code,population,codeDepartement,codeRegion"}
    elif operation=="science.chemical":
        if not re.fullmatch(r"[1-9][0-9]{0,9}",v): raise ValueError("Use PubChem CID")
        base+=v+"/property/MolecularFormula,MolecularWeight/JSON"
    elif operation=="calendar.holidays_v4":
        if not re.fullmatch(r"20[2-9][0-9]/[A-Z]{2}",v): raise ValueError("Use YYYY/ISO2")
        year,country=v.split("/")
        base+=country+"/"+year
    elif operation=="media.tv_search":
        params={"q":v}
    elif operation=="music.artist_search":
        params={"query":v,"fmt":"json","limit":limit}
    elif operation in ("food.fruit","software.lifecycle"):
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,59}",v): raise ValueError("Use name or slug")
        base+=v.lower()+("/" if operation=="software.lifecycle" else "")
    return base+("?" + urllib.parse.urlencode(params) if params else ""),expected,provider

def execute(operation,value,limit=3,transport=None):
    url,expected,provider=make_url(operation,value,limit)
    start=time.monotonic()
    report={"operation":operation,"provider":provider,"checked_at":datetime.now(timezone.utc).isoformat(),"status":"NETWORK_ERROR","data":None,"commercial_status":"REVIEW_REQUIRED","http_status":None}
    try:
        if transport is None:
            req=urllib.request.Request(url,headers={"User-Agent":UA,"Accept":"application/json"})
            with urllib.request.build_opener(NoRedirect()).open(req,timeout=12) as response:
                raw=response.read(MAX_BYTES+1)
                if len(raw)>MAX_BYTES:
                    raise ValueError("Response too large")
                code,payload=response.status,json.loads(raw)
        else:
            code,payload=transport(url)
        report["http_status"]=code
        if code!=200:
            report["status"]="HTTP_ERROR"
        else:
            try:
                data=lookup(payload,expected)
                # Retain useful limited metadata instead of dumping full source objects.
                if operation=="software.pypi":
                    info=payload["info"]
                    data={k:info.get(k) for k in ("name","version","summary","requires_python","license")}
                elif operation=="software.npm":
                    data={k:payload.get(k) for k in ("name","version","description","license")}
                elif operation in ("calendar.holidays","calendar.holidays_v4"):
                    data=payload[:limit]
                elif operation=="network.rdap_com":
                    data={k:payload.get(k) for k in ("ldhName","status","events","secureDNS","nameservers")}
                    data["nameservers"]=[x.get("ldhName") for x in payload.get("nameservers",[]) if isinstance(x,dict)]
                    data["registrars"]=[{"handle":x.get("handle"),"publicIds":x.get("publicIds")} for x in payload.get("entities",[]) if isinstance(x,dict) and "registrar" in x.get("roles",[])]
                elif operation=="design.color_lookup":
                    data={k:payload.get(k) for k in ("hex","rgb","hsl","name","XYZ","CMYK","contrast")}
                elif operation=="geo.postcode_br":
                    data={k:payload.get(k) for k in ("cep","localidade","uf","ibge","ddd","logradouro","bairro")}
                elif operation=="geo.fr_commune":
                    data={k:payload.get(k) for k in ("nom","code","population","codeDepartement","codeRegion")}
                elif operation=="media.tv_search":
                    data=[{k:x["show"].get(k) for k in ("id","name","premiered","language","genres","status","url","summary")} for x in payload[:limit]]
                elif operation=="food.fruit":
                    data={k:payload.get(k) for k in ("name","id","family","order","genus","nutritions")}
                elif operation=="software.lifecycle":
                    data={"name":payload["result"]["name"],"releases":payload["result"].get("releases",[])[:limit]}
                if isinstance(data,list):
                    data=data[:limit]
                report.update(status="EMPTY_RESULT" if data in (None,"",[],{}) else "DATA_OK",data=data)
            except (KeyError,IndexError,TypeError,ValueError):
                report["status"]="SCHEMA_MISMATCH"
    except urllib.error.HTTPError as e:
        report.update(http_status=e.code,status={401:"AUTH_REQUIRED",403:"FORBIDDEN",429:"RATE_LIMITED"}.get(e.code,"HTTP_ERROR"))
    except (ValueError,UnicodeDecodeError):
        report["status"]="INVALID_OR_OVERSIZED"
    except (OSError,TimeoutError):
        pass
    report["elapsed_ms"]=round((time.monotonic()-start)*1000)
    return report

class Tests(unittest.TestCase):
    def test_art(self):
        r=execute("art.search","Sorolla",transport=lambda url:(200,{"data":[{"id":1}]}))
        self.assertEqual(r["status"],"DATA_OK")
        self.assertEqual(r["data"],[{"id":1}])
    def test_encoded(self):
        u,_,_=make_url("research.crossref","a&rows=100",2)
        self.assertEqual(urllib.parse.parse_qs(urllib.parse.urlsplit(u).query)["rows"],["2"])
    def test_block_path(self):
        for v in ("../../x","https://bad.example","a?x=b","a/b"):
            with self.assertRaises(ValueError): make_url("software.pypi",v)
    def test_versioned_pypi(self):
        url,_,_=make_url("software.pypi","Pillow@11.3.0")
        self.assertEqual(url,"https://pypi.org/pypi/Pillow/11.3.0/json")
    def test_new_url_constraints(self):
        for op,value in (("network.rdap_com","https://bad.example"),("geo.postcode_br","../../x"),("science.chemical","0"),("design.palette_names","ff00ff,000000"),("geo.fr_commune","bad")):
            with self.assertRaises(ValueError): make_url(op,value,1)
        self.assertEqual(make_url("calendar.holidays_v4","2027/IT")[0],"https://nagerholidays.com/api/v4/Holidays/IT/2027")
    def test_rdap_projection(self):
        r=execute("network.rdap_com","example.com",transport=lambda u:(200,{"ldhName":"EXAMPLE.COM","entities":[{"roles":["registrant"],"vcardArray":["private"]}]}))
        self.assertEqual(r["data"]["registrars"],[])
        self.assertNotIn("entities",r["data"])
    def test_limit(self):
        with self.assertRaises(ValueError):make_url("art.search","x",500)
    def test_worldbank(self):
        r=execute("economy.population","ITA",transport=lambda u:(200,[{},[{"value":100}]]))
        self.assertEqual(r["data"],[{"value":100}])
    def test_empty(self):
        self.assertEqual(execute("art.search","xyz",transport=lambda u:(200,{"data":[]}))["status"],"EMPTY_RESULT")
    def test_error(self):
        self.assertEqual(execute("art.search","x",transport=lambda u:(200,{"error":1}))["status"],"SCHEMA_MISMATCH")
    def test_unknown(self):
        with self.assertRaises(ValueError):make_url("arbitrary.url","anything")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--operation",choices=sorted(OPERATIONS))
    p.add_argument("--value")
    p.add_argument("--limit",type=int,default=3)
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    if a.self_test:
        raise SystemExit(0 if unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests)).wasSuccessful() else 1)
    if not a.operation or not a.value:p.error("operation and value required")
    r=execute(a.operation,a.value,a.limit)
    s=json.dumps(r,ensure_ascii=False,indent=2)+"\n"
    if a.out:
        a.out.parent.mkdir(parents=True,exist_ok=True)
        a.out.write_text(s,encoding="utf-8")
    print(s)
