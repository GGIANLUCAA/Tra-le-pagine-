"""Single owner-authorized Facebook-only Reel. Never retries writes or publishes immediately."""
import json, os, re, subprocess, time, hashlib
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
from urllib.parse import urlparse
import requests
from PIL import Image, ImageDraw, ImageFont

PAGE = "1510949542095441"
TITLE = "Canal in Autumn (Gisors) — Henri Le Sidaner"
WHEN = datetime(2026,11,25,20,45,tzinfo=ZoneInfo("Europe/Rome"))
DESC = """Un angolo di Francia dipinto più di cento anni fa.

Niente personaggi, nessuna grande scena. Solo un canale, gli alberi e quei colori autunnali che rendono tutto così suggestivo.

Uno di quei quadri che starei a guardare per ore.

🎨 Canal in Autumn (Gisors), 1913 — Henri Le Sidaner | Cleveland Museum of Art
Riproduzione CC0: https://www.clevelandart.org/art/2011.73
Musica: “Calmant” di Kevin MacLeod (incompetech.com), https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1100859 — CC BY 4.0 https://creativecommons.org/licenses/by/4.0/ (estratto, volume e dissolvenze).

#ArtVision #HenriLeSidaner #LandscapePainting #AutumnArt #FrenchArt #PostImpressionism #ArtHistory #ArtLovers #ArtReels #FineArt #Arte #Paesaggi #Autunno #Pittura"""
stage=Path("stage")
receipt={"page_id":PAGE,"title":TITLE,"requested_time":WHEN.isoformat(),"state":"PREFLIGHT","video_id":None,"cover":"NOT_SET","schedule_verified":False}
def save(state=None):
    if state: receipt["state"]=state
    (stage/"receipt.json").write_text(json.dumps(receipt,ensure_ascii=False,indent=2))
    print("STATE:",receipt["state"],flush=True)
def stop(reason):
    receipt["blocker"]=reason
    save()
    raise SystemExit(1)
save()
# Owner prepublication audit: one existing Meta post requires reconciliation.
# This fixed batch must never send a second upload or finish request.
stop("HOLD: existing Facebook post 1619070130021724; reconcile visibility, playback and schedule before any further writes")
version=os.environ.get("META_GRAPH_API_VERSION","")
user=os.environ.get("META_USER_ACCESS_TOKEN2","")
if os.environ.get("META_PAGE_ID")!=PAGE or not re.fullmatch(r"v\d+\.\d+",version) or not user:
    stop("Missing approved Page or token configuration")
if WHEN.timestamp()-time.time()<600: stop("Requested date or time no longer schedulable; no write")
video=stage/"reel.mp4"
if hashlib.sha256(video.read_bytes()).hexdigest()!="e6d16084df5fbc8e0a02baf3a0bd5980b34e1e66e604fe487acb21bcd95a8555":
    stop("Incorrect video bytes")
# Recreate the approved full-bleed cover layout from the same authentic frame.
subprocess.run(["ffmpeg","-y","-v","error","-ss","12","-i",str(video),"-frames:v","1",str(stage/"coverframe.jpg")],check=True)
im=Image.open(stage/"coverframe.jpg").convert("RGB").resize((1080,1920))
draw=ImageDraw.Draw(im)
fontpath="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
def chip(txt,y,size,fg,bg,padx=28,pady=12):
    font=ImageFont.truetype(fontpath,size)
    b=draw.textbbox((0,0),txt,font=font)
    w,h=b[2]-b[0],b[3]-b[1]
    x=(1080-w)//2
    draw.rounded_rectangle((x-padx,y-pady,x+w+padx,y+h+pady),radius=9,fill=bg)
    draw.text((x,y-b[1]),txt,font=font,fill=fg)
chip("CANAL IN AUTUMN",285,64,"#ffffff","#141415",30,14)
chip("Henri Le Sidaner",390,43,"#181818","#f5f0e3",23,9)
chip("1913",451,34,"#181818","#f5f0e3",16,8)
im.save(stage/"cover.jpg",quality=94)
base=f"https://graph.facebook.com/{version}/"
def graph(method,path,token,**kwargs):
    try:
        r=requests.request(method,base+path,headers={"Authorization":"Bearer "+token},timeout=50,allow_redirects=False,**kwargs)
        j=r.json()
        if r.status_code!=200 or not isinstance(j,dict) or "error" in j:
            e=j.get("error",{}) if isinstance(j,dict) else {}
            print("API_ERROR",path, r.status_code, e.get("code"), e.get("error_subcode"),flush=True)
            return None
        return j
    except (requests.RequestException,ValueError):
        print("API_TRANSPORT_ERROR",path,flush=True)
        return None
