#!/usr/bin/env python3
"""V341: unique organic directing for Bruegel's Mad Meg (Dulle Griet), exact restored museum painting.
4K portable and 8K archival alternatives rendered from the ORIGINAL artwork, never upscaled MP4.
"""
from __future__ import annotations
import argparse, hashlib, json, math, subprocess, time, urllib.parse, zipfile
from pathlib import Path
import cv2, numpy as np, requests
from PIL import Image, ImageDraw, ImageFont
arg=argparse.ArgumentParser()
arg.add_argument("--mode",choices=["4k","8k"],required=True)
args=arg.parse_args()
W,H=(2160,3840) if args.mode=="4k" else (4320,7680)
FPS=30
ROOT=Path("output/artvision_owner30_v341_dulle_griet")/args.mode
SOURCE=ROOT/"source";DIST=ROOT/"dist"
for p in (ROOT,SOURCE,DIST):p.mkdir(parents=True,exist_ok=True)
HEADER={"User-Agent":"ArtVisionSourceVerified/1.0 (https://github.com/GGIANLUCAA/Tra-le-pagine-; museum research)"}
# Restoration 2018 (post-restoration blue-green sky), photo Michel Wuyts, public-domain 2D.
FILENAME="Pieter_Brueghel_-_Dulle_Griet_-_Museum_Mayer_van_den_Bergh_-_MMB.0045.tif"
DIG=hashlib.md5(FILENAME.encode("utf8")).hexdigest()
URL=f"https://upload.wikimedia.org/wikipedia/commons/{DIG[0]}/{DIG[:2]}/{FILENAME}"
PAGE="https://commons.wikimedia.org/wiki/File:Pieter_Brueghel_-_Dulle_Griet_-_Museum_Mayer_van_den_Bergh_-_MMB.0045.tif"
# Fallback still exact restoration Wuyts 3840 JPEG with previously audited hash.
FALLBACK=f"https://upload.wikimedia.org/wikipedia/commons/thumb/{DIG[0]}/{DIG[:2]}/{FILENAME}/lossy-page1-3840px-{FILENAME}.jpg"
FALLBACK_SHA="3eef2f5372d42fb5a7da62cfc33fdf1e06f357cdd617c0eace39b2f068ef294b"
FALLBACK_PIXELS=(3840,2814)
MUSIC="https://incompetech.com/music/royalty-free/mp3-royaltyfree/Darkest%20Child.mp3"
MUSIC_REFERENCE="https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1100783"
def get(url,path,minsize):
    last=[]
    for attempt in range(3):
        try:
            res=requests.get(url,timeout=115,headers=HEADER)
            res.raise_for_status()
            if len(res.content)<minsize:raise RuntimeError("Source too small: "+str(len(res.content)))
            path.write_bytes(res.content)
            return {"url":url,"bytes":len(res.content),"sha256":hashlib.sha256(res.content).hexdigest()}
        except Exception as e:
            last.append(str(e)[:130]);time.sleep(attempt+1)
    raise RuntimeError(f"Media {url} unavailable: "+str(last))
painting=SOURCE/"MMB_0045_RESTORED.tif"
photometa=None
try:
    photometa=get(URL,painting,4_000_000)
    cv_bgr=cv2.imread(str(painting),cv2.IMREAD_COLOR)
    if cv_bgr is None or cv_bgr.shape[1]<7000 or cv_bgr.shape[0]<5000:
        raise ValueError("Expected original restoration >7k width not available")
    photometa.update({"resolution":[int(cv_bgr.shape[1]),int(cv_bgr.shape[0])],"source_kind":"MUSEUM_RESTORED_FULL_TIF"})
except Exception as err:
    print("ORIGINAL_TIF_NOT_AVAILABLE",repr(err)[:350],"TRY_SAME_MUSEUM_RESTORATION_THUMB",flush=True)
    painting=SOURCE/"MMB_0045_RESTORED_3840.jpg"
    photometa=get(FALLBACK,painting,1_000_000)
    assert photometa["sha256"]==FALLBACK_SHA,"Different/restyled source! never substitute another artwork."
    cv_bgr=cv2.imread(str(painting),cv2.IMREAD_COLOR)
    assert cv_bgr is not None and tuple(cv_bgr.shape[1::-1])==FALLBACK_PIXELS
    photometa.update({"resolution":list(FALLBACK_PIXELS),"source_kind":"2021_RESTORATION_3840_SHA_LOCKED"})
