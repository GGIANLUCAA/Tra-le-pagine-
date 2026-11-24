#!/usr/bin/env python3
"""One-off private new Cinema Standard, no TTS/paid API/publishing."""
import json,hashlib,io,os,subprocess,zipfile,datetime
from pathlib import Path
import requests
from PIL import Image, ImageDraw, ImageFont, ImageOps
P=Path("output/artvision_field_first_born_cinema_v1");P.mkdir(parents=True,exist_ok=True)
TITLE="The Death of the First Born"; ARTIST="Erastus Salisbury Field"
API="https://collectionapi.metmuseum.org/public/collection/v1/objects/10878"
MUSEUM="https://www.metmuseum.org/art/collection/search/10878"
MUSIC="https://incompetech.com/music/royalty-free/mp3-royaltyfree/Myst%20on%20the%20Moor.mp3"
MUSIC_SHA="7f99264bf77e3746f7d63c99e63db77e06aac0a47b37b7a0f053df84e2bb8ac7"
UA={"User-Agent":"ArtVisionMuseumSources/1.0 (private source verification; GGIANLUCAA/Tra-le-pagine-)"}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(a):return subprocess.check_output(a,stderr=subprocess.STDOUT)
def get(u):r=requests.get(u,headers=UA,timeout=35);r.raise_for_status();return r
def write(n,x): (P/n).write_text(json.dumps(x,ensure_ascii=False,indent=2)+"\n")
# Require exact record and open access; try official primary and exact IIIF as two paths.
# Recovery attempt 2: museum object page independently confirms accession when API omits fields.
source=P/"original.jpg"; errors=[]; record={}
try:
    record=get(API).json()
    if record.get("objectID") not in (None,10878):
        raise ValueError("Unexpected object ID")
    if record.get("objectNumber") not in (None,"66.242.24"):
        raise ValueError("Unexpected accession")
except Exception as e:
    errors.append({"stage":"api_metadata","error":str(e)[:300]})
    record={}
api_ok=(record.get("objectID")==10878 and record.get("objectNumber")=="66.242.24" and record.get("isPublicDomain") is True and record.get("artistDisplayName")==ARTIST and record.get("title")==TITLE)
official_image="https://collectionapi.metmuseum.org/api/collection/v1/iiif/10878/13937/main-image"
if not api_ok:
    try:
        page=get(MUSEUM).text
        assert all(x.lower() in page.lower() for x in (TITLE,ARTIST,"66.242.24","public domain","10878/13937/main-image")), "Official record metadata incomplete"
    except Exception as e:
        errors.append({"stage":"official_record","error":str(e)[:300]})
        write("BLOCKED_SOURCE.json",errors)
        raise RuntimeError("No independently confirmed museum record") from e
    print("MET_OFFICIAL_OBJECT_PAGE_VERIFIED_API_INCOMPLETE",flush=True)
# Museum-hosted full image and independently hosted CC0 Met donation (same accession).
# Do not lower original 2500 x 1800 gate if available file is smaller.
commons_page="https://commons.wikimedia.org/wiki/File:The_Death_of_the_First_Born_MET_APS1945.jpg"
commons_image="https://commons.wikimedia.org/wiki/Special:Redirect/file/The_Death_of_the_First_Born_MET_APS1945.jpg"
candidates=[record.get("primaryImage") if api_ok and record.get("primaryImage") else official_image,commons_image]
for u in candidates:
    try:
        b=get(u).content
        if u==commons_image:
            assert hashlib.sha1(b).hexdigest()=="55ecb592815f7c12f3cf6298c290ad5a809b6984","Met donation bytes mismatch"
        with Image.open(io.BytesIO(b)) as test:
            test.verify()
        with Image.open(io.BytesIO(b)) as test:
            assert test.width>=2500 and test.height>=1800 and len(b)>150000, f"Source too small: {test.size}"
        source.write_bytes(b);break
    except Exception as e:
        errors.append({"url":u,"error":str(e)[:300]})