a=graph("GET","me/accounts",user,params={"fields":"id,access_token,tasks","limit":100})
matches=[x for x in (a or {}).get("data",[]) if str(x.get("id"))==PAGE]
if len(matches)!=1 or not matches[0].get("access_token"): stop("Page token not obtained")
token=matches[0]["access_token"]
print("::add-mask::"+token,flush=True)
me=graph("GET","me",token,params={"fields":"id"})
if str((me or {}).get("id"))!=PAGE: stop("Page identity mismatch")
# Read both visible and future posts before starting. Do not follow arbitrary URLs.
for edge in ("published_posts","scheduled_posts"):
    cursor=None
    for n in range(10):
        params={"fields":"id,message","limit":100}
        if cursor: params["after"]=cursor
        data=graph("GET",PAGE+"/"+edge,token,params=params)
        if not data or not isinstance(data.get("data"),list): stop("Duplicate check unavailable: "+edge)
        for p in data["data"]:
            msg=str(p.get("message","")).casefold()
            if "le sidaner" in msg and ("canal" in msg or "gisors" in msg): stop("Existing matching post; no duplicate")
        if not data.get("paging",{}).get("next"): break
        cursor=data.get("paging",{}).get("cursors",{}).get("after")
        if not cursor: stop("Incomplete duplicate scan")
    else: stop("Duplicate scan exceeds limit")
receipt["duplicate_check"]="PASS"
save("START_REQUEST")
a=graph("POST",PAGE+"/video_reels",token,data={"upload_phase":"start"})
if not a: stop("Start failed or uncertain; do not retry")
vid=str(a.get("video_id",""))
url=str(a.get("upload_url",""))
if not vid.isdecimal() or urlparse(url).scheme!="https" or urlparse(url).hostname!="rupload.facebook.com":
    stop("Unverified upload target")
receipt["video_id"]=vid
save("UPLOAD_SESSION_CREATED")
try:
    with video.open("rb") as f:
        r=requests.post(url,headers={"Authorization":"OAuth "+token,"offset":"0","file_size":str(video.stat().st_size),"Content-Type":"application/octet-stream"},data=f,timeout=180,allow_redirects=False)
    j=r.json()
except (requests.RequestException,ValueError):
    stop("Upload result uncertain; do not retry")
if r.status_code!=200 or not j.get("success"):
    receipt["upload_http"]=r.status_code
    stop("Upload not accepted")
save("MP4_UPLOAD_ACCEPTED")
# Wait for processing if available, without retrying any write.
for _ in range(18):
    stat=graph("GET",vid,token,params={"fields":"status"})
    if stat:
        s=stat.get("status",{})
        if isinstance(s,dict):
            receipt["video_status"]=str(s.get("video_status",""))
            proc=s.get("processing_phase",{})
            if receipt["video_status"]=="error" or proc.get("status")=="error": stop("Meta video processing error")
            if receipt["video_status"]=="ready" or proc.get("status")=="complete": break
    time.sleep(5)
# Facebook's Reel endpoint has no cover field; try the video thumbnail edge.
with (stage/"cover.jpg").open("rb") as f:
    cover=graph("POST",vid+"/thumbnails",token,data={"is_preferred":"true"},files={"source":("cover.jpg",f,"image/jpeg")})
if cover and (cover.get("success") or cover.get("id")):
    thumbs=graph("GET",vid+"/thumbnails",token,params={"fields":"id,is_preferred,width,height","limit":100})
    if thumbs and any(t.get("is_preferred") and (not cover.get("id") or str(t.get("id"))==str(cover.get("id"))) for t in thumbs.get("data",[])):
        receipt["cover"]="PREFERRED_CONFIRMED"
    else: receipt["cover"]="WRITE_ACCEPTED_NOT_VERIFIED"
else: receipt["cover"]="API_UNSUPPORTED_OR_REJECTED"
# A missing verified cover becomes a draft, never a public post.
state="SCHEDULED" if receipt["cover"]=="PREFERRED_CONFIRMED" and WHEN.timestamp()-time.time()>=600 else "DRAFT"
receipt["requested_meta_state"]=state
save("FINISH_REQUEST_"+state)
params={"upload_phase":"finish","video_id":vid,"video_state":state,"description":DESC,"title":TITLE}
if state=="SCHEDULED": params["scheduled_publish_time"]=str(int(WHEN.timestamp()))
finish=graph("POST",PAGE+"/video_reels",token,data=params)
if not finish or not finish.get("success"):
    stop("Finish not confirmed; inspect video ID in Meta before any retry")
save("META_"+state+"_ACCEPTED")
if state=="DRAFT": stop("Cover could not be verified before scheduling; draft retained")
for _ in range(6):
    read=graph("GET",vid,token,params={"fields":"id,scheduled_publish_time,published"})
    if read:
        try:
            if int(read.get("scheduled_publish_time",0))==int(WHEN.timestamp()) and read.get("published") is False:
                receipt["schedule_verified"]=True
                save("SCHEDULE_CONFIRMED")
                break
        except (ValueError,TypeError): pass
    listing=graph("GET",PAGE+"/scheduled_posts",token,params={"fields":"id,message,scheduled_publish_time","limit":100})
    for p in (listing or {}).get("data",[]):
        if "Le Sidaner" in str(p.get("message","")):
            try: ts=int(p.get("scheduled_publish_time",0))
            except (ValueError,TypeError): ts=0
            if ts==int(WHEN.timestamp()):
                receipt["post_id"]=str(p.get("id"))
                receipt["schedule_verified"]=True
                save("SCHEDULE_CONFIRMED")
                break
    if receipt["schedule_verified"]: break
    time.sleep(5)
if not receipt["schedule_verified"]: stop("Meta accepted scheduling but independent time readback not confirmed")
