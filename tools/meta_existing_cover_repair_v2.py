"""Repair only the known Le Sidaner video; never create or reschedule posts."""
import hashlib, io, json, os, re, sys, time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse
from zoneinfo import ZoneInfo
import requests
from PIL import Image, ImageChops, ImageStat, ImageOps

PAGE="1510949542095441"
POST="1619070130021724"
SHA="4fa8a9eb2efa3ccf6f767c06f642ddb41ebd7f4a97f0f744550b9e1c0007dc1b"
CF_ACCOUNT="f2d42f60b79600cec7a84a2238ddc509"
CF_KEY="facebook-staging/20261125/03_Le_Sidaner_cover.jpg"
stage=Path("stage")
stage.mkdir(exist_ok=True)
out={"page":PAGE,"post_id":POST,"state":"START","cover_sha256":SHA,"new_upload":False,"schedule_changed":False}
def save(state):
    out["state"]=state
    (stage/"cover_repair_receipt.json").write_text(json.dumps(out,ensure_ascii=False,indent=2))
    print("COVER_REPAIR_STATE:",state,flush=True)
def fail(state):
    save(state)
    sys.exit(1)
save("PREFLIGHT")
v=os.environ.get("META_GRAPH_API_VERSION","")
u=os.environ.get("META_USER_ACCESS_TOKEN2","")
if os.environ.get("META_PAGE_ID")!=PAGE or not re.fullmatch(r"v\d+\.\d+",v) or not u:
    fail("MISSING_META_CONFIG")
base=f"https://graph.facebook.com/{v}/"
def graph(method,path,token,**kw):
    try:
        r=requests.request(method,base+path,headers={"Authorization":"Bearer "+token},timeout=35,allow_redirects=False,**kw)
        j=r.json()
        if r.status_code!=200 or "error" in j:
            e=j.get("error",{})
            print("GRAPH_ERROR",path,r.status_code,e.get("code"),e.get("error_subcode"),flush=True)
            return {}
        return j
    except (requests.RequestException,ValueError):
        print("GRAPH_REQUEST_FAILED",path,flush=True)
        return {}
a=graph("GET","me/accounts",u,params={"fields":"id,access_token","limit":100})
matches=[x for x in a.get("data",[]) if str(x.get("id"))==PAGE]
if len(matches)!=1 or not matches[0].get("access_token"): fail("PAGE_TOKEN_NOT_FOUND")
p=matches[0]["access_token"]
print("::add-mask::"+p,flush=True)
if str(graph("GET","me",p,params={"fields":"id"}).get("id"))!=PAGE: fail("PAGE_MISMATCH")
# Trust the prior upload receipt, not an ID guessed from a browser.
try:
    prior=json.loads((stage/"prior"/"receipt.json").read_text())
    vid=str(prior["video_id"])
except (OSError,ValueError,KeyError):
    fail("PRIOR_RECEIPT_UNAVAILABLE")
if not vid.isdecimal() or str(prior.get("page_id"))!=PAGE or "Le Sidaner" not in str(prior.get("title")):
    fail("PRIOR_RECEIPT_MISMATCH")
out["video_id"]=vid
post=graph("GET",PAGE+"_"+POST,p,params={"fields":"id,message,is_published,scheduled_publish_time,attachments{target,media_type,type}"})
if not post:
    post=graph("GET",POST,p,params={"fields":"id,message,is_published,scheduled_publish_time,attachments{target,media_type,type}"})
if post:
    out["post_is_published"]=post.get("is_published")
    ts=post.get("scheduled_publish_time")
    if ts is not None:
        try:
            out["schedule_rome"]=datetime.fromtimestamp(float(ts),timezone.utc).astimezone(ZoneInfo("Europe/Rome")).isoformat()
        except (ValueError,TypeError,OverflowError): pass
    out["attachment_types"]=[x.get("type") for x in post.get("attachments",{}).get("data",[])]