src=cv_bgr
src_h,src_w=src.shape[:2]
assert src_w>=3800 and src_h>=2800
print("AUTHENTIC_BRUEGEL_SOURCE",json.dumps(photometa),flush=True)
musicfile=SOURCE/"KEVIN_MACLEOD_DARKEST_CHILD.mp3"
m=get(MUSIC,musicfile,1_000_000)
ffprobe=subprocess.run(["ffprobe","-v","error","-show_entries","format=duration:stream=codec_name",
                         "-of","json",str(musicfile)],capture_output=True,text=True,check=True)
aud=json.loads(ffprobe.stdout)
assert float(aud["format"]["duration"])>190
assert any(s["codec_name"]=="mp3" for s in aud["streams"])
print("MUSIC_LICENSED_SOURCE",m["sha256"],"time",aud["format"]["duration"],flush=True)
# "The Darkening Landscape": the restored painting itself has an immense red infernal panorama.
# Contain complete painting at start and apex. No fake fire, animation, colorization, parallax or AI.
fill=max(W/src_w,H/src_h)
fit=min(W/src_w,H/src_h)
whole=fit/fill
# Preserves the color palette, with a soft, DIM background derived from same ORIGINAL during pullback.
bg_crop=cv2.resize(src,(W,H),interpolation=cv2.INTER_LINEAR)
bg=cv2.GaussianBlur(bg_crop,(0,0),max(18,round(W/50)))
bg=np.uint8(np.clip(bg.astype(np.float32)*.45,0,255))
del bg_crop
def smooth(p):
    p=max(0,min(1,p));return p*p*(3-2*p)
def lerp(a,b,p):return tuple(x+(y-x)*p for x,y in zip(a,b))
def frame_at(pos):
    x,y,z=pos
    scale=fill*z
    w=scale*src_w;h=scale*src_h
    dx=(W/2-x*w) if w>=W else (W-w)/2
    dy=(H/2-y*h) if h>=H else (H-h)/2
    if w>=W:dx=max(W-w,min(0,dx))
    if h>=H:dy=max(H-h,min(0,dy))
    M=np.asarray([[scale,0,dx],[0,scale,dy]],dtype=np.float32)
    target=bg.copy()
    return cv2.warpAffine(src,M,(W,H),dst=target,flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_TRANSPARENT)