else:
    write("BLOCKED_SOURCE.json",errors);raise RuntimeError("Source resolution/download gate failed; no further automatic retry")
im=Image.open(source).convert("RGB")
proof={"museum":"Metropolitan Museum of Art","object_id":10878,"accession":"66.242.24","museum_url":MUSEUM,"api":API,"image_url":u,"license":"Met Open Access CC0","pixels":list(im.size),"bytes":source.stat().st_size,"sha256":sha(source),"failed_attempts":errors}
write("SOURCE_PROOF.json",proof)
music=P/"music.mp3";music.write_bytes(get(MUSIC).content)
assert sha(music)==MUSIC_SHA,"Recording differs from previously verified V330 recording"
music_info={"title":"Myst on the Moor","artist":"Kevin MacLeod","url":MUSIC,"license":"CC BY 4.0","license_url":"https://creativecommons.org/licenses/by/4.0/","sha256":sha(music),"bytes":music.stat().st_size,"adaptation":"excerpt, fades, volume"}
write("MUSIC_PROOF.json",music_info)
W,H,FPS=1080,1920,24
# Human-directed composition: establish architectural hall, then narrative gestures, restore whole.
# Shot center and relative width of the source image. All source pixels are from the museum original.
shots=[
 ("entire opening",5.0,None),
 ("vanishing point and lamps",4.5,(.50,.30,.46)),
 ("left colonnade",3.8,(.22,.38,.43)),
 ("left mourners",4.4,(.20,.71,.46)),
 ("child and women",4.6,(.27,.77,.43)),
 ("central group",5.0,(.49,.72,.46)),
 ("central foreground",4.3,(.49,.84,.42)),
 ("right group and throne",4.7,(.80,.70,.46)),
 ("right foreground",4.0,(.85,.82,.42)),
 ("architecture and crowd",4.5,(.58,.55,.65)),
 ("entire closing",6.0,None)]
