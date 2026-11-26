"""Reproduce the reviewed cover from the exact archival video; update the existing draft only if the reviewed JPEG SHA matches."""
import os, hashlib
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import requests
from urllib.parse import urlparse
W,H=1080,1920
VIDEO_SHA="32ad6d7139b16702a83458e4cc1a94f2092d00f1ccec72d67626257356572137"
COVER_SHA="ab0c7fc216548da780130031fe10100cc51e0d90ce0005ad36e30fa82a9bce9e"
POST="6b087d913eb1fde53b4bb984"
ACCOUNT="6b07d305a87a2348c79997b8"
def sha(b): return hashlib.sha256(b).hexdigest()
def need(x,reason):
    if not x: raise ValueError(reason)
def api(method,path,body=None):
    r=requests.request(method,"https://zernio.com/api/v1"+path,headers={"Authorization":"Bearer "+os.environ["ZERNIO_API_KEY"]},json=body,timeout=60,allow_redirects=False)
    need(r.ok,"API_HTTP_"+str(r.status_code));return r.json()
def media(url,expected):
    u=urlparse(url);need(u.scheme=="https" and u.hostname=="media.zernio.com" and not u.username and not u.password,"MEDIA_HOST")
    r=requests.get(url,timeout=90,allow_redirects=False);need(r.status_code==200 and sha(r.content)==expected,"MEDIA_SHA");return r.content
def read():
    q=api("GET","/posts/"+POST);p=q.get("post") or q
    need(p.get("status")=="draft","NOT_DRAFT")
    def acct(x):
        a=x.get("accountId");return str(a.get("_id") or a.get("id")) if isinstance(a,dict) else str(a)
    need(len(p.get("platforms",[]))==1 and p["platforms"][0].get("platform")=="facebook" and acct(p["platforms"][0])==ACCOUNT,"TARGET")
    need("The Titan's Goblet (1833)" in p.get("content",""),"WRONG_POST")
    m=p.get("mediaItems",[]);need(len(m)==1 and m[0].get("type")=="video","VIDEO_COUNT");return m[0]
def run():
    dest=Path("stage/cover.jpg")
    b=dest.read_bytes()
    need(len(b)==693390 and sha(b)==COVER_SHA,"REVIEWED_ARTIFACT_HASH")
    with Image.open(dest) as im: need(im.format=="JPEG" and im.size==(1080,1920),"COVER_FORMAT")
    m=read();media(m["url"],VIDEO_SHA)
    if m.get("thumbnail"):
        try:media(m["thumbnail"],COVER_SHA);return
        except ValueError:pass
    q=api("POST","/media/presign",{"filename":"01_TITANS_GOBLET_COVER_V2.jpg","contentType":"image/jpeg","size":len(b)})
    u=urlparse(q["uploadUrl"]);need(u.scheme=="https" and (u.hostname or "").endswith(".r2.cloudflarestorage.com"),"UPLOAD_HOST")
    r=requests.put(q["uploadUrl"],data=b,headers={"Content-Type":"image/jpeg"},timeout=120,allow_redirects=False);need(200<=r.status_code<300,"UPLOAD_HTTP")
    media(q["publicUrl"],COVER_SHA)
    # Update same ID, never create or schedule.
    api("PUT","/posts/"+POST,{"mediaItems":[{"type":"video","url":m["url"],"thumbnail":q["publicUrl"]}],"isDraft":True,"publishNow":False})
    n=read();media(n["url"],VIDEO_SHA);media(n["thumbnail"],COVER_SHA)
if __name__=="__main__":
    try:run();print("V2_DRAFT_READBACK_PASS")
    except ValueError as e:
        print("HOLD",str(e));raise SystemExit(1)
    except Exception as e:
        print("HOLD",type(e).__name__);raise SystemExit(1)