# Entirely hand-directed itinerary. 11 varied beats; the subject determines changes.
# kind, length, camera start->end, optional subtler dissolve from prior shot, cinematic note
# Whole = exact canvas, no objects inserted. Camera path follows Griet, the gigantic maw,
# armored woman, bridges and grotesque figures, then returns to painting and ends on the protagonist.
PLAN=[
 ("whole",6.6,(.5,.5,whole),(.5,.5,whole),0,"Open on the impossible entire Bruegel world; let the eye explore before text"),
 ("approach",5.1,(.5,.5,whole),(.17,.53,1.09),0,"Approach the giant mouth at left in one continuous movement"),
 ("detail",3.3,(.17,.53,1.09),(.17,.53,1.09),0,"Observe the infernal mouth without any additional movement"),
 ("detail",7.7,(.18,.56,1.07),(.39,.62,1.12),.45,"Follow the eye to Dulle Griet carrying her burden"),
 ("detail",5.4,(.38,.62,1.21),(.41,.64,1.19),0,"Give the central figure time to register and breathe"),
 ("detail",8.6,(.48,.43,1.08),(.76,.36,1.15),.70,"Explore smoky roofs, strange tower and embers: an unhurried diagonal sweep"),
 ("detail",4.1,(.76,.69,1.30),(.76,.69,1.30),.55,"Short human-scaled stillness among monsters and marching women"),
 ("detail",6.4,(.80,.62,1.16),(.54,.71,1.12),.38,"Travel backwards along the line of the women and creatures"),
 ("reveal",5.6,(.54,.71,1.12),(.5,.5,whole),0,"A drawn-out pullback to the full painted nightmare"),
 ("whole",8.3,(.5,.5,whole),(.5,.5,whole),0,"Long full picture, allow recognition of the composition"),
 ("approach",5.8,(.5,.5,whole),(.40,.64,1.13),0,"A measured epilogue returning to the determined protagonist, not a stock finale"),
]
DURATION=sum(x[1] for x in PLAN)
assert abs(DURATION-66.9)<.01,(DURATION,len(PLAN))
assert sum(x[1] for x in PLAN if x[0]=="whole")>=14
N=round(DURATION*FPS)
assert N==2007,N
# Title is less central and less intrusive than previous reels, with breathing room.
font_regular="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
font_bold="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
F1=ImageFont.truetype(font_bold,round(35*W/720))
F2=ImageFont.truetype(font_regular,round(21*W/720))
def intro(im,t):
    if t>=4.0:return im
    a=min(1,max(0,(t-.3)/.8))*min(1,max(0,(4.0-t)/.85))
    if a<=0:return im
    lay=Image.new("RGBA",(W,H),(0,0,0,0))
    draw=ImageDraw.Draw(lay)
    blocks=[("THE WOMAN WHO ENTERED HELL",F1,round(0.77*H)),
            ("PIETER BRUEGEL · DULLE GRIET · 1563",F2,round(0.82*H))]
    for i,(word,font,y) in enumerate(blocks):
        bbox=draw.textbbox((0,0),word,font=font)
        tw=bbox[2]-bbox[0]
        if tw>W-round(80*W/720):
            font=ImageFont.truetype(font_bold if i==0 else font_regular,
                  round(font.size*(W-80*W/720)/tw))
            bbox=draw.textbbox((0,0),word,font=font);tw=bbox[2]-bbox[0]
        cx=(W-tw)//2
        if i==0:draw.rounded_rectangle((cx-round(21*W/720),y-round(8*W/720),
            cx+tw+round(21*W/720),y+round(51*W/720)),radius=round(6*W/720),
            fill=(3,9,12,round(a*178)))
        draw.text((cx,y),word,font=font,fill=(249,247,239,round(a*250)))
    base=Image.fromarray(cv2.cvtColor(im,cv2.COLOR_BGR2RGB)).convert("RGBA")
    return cv2.cvtColor(np.asarray(Image.alpha_composite(base,lay).convert("RGB")),cv2.COLOR_RGB2BGR)
# Record unmanipulated video frames with FFmpeg streaming at true target resolution.
# Refrain from adding an artificial "cinematic" filter over the restored Bruegel palette.
mp4=ROOT/("DULLE_GRIET_V341_4K_ANDROID.mp4" if args.mode=="4k" else "DULLE_GRIET_V341_8K_ARCHIVE_HEVC.mp4")
cod=["-c:v","libx264","-preset","veryfast","-crf","17","-pix_fmt","yuv420p"] if args.mode=="4k" else [
 "-c:v","libx265","-preset","ultrafast","-crf","21","-pix_fmt","yuv420p","-tag:v","hvc1",
 "-x265-params","log-level=error"]
cmd=["ffmpeg","-hide_banner","-nostdin","-loglevel","warning","-y",
 "-f","rawvideo","-pixel_format","bgr24","-video_size",f"{W}x{H}","-framerate","30","-i","pipe:0",
 "-ss","29","-i",str(musicfile),"-map","0:v:0","-map","1:a:0",
 *cod,"-c:a","aac","-b:a","192k",
 "-af",f"atrim=duration={DURATION},asetpts=PTS-STARTPTS,afade=t=in:st=0:d=1.4,afade=t=out:st={DURATION-3.6}:d=3.6,loudnorm=I=-16:TP=-1.5:LRA=11",
 "-t",str(DURATION),"-movflags","+faststart",str(mp4)]