dur=sum(x[1] for x in shots)
fontpath="/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
def canvas(pic,full=False):
    bg=Image.new("RGB",(W,H),(15,14,13))
    image=ImageOps.contain(pic,(1010,1060 if full else 1650),Image.Resampling.LANCZOS)
    y=220+(1060-image.height)//2 if full else (H-image.height)//2
    if full:y=160+(810-image.height)//2 if image.height<=810 else 140
    bg.paste(image,((W-image.width)//2,y))
    return bg
def title_overlay():
    over=Image.new("RGBA",(W,H));d=ImageDraw.Draw(over)
    boxes=[]
    for txt,y,maxsize,col in [("THE DEATH OF",1120,68,(235,225,201,255)),("THE FIRST BORN",1202,68,(235,225,201,255)),("ERASTUS SALISBURY FIELD",1348,38,(193,164,104,255))]:
        f=ImageFont.truetype(fontpath,maxsize)
        while d.textbbox((0,0),txt,font=f,stroke_width=1)[2]>805:f=ImageFont.truetype(fontpath,f.size-1)
        bb=d.textbbox((0,0),txt,font=f,stroke_width=1); x=(W-(bb[2]-bb[0]))//2-bb[0]
        d.text((x,y),txt,font=f,fill=col,stroke_width=1,stroke_fill=(12,12,12,255))
        b=d.textbbox((x,y),txt,font=f,stroke_width=1);assert b[0]>=130 and b[2]<=950 and b[1]>=1056 and b[3]<=1468;boxes.append(b)
    d.line((200,1313,880,1313),fill=(170,140,83,255),width=2)
    return over,boxes
over,boxes=title_overlay()
overlay=P/"title_overlay.png";over.save(overlay)
cover=Image.alpha_composite(canvas(im,True).convert("RGBA"),over).convert("RGB")
cover.save(P/"COVER_9x16.jpg",quality=95)
cover45=Image.new("RGB",(1080,1350),(15,14,13)); a=ImageOps.contain(im,(960,740),Image.Resampling.LANCZOS);cover45.paste(a,((1080-a.width)//2,80+(740-a.height)//2))
d=ImageDraw.Draw(cover45)
for t,y,s,c in [("THE DEATH OF",870,66,(235,225,201)),("THE FIRST BORN",950,66,(235,225,201)),("ERASTUS SALISBURY FIELD",1090,37,(193,164,104))]:
    f=ImageFont.truetype(fontpath,s)
    while d.textlength(t,font=f)>810:f=ImageFont.truetype(fontpath,f.size-1)
    d.text((540,y),t,font=f,anchor="mt",fill=c)
cover45.save(P/"COVER_4x5.jpg",quality=95)
segments=[];start=0;story=[]
for i,(label,length,focus) in enumerate(shots):
    if focus is None:frame=canvas(im,True)
    else:
        cx,cy,frac=focus;iw,ih=im.size;cw=round(iw*frac);ch=min(ih,round(cw*1.5))
        x=max(0,min(iw-cw,round(cx*iw-cw/2)));y=max(0,min(ih-ch,round(cy*ih-ch/2)))
        frame=canvas(im.crop((x,y,x+cw,y+ch)))
    still=P/f"shot_{i:02}.png";frame.resize((W*2,H*2),Image.Resampling.LANCZOS).save(still)
    n=round(length*FPS);seg=P/f"seg_{i:02}.mp4"
    # Smooth monotonic eased camera motion. Titles remain fixed in the safe area.
    z=f"1+0.035*(1-cos(PI*on/{max(1,n-1)}))/2" if i%3!=2 else f"1.035-0.035*(1-cos(PI*on/{max(1,n-1)}))/2"
    v=f"zoompan=z='{z}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={n}:s={W}x{H}:fps={FPS}"
    cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(still)]
    if focus is None:
        cmd+=["-i",str(overlay),"-filter_complex",f"[0:v]{v}[v];[v][1:v]overlay=0:0:format=auto,format=yuv420p[out]","-map","[out]"]
    else:cmd+=["-vf",v+",format=yuv420p"]
    cmd+=["-frames:v",str(n),"-an","-c:v","libx264","-preset","fast","-crf","19","-threads","2",str(seg)]
    run(cmd);segments.append(seg);story.append({"shot":i+1,"label":label,"start":start,"end":round(start+length,2),"source_focus":focus});start=round(start+length,2)
    print("SHOT",i+1,label,flush=True)
write("STORYBOARD.json",story)
lst=P/"concat.txt";lst.write_text("".join(f"file '{p.resolve()}'\n" for p in segments))
hd=P/"ARTVISION_FIELD_FIRST_BORN_V1_FULLHD.mp4";mobile=P/"ARTVISION_FIELD_FIRST_BORN_V1_ANDROID.mp4"
run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",str(lst),"-i",str(music),"-map","0:v","-map","1:a","-c:v","copy","-af",f"volume=0.64,afade=t=in:st=0:d=0.7,afade=t=out:st={dur-2.4}:d=2.4","-c:a","aac","-b:a","160k","-t",str(dur),"-movflags","+faststart",str(hd)])
run(["ffmpeg","-v","error","-y","-i",str(hd),"-vf","scale=720:1280","-c:v","libx264","-preset","fast","-crf","21","-c:a","copy","-movflags","+faststart",str(mobile)])
for f,res in [(hd,(1080,1920)),(mobile,(720,1280))]:
    p=json.loads(run(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(f)]))
    v=next(s for s in p["streams"] if s["codec_type"]=="video");a=next(s for s in p["streams"] if s["codec_type"]=="audio")
    assert (v["width"],v["height"])==res and v["codec_name"]=="h264" and a["codec_name"]=="aac"
    assert abs(float(p["format"]["duration"])-dur)<.5
    run(["ffmpeg","-v","error","-xerror","-i",str(f),"-map","0","-f","null","-"])
# Contact sheet from actual rendered frames.
sheet=Image.new("RGB",(216*4,384*3),(25,25,25))
for i,s in enumerate(story):
    f=P/f"QA_AT_{i:02}.jpg"
    run(["ffmpeg","-v","error","-y","-ss",str((s["start"]+s["end"])/2),"-i",str(mobile),"-frames:v","1",str(f)])
    sheet.paste(ImageOps.contain(Image.open(f),(216,384)),((i%4)*216,(i//4)*384))
sheet.save(P/"QA_CONTACT_SHEET.jpg",quality=92)
credit=f"{TITLE} — {ARTIST}, 1865–80. The Metropolitan Museum of Art, 66.242.24. Original photo: {u} (CC0 / Met Open Access). Music: Myst on the Moor — Kevin MacLeod (incompetech.com), CC BY 4.0 https://creativecommons.org/licenses/by/4.0/ (excerpt, fades, level adjusted). Private review only; no automatic publication."
(P/"CREDITS.txt").write_text(credit)
posts={"Facebook":"Un palazzo immenso, un silenzio impossibile da immaginare. Erastus Salisbury Field trasforma il racconto della decima piaga in una scena di dolore collettivo. Quale dettaglio ti colpisce? #ArtVision #StoriaDellArte","Instagram":"Le colonne sembrano non finire mai. Eppure il vero dramma si svolge ai loro piedi. The Death of the First Born, Erastus Salisbury Field. #ArtVision #ArtHistory #HiddenArt","TikTok":"Prima osserva l'architettura. Poi guarda le persone. In questo dipinto americano dell'Ottocento, la prospettiva racconta quanto i personaggi. #ArtTok #ArtVision","YouTube Shorts":"The Death of the First Born — Erastus Salisbury Field (1865–80). Un viaggio nei dettagli dell'opera originale del Metropolitan Museum. #ArtVision #Shorts #ArtHistory"}
write("SOCIAL_4.json",{k:v+"\n\n"+credit for k,v in posts.items()})
qa={"title":TITLE,"artist":ARTIST,"variant":"cinema_standard","version":"V1","duration":dur,"shots":len(story),"status":"TECH_QA_PASS_ART_REVIEW_PENDING_PRIVATE_ONLY","source":proof,"music":music_info,"title_boxes":boxes,"full_decode":"PASS","android_device":"NOT_TESTED","artistic_review":"PENDING","paid_api_calls":0,"published":False,"files":{f.name:{"sha256":sha(f),"bytes":f.stat().st_size} for f in (hd,mobile,P/"COVER_9x16.jpg",P/"COVER_4x5.jpg")},"github_run_id":os.getenv("GITHUB_RUN_ID"),"completed_utc":datetime.datetime.now(datetime.timezone.utc).isoformat()}
write("QA.json",qa)
members=[mobile,P/"COVER_9x16.jpg",P/"COVER_4x5.jpg",P/"SOCIAL_4.json",P/"CREDITS.txt",P/"QA.json",P/"STORYBOARD.json",P/"QA_CONTACT_SHEET.jpg",P/"SOURCE_PROOF.json",P/"MUSIC_PROOF.json"]
z=P/"ARTVISION_FIELD_FIRST_BORN_V1_ANDROID.zip"
with zipfile.ZipFile(z,"w",zipfile.ZIP_DEFLATED,compresslevel=3) as f:
    for p in members:f.write(p,p.name)
with zipfile.ZipFile(z) as f:assert f.testzip() is None and hashlib.sha256(f.read(mobile.name)).hexdigest()==sha(mobile)
qa["zip_crc"]="PASS";qa["zip_sha256"]=sha(z);write("QA.json",qa)
write("CHECKPOINT.json",qa)
print("REAL_NEW_MP4_TECH_PASS",json.dumps(qa),flush=True)
