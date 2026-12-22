"""Opt-in bounded commercial extraction runner.
Offline evidence mode by default; live mode needs explicit reviewed URLs.
Never discovers or follows extracted links. Never retries access denials.
Keep Octocrawl loopback-only with appropriate outbound network restrictions.
"""
import argparse
import json
import re
import time
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, ProxyHandler, HTTPRedirectHandler
from decimal import Decimal, InvalidOperation
from product_page import assess
from product_schema import identity

API="http://127.0.0.1:8787/v1/scrape"
MAX_BYTES=8_000_000
ROUTES={
    "www.subito.it":("Subito",r"/caravan-e-camper/[^/]+-\d+\.htm"),
    "www.trovocamper.it":("TrovoCamper",r"/[^/]+-annuncio-\d+"),
    "www.camperonline.it":("CamperOnLine",r"/camper-usati/caravan-[^/]+_\d+"),
    "www.marktplaats.nl":("Marktplaats",r"/v/caravans-en-kamperen/caravans/m\d+[^/]*"),
    "www.kleinanzeigen.de":("Kleinanzeigen",r"/s-anzeige/[^/]+/\d+-\d+-\d+"),
    "www.camperusati.eu":("Camperusati.eu",r"/camper-usati-[^/]+/[^/]+_\d{6}-[a-z_]+\.php"),
    "www.gumtree.com":("Gumtree",r"/p/caravans/[^/]+/\d+"),
    "chinamaygood.en.made-in-china.com":("Made-in-China",r"/product/[^/]+/[^/]+\.html"),
}
HOLD={"www.ebay.it","www.facebook.com","www.instagram.com","www.tiktok.com",
      "www.autoscout24.it","www.amazon.it","www.aliexpress.us","www.vinted.it"}

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*a,**kw):return None

def route(url):
    p=urlsplit(url)
    if p.scheme!="https" or not p.hostname or p.username or p.password or p.port not in (None,443) or p.query or p.fragment:
        raise ValueError("reviewed canonical HTTPS listing URL required")
    if p.hostname in HOLD:raise ValueError("provider on hold")
    spec=ROUTES.get(p.hostname)
    if not spec or not re.fullmatch(spec[1],p.path):raise ValueError("unsupported listing route")
    return spec[0],p.hostname

def validate_manifest(rows):
    if not isinstance(rows,list) or not 1<=len(rows)<=10:raise ValueError("1..10 reviewed URLs required")
    seen=set()
    for row in rows:
        if not isinstance(row,dict) or not isinstance(row.get("url"),str):raise ValueError("invalid row")
        route(row["url"])
        if row.get("access_review")!="APPROVED" or not isinstance(row.get("review_reference"),str) or not row["review_reference"].strip():
            raise ValueError("explicit access review reference required")
        if row["url"] in seen:raise ValueError("duplicate URL")
        seen.add(row["url"])
    return rows

def fetch_local(url):
    payload={"url":url,"formats":["rawHtml"],"fastMode":True,"timeout":12000}
    req=Request(API,data=json.dumps(payload).encode(),headers={"Content-Type":"application/json"})
    with build_opener(ProxyHandler({}),NoRedirect()).open(req,timeout=17) as r:
        raw=r.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:raise ValueError("response cap")
    return json.loads(raw)

def run_batch(rows,fetch=fetch_local,delay=time.sleep):
    validate_manifest(rows)
    blocked=set();out=[]
    for row in rows:
        url=row["url"];site,host=route(url)
        receipt={"site":site,"url":url,"sale_conditions_verified":False}
        if host in blocked:
            out.append({**receipt,"state":"HOST_ON_HOLD"});continue
        start=time.monotonic()
        try:
            d=fetch(url);ev=d.get("evidence") or {}
            code=ev.get("httpStatus");final=ev.get("finalUrl")
            receipt.update(http=code,engine=d.get("status"))
            if code in (401,403,429) or d.get("status")=="blocked":
                blocked.add(host);receipt["state"]="ACCESS_HOLD"
            elif d.get("status")!="success" or code!=200 or d.get("truncated") is not False:
                receipt["state"]="UNVERIFIED_RESPONSE"
            elif not final or identity(final)!=identity(url) or urlsplit(final).hostname!=host:
                receipt["state"]="IDENTITY_UNVERIFIED"
            else:
                r=assess(d.get("rawHtml") or "",url)
                receipt.update(r)
                for offer in receipt.get("offers",[]):
                    offer["review_required"]=True
                    offer["sale_conditions_verified"]=False
        except Exception as exc:
            receipt.update(state="ERROR",error_type=type(exc).__name__)
        receipt["ms"]=round((time.monotonic()-start)*1000)
        out.append(receipt);delay(1)
    return out

