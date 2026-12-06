"""One-off free-quota pilot. No redirects, retries, third-party packages, raw response logs or account data other than numerical quota."""
import datetime
import http.client
import json
import os
import re
import ssl
import time
from urllib.parse import urlencode, urlsplit

PAGE_ID = "61596135027215"
TARGET = "Art Beyond Time"
HOSTS = {"hasdata": "api.hasdata.com", "lurkapi": "api.lurkapi.com"}
KEYS = {"hasdata": "HASDATA_API_KEY", "lurkapi": "LURKAPI_API_KEY"}

def get(provider, path, params=None):
    key = os.environ.get(KEYS[provider], "")
    if not key:
        return {"http": None, "error": "SECRET_MISSING"}, {}
    conn = http.client.HTTPSConnection(HOSTS[provider], timeout=35, context=ssl.create_default_context())
    start = time.monotonic()
    try:
        conn.request("GET", path + ("?" + urlencode(params) if params else ""), headers={"x-api-key":key,"Accept":"application/json"})
        response = conn.getresponse()
        status = response.status
        body = response.read(4_000_001)
        meta = {"http":status,"elapsed_seconds":round(time.monotonic()-start,2)}
        if status != 200:
            return meta, {}
        if len(body)>4_000_000:
            return {**meta,"error":"RESPONSE_TOO_LARGE"}, {}
        data = json.loads(body)
        if not isinstance(data, dict):
            return {**meta,"error":"UNEXPECTED_SCHEMA"}, {}
        return meta,data
    except Exception as exc:
        return {"http":None,"error":type(exc).__name__}, {}
    finally:
        conn.close()

def number(x):
    return x if type(x) in (int,float) and 0 <= x < 10**15 else None

def pick(obj, keys):
    if not isinstance(obj,dict): return None
    for k in keys:
        if k in obj and obj[k] is not None: return obj[k]
    return None

def safe_id(x):
    s=str(x or "")
    return s if re.fullmatch(r"[0-9]{5,30}",s) else None

def public_url(x):
    if not isinstance(x,str):return None
    u=urlsplit(x)
    if u.scheme!="https" or u.hostname not in {"www.facebook.com","facebook.com","m.facebook.com"}:return None
    if u.path=="/profile.php":
        from urllib.parse import parse_qs
        id_=safe_id(parse_qs(u.query).get("id",[""])[0])
        return "https://www.facebook.com/profile.php?id="+id_ if id_ else None
    if not re.fullmatch(r"/[A-Za-z0-9_./%-]{1,400}",u.path):return None
    return "https://www.facebook.com"+u.path

def post_summary(p):
    author=p.get("author") if isinstance(p.get("author"),dict) else {}
    media=pick(p,("media","attachments","images","photos"))
    if isinstance(media,dict):media=[media]
    if not isinstance(media,list):media=[]
    types=[]
    for m in media[:20]:
        if isinstance(m,dict):
            t=pick(m,("type","mediaType"))
            if t in ("image","photo","video","reel","link","Image","Video"):types.append(t.lower())
    return {"id":safe_id(pick(p,("post_id","postId","id"))),"url":public_url(pick(p,("url","postUrl","permalink","link"))),
        "author_id":safe_id(pick(author,("id","profileId"))),
        "author_matches_target":str(author.get("name","")).casefold()==TARGET.casefold() or safe_id(author.get("id"))==PAGE_ID,
        "timestamp":number(pick(p,("created_at","timestamp","creationTime","createdAt"))),
        "text_present":bool(pick(p,("text","message","caption","description"))),
        "reactions":number(pick(p,("reaction_count","reactionsCount","reactionCount","likesCount"))),
        "comments":number(pick(p,("comment_count","commentsCount","commentCount"))),
        "shares":number(pick(p,("share_count","sharesCount","shareCount"))),
        "views":number(pick(p,("view_count","viewsCount","viewCount","playCount"))),
        "media_types":types,"media_count":len(media)}

