"""Reproduce the reviewed cover from the exact archival video; update the existing draft only if the reviewed JPEG SHA matches."""
import os, hashlib, subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import requests
from urllib.parse import urlparse
W,H=1080,1920
VIDEO_SHA="32ad6d7139b16702a83458e4cc1a94f2092d00f1ccec72d67626257356572137"
COVER_SHA="d9fd41ebfc185efee222ce557d5e39d9ed98ed59216addfb4704ca39672b8864"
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
    v=Path("stage/01_TITANS_GOBLET_ARTVISION_REEL.mp4")
    need(sha(v.read_bytes())==VIDEO_SHA,"ARCHIVE_VIDEO_SHA")
    subprocess.run(["ffmpeg","-v","error","-ss","14","-i",str(v),"-frames:v","1","-q:v","2","-y","stage/frame.jpg"],check=True)
    serif=Path(os.environ["SERIF_PATH"]);sans=Path(os.environ["SANS_PATH"])
    def font(p,n):return ImageFont.truetype(str(p),n)
    def center(d,t,f,y,c,stroke=0):d.text((W/2,y),t,font=f,anchor="mt",fill=c,stroke_width=stroke,stroke_fill=(25,22,17,150))
    im=Image.open("stage/frame.jpg").convert("RGB").resize((W,H),Image.Resampling.LANCZOS).convert("RGBA")
    shade=Image.new("RGBA",(W,H));d=ImageDraw.Draw(shade)
    for y in range(H):
        a=round(152*max(0,min(1,(y-1030)/480))*(1 if y<1730 else max(.62,1-(y-1730)/600)))
        d.line((0,y,W,y),fill=(14,12,10,a))
    im=Image.alpha_composite(im,shade);d=ImageDraw.Draw(im);lines=["THE TITAN’S","GOBLET"];size=122
    while max(d.textlength(s,font=font(serif,size)) for s in lines)>W*.76:size-=1
    f=font(serif,size);h=round(size*1.04);top=1305
    for i,s in enumerate(lines):center(d,s,f,top+i*h,(255,248,232),1)
    y=top+len(lines)*h+30
    d.line((W/2-55,y,W/2+55,y),fill=(208,178,116),width=2)
    center(d,"THOMAS COLE",font(sans,43),y+33,(242,224,184))
    center(d,"1833",font(sans,34),y+93,(251,245,232))
    dest=Path("stage/cover.jpg");im.convert("RGB").save(dest,quality=95,subsampling=0,optimize=True)
    b=dest.read_bytes()
    print("COVER_RECREATED_SHA256",sha(b),flush=True)
    need(sha(b)==COVER_SHA,"V2_EXACT_HASH_MISMATCH")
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