meta=graph("GET",vid,p,params={"fields":"id,title,description,status"})
if not meta or str(meta.get("id"))!=vid: fail("VIDEO_ID_NOT_VERIFIED")
if "le sidaner" not in (str(meta.get("title",""))+" "+str(meta.get("description",""))).lower():
    fail("VIDEO_TITLE_NOT_VERIFIED")
s=meta.get("status",{})
out["video_status"]=s.get("video_status")
out["processing_status"]=s.get("processing_phase",{}).get("status")
save("META_READBACK")
if s.get("video_status")!="ready": fail("VIDEO_NOT_READY_NO_COVER_WRITE")
cf=os.environ.get("CLOUDFLARE_API_TOKEN","")
if not cf: fail("MISSING_CLOUDFLARE_API_TOKEN")
try:
    response=requests.get(f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT}/r2/buckets/artvision-studio-private/objects/{CF_KEY}",headers={"Authorization":"Bearer "+cf},timeout=45,allow_redirects=False)
    if response.status_code!=200:
        out["r2_http"]=response.status_code
        fail("R2_READ_FAILED")
    jpg=response.content
except requests.RequestException:
    fail("R2_TRANSPORT_FAILED")
if hashlib.sha256(jpg).hexdigest()!=SHA: fail("EXACT_JPG_SHA_MISMATCH")
try:
    im=Image.open(io.BytesIO(jpg)); im.verify()
    original=Image.open(io.BytesIO(jpg)).convert("RGB")
    if original.size!=(1080,1920): fail("COVER_DIMENSION_MISMATCH")
except (OSError,ValueError):
    fail("INVALID_JPG")
out["private_transfer"]="SHA256_PASS"
def preferred():
    j=graph("GET",vid+"/thumbnails",p,params={"fields":"id,is_preferred,width,height,uri","limit":100})
    if "data" not in j: return None
    return [x for x in j["data"] if x.get("is_preferred")]
def compare(rows):
    if rows is None or len(rows)!=1: return None
    uri=rows[0].get("uri","")
    host=urlparse(uri).hostname or ""
    if urlparse(uri).scheme!="https" or not any(host==d or host.endswith("."+d) for d in ("fbcdn.net","fbsbx.com","facebook.com")): return None
    try:
        r=requests.get(uri,timeout=20,allow_redirects=False)
        if r.status_code!=200 or len(r.content)>10000000: return None
        remote=Image.open(io.BytesIO(r.content)).convert("RGB")
        if abs(remote.width/remote.height-9/16)>.08: return None
        x=ImageOps.fit(original,(108,192)); y=ImageOps.fit(remote,(108,192))
        score=round(sum(ImageStat.Stat(ImageChops.difference(x,y)).mean)/3,2)
        return score
    except (requests.RequestException,OSError,ValueError): return None
old=preferred()
if old is None: fail("CANNOT_READ_THUMBNAILS")
out["before_image_mae"]=compare(old)
if out["before_image_mae"] is not None and out["before_image_mae"]<=8:
    save("ALREADY_EXACT_VISUAL_MATCH"); sys.exit(0)
save("EXACT_JPG_WRITE_REQUEST")
r=graph("POST",vid+"/thumbnails",p,data={"is_preferred":"true"},files={"source":("03_Le_Sidaner_cover.jpg",jpg,"image/jpeg")})
if not (r.get("id") or r.get("success")): fail("COVER_WRITE_NOT_CONFIRMED_NO_RETRY")
out["thumbnail_return_id"]=str(r.get("id",""))
save("COVER_WRITE_ACCEPTED")
for _ in range(4):
    rows=preferred()
    out["after_image_mae"]=compare(rows)
    if out["after_image_mae"] is not None and out["after_image_mae"]<=8:
        save("PREFERRED_COVER_VISUAL_MATCH")
        sys.exit(0)
    time.sleep(5)
fail("PREFERRED_COVER_RENDER_NOT_VERIFIED_NO_RETRY")