def historical_report(snapshot,max_eur=None):
    rows=[]
    for r in snapshot["records"]:
        try:n=Decimal(str(r["price"]))
        except (InvalidOperation,ValueError):continue
        if not n.is_finite() or n<=0:continue
        if max_eur is not None and (r.get("currency")!="EUR" or n>max_eur):continue
        rows.append({**r,"historical":True,"review_required":True,"sale_conditions_verified":False})
    rows.sort(key=lambda r:(r.get("currency",""),Decimal(str(r["price"]))))
    return {"mode":"historical_evidence","date":snapshot.get("date"),"count":len(rows),"sites":sorted({r["site"] for r in rows}),"records":rows}

def self_test():
    u="https://www.subito.it/caravan-e-camper/test-123.htm"
    v="https://www.subito.it/caravan-e-camper/test-456.htm"
    def approved(x):return {"url":x,"access_review":"APPROVED","review_reference":"offline fixture only"}
    data=[approved(u),approved(v)]
    calls=[]
    def denied(x):
        calls.append(x);return {"status":"blocked","evidence":{"httpStatus":403}}
    r=run_batch(data,denied,lambda _:None)
    assert [x["state"] for x in r]==["ACCESS_HOLD","HOST_ON_HOLD"] and calls==[u]
    def response(x):
        return {"status":"success","truncated":False,"evidence":{"httpStatus":200,"finalUrl":x},"rawHtml":'<h1>Hobby Caravan</h1><link rel="canonical" href="'+x+'"><script type="application/ld+json">{"@type":"Product","name":"Hobby Caravan","offers":{"price":2000,"priceCurrency":"EUR"}}</script>'}
    r=run_batch([approved(u)],response,lambda _:None)
    assert r[0]["state"]=="PAGE_CORROBORATED_CANDIDATE" and r[0]["offers"][0]["review_required"]
    assert run_batch([approved(u)],lambda x:{**response(x),"evidence":{"httpStatus":200}},lambda _:None)[0]["state"]=="IDENTITY_UNVERIFIED"
    assert run_batch([approved(u)],lambda x:{**response(x),"truncated":True},lambda _:None)[0]["state"]=="UNVERIFIED_RESPONSE"
    for bad in ([{"url":u}],[approved("https://www.autoscout24.it/foo")],[approved(u),approved(u)]):
        try:validate_manifest(bad)
        except ValueError:pass
        else:raise AssertionError("manifest gate")
    print("COMMERCIAL_BATCH_SELF_TEST_OK")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    mode=p.add_mutually_exclusive_group()
    mode.add_argument("--self-test",action="store_true")
    mode.add_argument("--live-manifest",type=Path)
    p.add_argument("--evidence",type=Path,default=Path(__file__).parent/"evidence/commercial-evidence-snapshot-20261205.json")
    p.add_argument("--max-eur",type=Decimal)
    p.add_argument("--out",type=Path)
    args=p.parse_args()
    if args.self_test:self_test()
    else:
        if args.max_eur is not None and (not args.max_eur.is_finite() or args.max_eur<=0):p.error("max-eur must be positive finite")
        result={"mode":"live_reviewed","records":run_batch(json.loads(args.live_manifest.read_text()))} if args.live_manifest else historical_report(json.loads(args.evidence.read_text()),args.max_eur)
        s=json.dumps(result,ensure_ascii=False,indent=2)+"\n"
        if args.out:args.out.write_text(s)
        else:print(s,end="")
