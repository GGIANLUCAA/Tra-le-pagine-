"""Authorized Simberg V218 Zernio draft only, no publish/schedule.
Input files are private and must match the reviewed SHA256.
Never print provider responses, media URLs, secrets, or draft identifiers.
"""
import os, re, hashlib, sys
from pathlib import Path
from urllib.parse import urlparse
import requests

API = "https://zernio.com/api/v1"
ACCOUNT = "6b07d305a87a2348c79997b8"
FILES = (
 ("reel.mp4", "02_Simberg_Facebook.mp4", "video/mp4", 22139644, "571514c40f7a7c67d76634b1cd1ffefa85b7787ab1811ae7dba9084f500a7071"),
 ("cover.jpg", "02_Simberg_cover.jpg", "image/jpeg", 1009717, "15f1b48a363f003105fdc93fa8e7d814592a4e7dafa0034729b8a53177216515")
)
CAPTION = """Tre scheletri che si prendono cura dei fiori. Sicuramente una delle rappresentazioni della morte più particolari che abbia mai visto.

Hugo Simberg dipinse quest’opera nel 1896. La cosa curiosa è che, nonostante il soggetto, il quadro trasmette quasi tranquillità.

A voi che sensazione lascia?

🎨 The Garden of Death (1896) — Hugo Simberg | Ateneum, Helsinki.
Riproduzione in pubblico dominio: https://commons.wikimedia.org/wiki/File:Hugo_Simberg_-_The_Garden_of_Death_-_Google_Art_Project.jpg
Foto ambiente: Daniel Naber, CC BY 4.0, adattata — https://commons.wikimedia.org/wiki/File:Museum_Barberini_Innenraum_leer.jpg ; https://creativecommons.org/licenses/by/4.0/ . Scenografia digitale, non allestimento reale dell’Ateneum. Voce sintetica IA e musica originale sintetizzata.

#HugoSimberg #DarkArt #Simbolismo #StoriaDellArte #ArtVision"""
class Hold(Exception): pass
def require(test, code):
    if not test: raise Hold(code)
def api(method,path,body=None,extra=None):
    key=os.environ.get("ZERNIO_API_KEY")
    require(bool(key),"MISSING_ZERNIO_KEY")
    h={"Authorization":"Bearer "+key,"Accept":"application/json"}
    h.update(extra or {})
    response=requests.request(method,API+path,headers=h,json=body,timeout=60,allow_redirects=False)
    require(response.ok,"ZERNIO_HTTP_"+str(response.status_code))
    return response.json()
def matches(p):
    return bool(re.search(r"hugo simberg|garden of death", " ".join(str(p.get(k,"")) for k in ("content","message","title")), re.I))
def rows(path):
    d=api("GET",path)
    p=d.get("pagination") or {}
    require(isinstance(d.get("posts"),list),"POST_LIST_UNVERIFIED")
    items=d["posts"]
    require(not (p.get("hasMore") or p.get("nextCursor") or p.get("nextPage") or (p.get("totalPages") or 0)>1 or (p.get("total") or 0)>len(items) or (d.get("total") or 0)>len(items)),"POST_LIST_INCOMPLETE")
    return items
def safe_url(url, upload=False):
    u=urlparse(url)
    require(u.scheme=="https" and not u.username and not u.password and not u.port,"MEDIA_URL_INVALID")
    host=u.hostname or ""
    if upload:
        require(host.endswith(".r2.cloudflarestorage.com"),"UPLOAD_HOST_INVALID")
    else:
        require(host=="media.zernio.com","MEDIA_HOST_INVALID")
    return url
def readback(url,size,digest):
    h=hashlib.sha256(); n=0
    with requests.get(safe_url(url),stream=True,timeout=90,allow_redirects=False) as r:
        require(r.status_code==200,"MEDIA_READBACK_HTTP_"+str(r.status_code))
        for b in r.iter_content(1048576):
            n+=len(b); require(n<=size,"MEDIA_READBACK_OVERFLOW"); h.update(b)
    require(n==size and h.hexdigest()==digest,"MEDIA_READBACK_SHA_MISMATCH")
def upload(f):
    local,name,mime,size,digest=f
    path=Path("stage")/local
    require(path.stat().st_size==size and hashlib.sha256(path.read_bytes()).hexdigest()==digest,"LOCAL_HASH_MISMATCH")
    q=api("POST","/media/presign",{"filename":name,"contentType":mime,"size":size})
    u=safe_url(q["uploadUrl"],True); p=safe_url(q["publicUrl"])
    with path.open("rb") as file:
        r=requests.put(u,data=file,headers={"Content-Type":mime},timeout=180,allow_redirects=False)
        require(r.ok and r.status_code<300,"UPLOAD_HTTP_"+str(r.status_code))
    readback(p,size,digest)
    return p
def run():
    h=api("GET","/accounts/"+ACCOUNT+"/health")
    require(h.get("accountId")==ACCOUNT and h.get("platform")=="facebook" and str(h.get("username","")).strip()=="visionevideo" and h.get("status")=="healthy" and h.get("tokenStatus",{}).get("valid") is True and h.get("permissions",{}).get("canPost") is True,"ACCOUNT_OR_PERMISSION")
    require(not any(matches(x) for x in rows("/posts?limit=50&accountId="+ACCOUNT)),"ALREADY_IN_ZERNIO")
    require(not any(matches(x) for x in rows("/accounts/"+ACCOUNT+"/posts?limit=25")),"ALREADY_ON_FACEBOOK")
    print("ZERNIO_DRAFT_PREFLIGHT_PASS",flush=True)
    video,cover=(upload(x) for x in FILES)
    print("ZERNIO_MEDIA_EXACT_SHA256_PASS",flush=True)
    payload={"content":CAPTION,"mediaItems":[{"type":"video","url":video,"thumbnail":cover}],"platforms":[{"platform":"facebook","accountId":ACCOUNT}],"isDraft":True,"publishNow":False,"timezone":"Europe/Rome"}
    require(payload["isDraft"] is True and payload["publishNow"] is False and "scheduledFor" not in payload,"DRAFT_ONLY_GUARD")
    print("DRAFT_POST_REQUEST_NO_RETRY",flush=True)
    q=api("POST","/posts",payload,{"Idempotency-Key":"artvision-simberg-v218-facebook-draft-20261126","X-Request-Id":"f3fd8b0c-86f1-4cf9-bd45-80e5cd312618"})
    post=q.get("post") or q.get("existingPost") or {}
    ident=str(post.get("_id") or post.get("id") or "")
    require(bool(re.fullmatch(r"[a-fA-F0-9]{24}",ident)),"DRAFT_ID_UNVERIFIED")
    read=api("GET","/posts/"+ident)
    post=read.get("post") or read
    require(post.get("status")=="draft","DRAFT_STATUS_UNVERIFIED")
    media=[m for m in post.get("mediaItems",[]) if m.get("type")=="video"]
    require(len(media)==1 and media[0].get("thumbnail"),"DRAFT_COVER_UNVERIFIED")
    readback(media[0]["thumbnail"],FILES[1][3],FILES[1][4])
    print("ZERNIO_DRAFT_EXACT_COVER_CONFIRMED_NO_FACEBOOK_PUBLICATION",flush=True)
if __name__=="__main__":
    try: run()
    except Hold as exc: print("HOLD",str(exc),flush=True);sys.exit(1)
    except Exception as exc: print("HOLD",type(exc).__name__,"RECONCILE_BEFORE_RETRY",flush=True);sys.exit(1)