last=None;frame_count=0;sec=0.0;cut=[];thumbs={}
checkpoint_times=[1.0,5.2,10.4,13.9,18.4,24.5,29.6,36.3,42.0,48.7,54.3,61.2,65.8]
start=time.monotonic()
with (ROOT/"ENCODE_LOG.txt").open("wb") as log:
    encoder=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=log,bufsize=0)
    try:
        for si,(kind,dur,p1,p2,fade,purpose) in enumerate(PLAN):
            count=round(dur*FPS)
            cut.append({"n":si+1,"kind":kind,"start":round(sec,1),"duration":dur,
                        "camera_start":list(p1),"camera_end":list(p2),"soft_dissolve_s":fade,"reason":purpose})
            nf=round(fade*FPS)
            for j in range(count):
                t=smooth(j/max(1,count-1))
                frame=frame_at(lerp(p1,p2,t))
                if last is not None and nf and j<nf:
                    mix=smooth(j/max(1,nf-1))
                    frame=cv2.addWeighted(last,1-mix,frame,mix,0)
                if frame_count/FPS<4:frame=intro(frame,frame_count/FPS)
                if any(abs(frame_count/FPS-key)<.022 for key in checkpoint_times):
                    thumbs[round(frame_count/FPS,1)]=cv2.resize(frame,(450,800),interpolation=cv2.INTER_AREA)
                try:encoder.stdin.write(frame.tobytes())
                except BrokenPipeError:raise RuntimeError("Video encoder failed; logs: "+str(ROOT/"ENCODE_LOG.txt"))
                frame_count+=1
                if j==count-1:last=frame
            sec+=dur
            print("V341_SCENE_OK",si+1,len(PLAN),kind,"at",round(sec,1),"duration",dur,flush=True)
        encoder.stdin.close()
        rc=encoder.wait()
        if rc:raise RuntimeError(f"FFmpeg encoding error {rc}: "+(ROOT/"ENCODE_LOG.txt").read_text(errors="replace")[-2200:])
    finally:
        if encoder.poll() is None:encoder.kill();encoder.wait()
assert frame_count==N,(frame_count,N)
def run(args):
    p=subprocess.run(args,capture_output=True,text=True,timeout=1350)
    if p.returncode:raise RuntimeError("Media command failed: "+p.stderr[-1600:])
    return p.stdout