def extract(data):
    # Read only recognized response containers; never print raw payload, cursors, contact details or captions.
    root=data.get("data") if isinstance(data.get("data"),dict) else data
    profile=root.get("profile") if isinstance(root.get("profile"),dict) else root
    posts=pick(root,("posts","feed"))
    if posts is None: posts=pick(profile,("posts","feed"))
    if isinstance(posts,dict): posts=pick(posts,("items","posts","data","edges"))
    if not isinstance(posts,list): posts=[]
    rows=[post_summary(p.get("node",p)) for p in posts[:10] if isinstance(p,dict) and isinstance(p.get("node",p),dict)]
    counts={k:number(profile.get(k)) for k in ("likesCount","talkingAboutCount","followersCount","followerCount","followers","followingCount") if number(profile.get(k)) is not None}
    name=pick(profile,("name","title","pageName","profileName"))
    ident=safe_id(pick(profile,("id","profileId","pageId")))
    return {"profile_matches_target":(isinstance(name,str) and name.casefold()==TARGET.casefold()) or ident==PAGE_ID,
      "profile_id":ident,"profile_metric_counts":counts,"bio_present":bool(pick(profile,("bio","description","about"))),
      "cover_present":bool(pick(profile,("coverPhoto","cover","coverPhotoUrl"))),
      "photo_tiles_present":bool(pick(profile,("photos","photoTiles"))),
      "posts_count":len(rows),"posts":rows,"pagination_present":bool(root.get("pagination") or data.get("cursor") or data.get("pagination")),
      "field_presence":{k:k in root for k in ("profile","posts","feed","photos","pagination","data")}}

def hasdata():
    meta, usage=get("hasdata","/user/me/usage")
    u=usage.get("data") if isinstance(usage.get("data"),dict) else {}
    total=number(u.get("totalCredits")); available=number(u.get("availableCredits"))
    r={"preflight":meta,"total_credits":total,"available_before":available,"free_quota_gate":False}
    if meta.get("http")!=200 or usage.get("status")!="ok" or total!=1000 or available is None or available<10 or available>1000:
        r["status"]="HOLD_BALANCE_OR_FREE_PLAN_UNVERIFIED";return r
    r["free_quota_gate"]=True
    m,d=get("hasdata","/scrape/facebook/profile",{"handle":PAGE_ID})
    r["request"]=m;r["status"]="RESPONSE_RECEIVED" if m.get("http")==200 else "HOLD_REQUEST_FAILED"
    if m.get("http")==200:r["coverage"]=extract(d)
    m2,d2=get("hasdata","/user/me/usage")
    u2=d2.get("data") if isinstance(d2.get("data"),dict) else {}
    after=number(u2.get("availableCredits"));r["available_after"]=after;r["balance_delta"]=available-after if after is not None else None;r["postflight"]=m2
    return r

def lurkapi():
    meta,d=get("lurkapi","/v1/account/credit-balance")
    bal=number(d.get("credits_remaining"))
    r={"preflight":meta,"available_before":bal,"daily_top_up":number(d.get("daily_top_up")),"free_quota_gate":False}
    if meta.get("http")!=200 or d.get("success") is not True or number(d.get("credits_charged"))!=0 or bal is None or not 1<=bal<=100:
        r["status"]="HOLD_BALANCE_OR_FREE_PLAN_UNVERIFIED";return r
    r["free_quota_gate"]=True
    m,d=get("lurkapi","/v1/facebook/profile/posts",{"pageId":PAGE_ID,"max_credits":1})
    r["request"]=m;r["status"]="RESPONSE_RECEIVED" if m.get("http")==200 and d.get("success") is True else "HOLD_REQUEST_FAILED"
    r["available_after"]=number(d.get("credits_remaining"));r["credits_charged"]=number(d.get("credits_charged"))
    if r["status"]=="RESPONSE_RECEIVED":r["coverage"]=extract(d)
    return r

report={"target":TARGET,"page_id":PAGE_ID,"observed_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"max_data_requests_per_provider":1,"purchases":0,"hasdata":hasdata(),"lurkapi":lurkapi()}
print("PROVIDER_PILOT_REPORT="+json.dumps(report,ensure_ascii=True))
