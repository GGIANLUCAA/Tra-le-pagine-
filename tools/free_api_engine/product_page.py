"""Conservative page-level corroboration for the existing product schema parser.
Pure HTML processing: no requests, no automatic approval of sale conditions.
"""
from html.parser import HTMLParser
from urllib.parse import urljoin
from decimal import Decimal, InvalidOperation
import re
import unicodedata
from product_schema import extract, identity

class PageMeta(HTMLParser):
    def __init__(self):
        super().__init__()
        self.meta={}
        self.canonical=[]
        self.h1=[]
        self.in_h1=False
        self.price_nodes=[]
        self.in_price=False
        self.price_tag=None
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="link" and "canonical" in a.get("rel","").lower().split():
            self.canonical.append(a.get("href",""))
        if tag=="meta" and a.get("content"):
            for k in ("property","name","itemprop"):
                if a.get(k):self.meta.setdefault(a[k].lower(),[]).append(a["content"])
        if tag=="h1":self.in_h1=True;self.h1.append("")
        if a.get("id")=="viewad-price" and not self.in_price:
            self.in_price=True;self.price_tag=tag;self.price_nodes.append("")
    def handle_endtag(self,tag):
        if tag=="h1":self.in_h1=False
        if self.in_price and tag==self.price_tag:self.in_price=False
    def handle_data(self,data):
        if self.in_h1:self.h1[-1]+=data
        if self.in_price:self.price_nodes[-1]+=data

def words(s):
    return set(re.findall(r"[^\W_]+",unicodedata.normalize("NFKC",s or "").casefold()))

def decimal(s):
    try:
        n=Decimal(str(s))
        return n if n.is_finite() and n>0 else None
    except (InvalidOperation,ValueError):return None

def assess(html,url):
    if not isinstance(html,str) or len(html)>5_000_000 or not identity(url):
        return {"state":"UNVERIFIED","offers":[]}
    m=PageMeta();m.feed(html)
    target=identity(url)
    canon={identity(urljoin(url,x)) for x in m.canonical if x}
    og={identity(urljoin(url,x)) for x in m.meta.get("og:url",[]) if x}
    page_match=canon=={target} or og=={target}
    h1=" ".join(m.h1[0].split()) if len(m.h1)==1 else ""
    r=extract(html,url)
    result={"state":r["state"],"offers":[],"page_match":page_match,"h1":h1[:250]}
    for offer in r["offers"]:
        a=words(offer["title"]);b=words(h1)
        overlap=len(a&b)/max(1,len(a))
        n=decimal(offer["price"])
        supported=bool(page_match and len(a)>=2 and overlap>=.8 and n and n>1)
        result["offers"].append({**offer,"page_identity_corroborated":supported,"title_overlap":round(overlap,3),"sale_conditions_verified":False})
    if any(x["page_identity_corroborated"] for x in result["offers"]):
        result["state"]="PAGE_CORROBORATED_CANDIDATE"
    # Narrow fallback for a known public listing template. No guessed currency,
    # no generic scanning of prices from recommendations or page footer.
    if not result["offers"] and target[0]=="kleinanzeigen.de" and target[1].startswith("/s-anzeige/"):
        amounts={decimal(x) for x in m.meta.get("price",[])}
        title_ok=bool(h1 and len(words(h1))>=2 and words(h1)==words(m.meta.get("og:title",[""])[0]))
        visible=" ".join(m.price_nodes[0].split()) if len(m.price_nodes)==1 else ""
        # German grouping and explicit euro symbol only; reject VB/from wording.
        match=re.fullmatch(r"(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d{2}))?\s*€",visible)
        n=decimal(match[1].replace(".","")+"."+(match[2] or "00")) if match else None
        if page_match and title_ok and n and n>1 and amounts=={n}:
            result["state"]="PAGE_CORROBORATED_CANDIDATE"
            result["offers"]=[{"title":h1[:250],"price":str(n),"currency":"EUR","price_type":"offer","source":"meta_price+visible_viewad_price","page_identity_corroborated":True,"sale_conditions_verified":False,"review_required":True}]
        else:
            result["diagnostic"]={"price_meta_present":bool(m.meta.get("price")),"price_node_present":bool(m.price_nodes),"visible_price_matches_format":bool(match)}
    return result

if __name__=="__main__":
    import json
    url="https://www.kleinanzeigen.de/s-anzeige/test/123"
    base='<link rel="canonical" href="'+url+'"><meta property="og:title" content="Hobby Caravan"><h1>Hobby Caravan</h1>'
    def test(value,visible):
        return assess(base+'<meta name="price" content="'+value+'"><h2 id="viewad-price">'+visible+'</h2>',url)
    assert test("40100.00","40.100 €")["state"]=="PAGE_CORROBORATED_CANDIDATE"
    assert not test("40100.00","41.100 €")["offers"]
    assert not test("40100.00","40.100")["offers"]
    assert not test("40100.00","40.100 € VB")["offers"]
    p={"@type":"Product","name":"Hobby Caravan","offers":{"price":2000,"priceCurrency":"EUR"}}
    html=base+'<script type="application/ld+json">'+json.dumps(p)+'</script>'
    assert assess(html,url)["state"]=="PAGE_CORROBORATED_CANDIDATE"
    assert not assess(html.replace("<h1>Hobby Caravan","<h1>Different listing"),url)["offers"][0]["page_identity_corroborated"]
    assert not assess(html,"https://www.kleinanzeigen.de/s-anzeige/test/456")["offers"][0]["page_identity_corroborated"]
    print("PRODUCT_PAGE_SELF_TEST_OK")