data=json.loads(run(["ffprobe","-v","error","-show_entries","format=duration,size:stream=codec_name,width,height,avg_frame_rate","-of","json",str(mp4)]))
assert abs(float(data["format"]["duration"])-DURATION)<.25
assert any(s.get("width")==W and s.get("height")==H and s.get("codec_name")==("h264" if args.mode=="4k" else "hevc") for s in data["streams"])
assert any(s.get("codec_name")=="aac" for s in data["streams"])
run(["ffmpeg","-v","error","-xerror","-i",str(mp4),"-f","null","-"])
print("V341_MP4_FULL_DECODE_PASS",args.mode,DURATION,W,H,flush=True)
# contact sheet and cover use actual encoded source frames (no unrelated image)
sheet=Image.new("RGB",(4*225,4*425),(14,17,23))
for k,(when,thumb) in enumerate(sorted(thumbs.items())):
    x=(k%4)*225;y=(k//4)*425
    sheet.paste(Image.fromarray(cv2.cvtColor(thumb,cv2.COLOR_BGR2RGB)).resize((225,400),Image.Resampling.LANCZOS),(x,y))
    ImageDraw.Draw(sheet).text((x+7,y+404),f"{when:.1f}s",fill="white")
sheet.save(ROOT/"V341_QA_CONTACT.jpg",quality=92)
cover=ROOT/("V341_4K_COVER.jpg" if args.mode=="4k" else "V341_8K_COVER.jpg")
# extract cover directly from delivered MP4 at original resolution, ensure poster represents real export.
run(["ffmpeg","-hide_banner","-loglevel","error","-y","-ss","4.25","-i",str(mp4),"-frames:v","1","-q:v","3",str(cover)])
assert cover.exists() and cover.stat().st_size>90_000
with Image.open(cover) as cv:
    assert cv.size==(W,H),cv.size
track_credit='"Darkest Child" — Kevin MacLeod (incompetech.com), licensed CC BY 4.0: https://creativecommons.org/licenses/by/4.0/ — excerpts, fades and mastering altered.'
sources=f"""# ArtVision V341 real, restored painting and music credits
OWNER SELECTED #10 — Dulle Griet (Mad Meg), Pieter Bruegel the Elder, 1563, Museum Mayer van den Bergh Antwerp, inv. MMB.0045.
Institutional reference: https://search.museummayervandenbergh.be/details/collect/33
Restoration: https://museummayervandenbergh.be/en/page/restoration-dulle-griet-reveals-unseen-wealth-colour-and-fresh-discoveries
Exact reproduction: {PAGE}
Photo: Michel Wuyts; Commons faithful two-dimensional reproduction marked public domain; territorial commercial rights recheck needed before monetization.
Downloaded authentic bytes: {photometa['bytes']}, pixel dimensions: {src_w}x{src_h}, SHA256 {photometa['sha256']}
Variant: {photometa['source_kind']}; no AI painting, invented figures, animated flames or re-colored sky.
Music: {track_credit}
Music official page: {MUSIC_REFERENCE}; MP3 SHA256 {m['sha256']}
Recorded music is NOT from Meta Sound Collection. Do not reuse Meta-only music on non-Meta platforms.
Video is {W}x{H}, 30fps, direct rendition from verified museum photograph. 8K is OUTPUT dimensions, not guarantee of 8K native brushwork under zoom.
Output video: {mp4.name}. No publication, no Gold, no automatically verified global social/commercial re-use rights.
"""
(ROOT/"RIGHTS_SOURCES_AND_CREDITS.md").write_text(sources,encoding="utf-8")
italian=("Una donna in armatura attraversa un mondo popolato da mostri, fiamme e creature impossibili. Nel 1563 Pieter Bruegel il Vecchio dipinse Dulle Griet, "
    "oggi al Museo Mayer van den Bergh di Anversa. La grande bocca dell'inferno è solo uno dei dettagli di questo incubo. "
    "Nel restauro è ricomparso il cielo blu-verde originale. #Bruegel #DulleGriet #ArtVision #ArtHistory")
for site in ("FACEBOOK","INSTAGRAM","TIKTOK","YOUTUBE"):
    (ROOT/f"POST_{site}.txt").write_text(italian+"\n\nOpera: Museo Mayer van den Bergh / Michel Wuyts, riproduzione PD-Art. Musica: "+track_credit,encoding="utf-8")
qa={"status":"TECHNICAL_PASS_OWNER_ARTISTIC_REVIEW_PENDING","work":"Dulle Griet","artist":"Pieter Bruegel the Elder",
    "version":"V341 organic new direction","format":args.mode,"resolution":[W,H],
    "duration_seconds":DURATION,"fps":FPS,"frames":frame_count,
    "source":photometa,"music":{"name":"Darkest Child","ISRC":"USUAN1100783","download":m,
        "license":"CC BY 4.0 with artist attribution"},
    "whole_artwork_visible_seconds":round(sum(s[1] for s in PLAN if s[0]=="whole"),1),
    "music_and_direction_new":True,"number_scene":len(PLAN),"whole_artwork_at_opening":True,
    "soft_dissolve_count":sum(1 for s in PLAN if s[4]>0),
    "all_scene_pins_handpicked":True,
    "music_volume_target_lufs":-16,"file_sha256":hashlib.sha256(mp4.read_bytes()).hexdigest(),
    "video_bytes":mp4.stat().st_size,"ffmpeg_full_decode":"PASS",
    "full_review_approval":False,"published":False,"paid_api":False,"shotlist":cut,"ffprobe":data}
(ROOT/"QA_EDIT_REPORT.json").write_text(json.dumps(qa,ensure_ascii=False,indent=2),encoding="utf8")
zpath=DIST/("ARTVISION_DULLE_GRIET_V341_4K_ANDROID.zip" if args.mode=="4k" else "ARTVISION_DULLE_GRIET_V341_8K_ARCHIVE.zip")
with zipfile.ZipFile(zpath,"w",zipfile.ZIP_STORED) as z:z.write(mp4,mp4.name)
complete=DIST/("ARTVISION_DULLE_GRIET_V341_4K_COMPLETO.zip" if args.mode=="4k" else "ARTVISION_DULLE_GRIET_V341_8K_COMPLETO.zip")
with zipfile.ZipFile(complete,"w",zipfile.ZIP_DEFLATED,compresslevel=5) as z:
    for p in [mp4,cover,ROOT/"V341_QA_CONTACT.jpg",ROOT/"QA_EDIT_REPORT.json",ROOT/"RIGHTS_SOURCES_AND_CREDITS.md",*ROOT.glob("POST_*.txt")]:z.write(p,p.name)
for p in DIST.glob("*.zip"):
    with zipfile.ZipFile(p) as z:assert z.testzip() is None
    print("ZIP_CRC_OK",p,p.stat().st_size,flush=True)
print("DONE_V341",args.mode,DURATION,W,H,mp4.stat().st_size,flush=True)
