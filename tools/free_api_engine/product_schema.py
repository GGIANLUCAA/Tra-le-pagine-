"""Conservative product/offer extractor for already retrieved public HTML.
No network access. Reject unrelated offers rather than guessing from page text.
"""
import json
import re
from decimal import Decimal, InvalidOperation
from html.parser import HTMLParser
from urllib.parse import urlsplit

class JsonLD(HTMLParser):
    def __init__(self):
        super().__init__()
        self.active=False
        self.buf=[]
        self.docs=[]
    def handle_starttag(self,tag,attrs):
        if tag=="script" and dict(attrs).get("type","").lower()=="application/ld+json":
            self.active=True
            self.buf=[]
    def handle_data(self,data):
        if self.active:self.buf.append(data)
    def handle_endtag(self,tag):
        if tag=="script" and self.active:
            try:self.docs.append(json.loads("".join(self.buf)))
            except (ValueError,RecursionError):pass
            self.active=False

def walk(x,depth=0):
    if depth>20:return
    if isinstance(x,dict):
        yield x
        for v in x.values():yield from walk(v,depth+1)
    elif isinstance(x,list):
        for v in x:yield from walk(v,depth+1)

def identity(url):
    try:
        p=urlsplit(url)
        if p.scheme!="https" or not p.hostname:return None
        return (p.hostname.lower().removeprefix("www."),p.path.rstrip("/"))
    except (ValueError,TypeError,AttributeError):return None

def types(x):
    t=x.get("@type",[])
    return {str(v).rsplit("/",1)[-1] for v in (t if isinstance(t,list) else [t])}

def extract(raw_html,page_url):
    if not isinstance(raw_html,str) or len(raw_html)>5_000_000:return {"state":"HTML_MISSING_OR_LIMIT","offers":[]}
    parser=JsonLD();parser.feed(raw_html)
    products=[x for x in walk(parser.docs) if types(x)&{"Product","Vehicle","Car","IndividualProduct"} and isinstance(x.get("name"),str)]
    target=identity(page_url)
    matching=[x for x in products if target and any(identity(v)==target for v in (x.get("url"),x.get("@id")) if isinstance(v,str))]
    chosen=matching if matching else products if len(products)==1 and not any(identity(products[0].get(k)) for k in ("url","@id")) else []
    if not chosen:return {"state":"AMBIGUOUS_OR_NO_PRODUCT","products":len(products),"offers":[]}
    rows=[]
    for product in chosen:
        offers=product.get("offers",[])
        if isinstance(offers,dict):offers=[offers]
        if not isinstance(offers,list):continue
        for offer in offers:
            if not isinstance(offer,dict):continue
            if identity(offer.get("url")) and identity(offer["url"])!=target:continue
            currency=str(offer.get("priceCurrency","")).upper()
            if not re.fullmatch(r"[A-Z]{3}",currency):continue
            value=offer.get("price",offer.get("lowPrice"))
            try:price=Decimal(str(value))
            except (InvalidOperation,ValueError):continue
            if not price.is_finite() or price<=0:continue
            imgs=product.get("image",[])
            if not isinstance(imgs,list):imgs=[imgs]
            image_urls=[]
            for img in imgs:
                v=img.get("url") or img.get("contentUrl") if isinstance(img,dict) else img
                if isinstance(v,str) and identity(v):image_urls.append(v)
            rows.append({"title":product["name"][:250],"price":str(price),"currency":currency,
                         "price_type":"from" if "price" not in offer else "offer",
                         "availability":offer.get("availability"),
                         "image_urls":list(dict.fromkeys(image_urls))[:20],
                         "identity":"url_match" if matching else "single_schema_product",
                         "source":"schema.org","review_required":price<=1 or not matching})
    unique=list({json.dumps(x,sort_keys=True):x for x in rows}.values())
    return {"state":"OFFER_CANDIDATE" if unique else "NO_VALID_OFFER","products":len(products),"offers":unique[:10]}

if __name__=="__main__":
    page="https://example.com/item/1"
    def doc(x):return '<script type="application/ld+json">'+json.dumps(x)+'</script>'
    product={"@type":"Product","name":"Caravan","url":page,"image":"https://example.com/photo.jpg","offers":{"@type":"Offer","price":"5000","priceCurrency":"EUR"}}
    other={**product,"url":"https://example.com/item/2","name":"Other"}
    assert extract(doc([product,other]),page)["offers"][0]["price"]=="5000"
    assert extract(doc(other),page)["offers"]==[]
    assert extract(doc([dict(product,url=None),dict(other,url=None)]),page)["offers"]==[]
    for bad in ("NaN","Infinity","-5","0","not a price"):
        assert not extract(doc(dict(product,offers={"price":bad,"priceCurrency":"EUR"})),page)["offers"]
    assert extract(doc(dict(product,offers={"lowPrice":"1","priceCurrency":"EUR"})),page)["offers"][0]["review_required"]
    assert extract(doc(dict(product,offers={"price":100,"priceCurrency":"EUR","url":other["url"]})),page)["offers"]==[]
    print("PRODUCT_SCHEMA_SELF_TEST_OK")
