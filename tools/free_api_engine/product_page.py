"""Conservative page-level corroboration for the existing product schema parser.
Pure HTML processing: no requests, no automatic approval of sale conditions.
"""
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit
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
        self.listing_images=[]
        self.camper_prices={"anteprima01":[],"anteprima03":[]}
        self.td_stack=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="link" and "canonical" in a.get("rel","").lower().split():
            self.canonical.append(a.get("href",""))
        if tag=="meta" and a.get("content"):
            for k in ("property","name","itemprop"):
                if a.get(k):self.meta.setdefault(a[k].lower(),[]).append(a["content"])
        if tag=="img" and a.get("id") in ("viewad-image","foto2"):
            src=a.get("src") or a.get("data-src")
            if src:self.listing_images.append((a["id"],src))
        if tag=="td":
            classes=set(a.get("class","").split())&set(self.camper_prices)
            self.td_stack.append(next(iter(classes)) if len(classes)==1 else None)
        if tag=="h1":self.in_h1=True;self.h1.append("")
        if a.get("id")=="viewad-price" and not self.in_price:
            self.in_price=True;self.price_tag=tag;self.price_nodes.append("")
    def handle_endtag(self,tag):
        if tag=="td" and self.td_stack:self.td_stack.pop()
        if tag=="h1":self.in_h1=False
        if self.in_price and tag==self.price_tag:self.in_price=False
    def handle_data(self,data):
        if self.td_stack and self.td_stack[-1]:
            self.camper_prices[self.td_stack[-1]].append(" ".join(data.split()))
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
        # Explicit euro symbol; VB is a negotiable asking price, never a fixed sale price.
        match=re.fullmatch(r"(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d{2}))?\s*€(?:\s+(VB))?",visible)
        n=decimal(match[1].replace(".","")+"."+(match[2] or "00")) if match else None
        if page_match and title_ok and n and n>1 and amounts=={n}:
            result["state"]="PAGE_CORROBORATED_CANDIDATE"
            imgs=[]
            for kind,src in m.listing_images:
                v=urljoin(url,src);p=urlsplit(v)
                if kind=="viewad-image" and p.scheme=="https" and p.hostname=="img.kleinanzeigen.de" and p.path.startswith("/api/v1/prod-ads/images/"):
                    imgs.append(v)
            result["offers"]=[{"title":h1[:250],"price":str(n),"currency":"EUR","price_type":"negotiable" if match[3] else "offer","source":"meta_price+visible_viewad_price","page_identity_corroborated":True,"sale_conditions_verified":False,"review_required":True,"image_urls":list(dict.fromkeys(imgs))[:20]}]
        else:
            result["diagnostic"]={"price_meta_present":bool(m.meta.get("price")),"price_node_present":bool(m.price_nodes),"visible_price_matches_format":bool(match)}
    # Legacy Camperusati detail: two distinct price cells must agree, heading
    # and direct photo path must corroborate listing ID. No canonical claim.
    if not result["offers"] and target[0]=="camperusati.eu":
        mid=re.search(r"_(\d{6})-[a-z_]+\.php$",target[1],re.I)
        if mid and h1 and len(words(h1)&words(target[1].replace("_"," ").replace("-"," ")))>=2:
            imgs=[]
            for kind,src in m.listing_images:
                v=urljoin(url,src);p=urlsplit(v)
                if kind=="foto2" and p.scheme=="https" and p.hostname in ("www.camperusati.eu","camperusati.eu") and p.path.startswith("/_foto/"+mid[1]+"/"):
                    imgs.append(v)
            sets=[]
            for cls in ("anteprima01","anteprima03"):
                values=set()
                for cell in m.camper_prices[cls]:
                    match=re.fullmatch(r"\s*:?\s*(\d{1,3}(?:\.\d{3})+|\d+),(\d{2})\s*€\s*",cell)
                    if match:values.add(decimal(match[1].replace(".","")+"."+match[2]))
                sets.append(values)
            if imgs and len(sets[0])==1 and sets[0]==sets[1] and None not in sets[0] and next(iter(sets[0]))>1:
                result["state"]="TEMPLATE_CORROBORATED_CANDIDATE"
                result["offers"]=[{"title":h1[:250],"price":str(next(iter(sets[0]))),"currency":"EUR","price_type":"offer","source":"legacy_two_price_cells+listing_photo_id","page_identity_corroborated":False,"template_identity_corroborated":True,"sale_conditions_verified":False,"review_required":True,"image_urls":list(dict.fromkeys(imgs))[:20]}]
            else:result["diagnostic"]={"direct_listing_photo":bool(imgs),"price_cell_counts":[len(x) for x in sets]}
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
    assert test("40100.00","40.100 € VB")["offers"][0]["price_type"]=="negotiable"
    assert not test("40100.00","ab 40.100 €")["offers"]
    legacy="https://www.camperusati.eu/camper-usati-Wingamm/oasi_690_Semintegrale_014652-veneto.php"
    sample='<h1>Camper Usato Wingamm OASI 690 Semintegrale</h1><td class="anteprima01">: 59000,00€</td><td class="anteprima03">59000,00 €</td><img id="foto2" src="../_foto/014652/IMG_5421.jpg">'
    assert assess(sample,legacy)["offers"][0]["price"]=="59000.00"
    nested=sample.replace('<td class="anteprima01">: 59000,00€</td>','<td class="anteprima01">Prezzo <b>: 59000,00€</b><table><tr><td>99,00 €</td></tr></table></td>')
    assert assess(nested,legacy)["offers"][0]["price"]=="59000.00"
    assert not assess(sample.replace("59000,00 €","58000,00 €"),legacy)["offers"]
    assert not assess(sample.replace("/014652/","/999999/"),legacy)["offers"]
    p={"@type":"Product","name":"Hobby Caravan","offers":{"price":2000,"priceCurrency":"EUR"}}
    html=base+'<script type="application/ld+json">'+json.dumps(p)+'</script>'
    assert assess(html,url)["state"]=="PAGE_CORROBORATED_CANDIDATE"
    assert not assess(html.replace("<h1>Hobby Caravan","<h1>Different listing"),url)["offers"][0]["page_identity_corroborated"]
    assert not assess(html,"https://www.kleinanzeigen.de/s-anzeige/test/456")["offers"][0]["page_identity_corroborated"]
    print("PRODUCT_PAGE_SELF_TEST_OK")
