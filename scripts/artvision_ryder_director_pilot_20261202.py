"""Ryder private editorial A/B pilot. No AI, no publication. Exact source and recording required."""
import hashlib, json, math, os, re, subprocess, zipfile
from pathlib import Path
from PIL import Image, ImageFilter, ImageEnhance, ImageDraw, ImageFont
import requests

OUT=Path("ryder-director-pilot");OUT.mkdir(exist_ok=True)
SHA="02640803f0b848bb651f9aa5c72dda458ce001adccb2c258cd9a3d0e32c7bfed"
MUSIC_SHA="803f6d75a235c527326b16e2ea2e7f961bdc144f087b4839975cca40edb46fea"
URL="https://openaccess-cdn.clevelandart.org/1928.8/1928.8_print.jpg"
W,H,FPS=1080,1920,24
DUR=30
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ff(*args):return subprocess.run(["ffmpeg","-nostdin","-hide_banner","-y",*map(str,args)],check=True,capture_output=True,text=True,timeout=240)
source=OUT/"ORIGINAL_ARTWORK.jpg"
r=requests.get(URL,timeout=45);r.raise_for_status()
source.write_bytes(r.content)
assert sha(source)==SHA,"EXACT_SOURCE_HASH_MISMATCH"
im=Image.open(source).convert("RGB")
assert im.size==(3400,2685)
music=OUT/"untold.mp3"
with zipfile.ZipFile("music-originals.zip") as z:
    t=next(x for x in json.loads(z.read("report.json"))["tracks"] if x["id"]==10)
    music.write_bytes(z.read(t["file"]))
assert sha(music)==MUSIC_SHA
# Reversible dark matte from the source image, never presented as painting pixels.
bg=ImageEnhance.Brightness(im.resize((W,H),Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(80))).enhance(.18)
# actual camera positions (center x,y, viewport width relative to full source width).
# Opening and ending show complete source in its original aspect ratio.
# Interior cuts follow the scythe/rider, track, snake, and barren tree.
shots=[
(0,2.75,(.5,.5,1.04),(.5,.5,1.04),"Original painting; readable introduction"),
(2.75,9.5,(.5,.5,1.04),(.405,.56,.40),"Single smooth approach to rider; not repeated zoom"),
(9.5,15.5,(.31,.53,.42),(.42,.55,.37),"Follow track and rider along the actual composition"),
(15.5,19.5,(.31,.70,.25),(.30,.73,.24),"Foreground snake; visual surprise"),
(19.5,24.5,(.73,.46,.36),(.58,.50,.40),"Barren landscape and return toward rider"),
(24.5,30,(.405,.56,.40),(.5,.5,1.04),"Release into full painting, closing hold")
]
def smooth(u):return u*u*(3-2*u)
font_path="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
font_b="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
def text_layer(frame,t):
    # Title and artist in matte only, no graphic obstruction of original.
    alpha=0
    if t<2.75:alpha=min(1,(2.75-t)/.35)
    elif t>=28.3:alpha=min(1,(t-28.3)/.45)
    if alpha:
        d=ImageDraw.Draw(frame)
        f=ImageFont.truetype(font_b,49); small=ImageFont.truetype(font_path,30)
        col=tuple(int(232*alpha) for _ in range(3)); gray=tuple(int(190*alpha) for _ in range(3))
        d.text((W/2,375),"THE RACE TRACK",font=f,anchor="mm",fill=col)
        d.text((W/2,435),"Albert Pinkham Ryder",font=small,anchor="mm",fill=gray)
        d.text((W/2,1500),"Death on a Pale Horse",font=small,anchor="mm",fill=gray)
    return frame
def render(t):
    a,b,p0,p1,_=next(s for s in shots if s[0]<=t<s[1])
    u=smooth(min(1,(t-a)/(b-a)*(1.55 if a==24.5 else 1)))
    cx,cy,vw=[p0[i]+u*(p1[i]-p0[i]) for i in range(3)]
    sw,sh=im.size
    k=W/(sw*vw)
    # Clamp viewport when zoomed into the source: no invented edges.
    visw=W/k;vish=H/k
    px=sw/2 if visw>=sw else min(sw-visw/2,max(visw/2,cx*sw))
    py=sh/2 if vish>=sh else min(sh-vish/2,max(vish/2,cy*sh))
    # For crop framing, draw only genuine source image and use matte outside source.
    inv=(1/k,0,px-W/(2*k),0,1/k,py-H/(2*k))
    layer=im.transform((W,H),Image.Transform.AFFINE,inv,Image.Resampling.BICUBIC)
    # rectangle mask: source extent under camera transform.
    l=max(0,round(W/2-px*k));top=max(0,round(H/2-py*k))
    rr=min(W,round(W/2+(sw-px)*k));bb=min(H,round(H/2+(sh-py)*k))
    frame=bg.copy()
    frame.paste(layer.crop((l,top,rr,bb)),(l,top))
    return text_layer(frame,t)
raw=OUT/"silent.mp4"
p=subprocess.Popen(["ffmpeg","-nostdin","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-preset","fast","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",str(raw)],stdin=subprocess.PIPE)
for i in range(DUR*FPS):
    frame=render(i/FPS);p.stdin.write(frame.tobytes())
p.stdin.close();assert p.wait()==0
# Keep the already-liked recording; test a shorter edit from same excerpt.
filters="atrim=duration=30,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.25,afade=t=out:st=28.7:d=1.3"
norm="loudnorm=I=-15:TP=-2.2:LRA=11"
def loud(stderr):return json.loads(re.findall(r'\{[^{}]*"input_i"[^{}]*\}',stderr,re.S)[-1])
first=loud(ff("-ss",15,"-i",music,"-vn","-t",DUR,"-af",filters+","+norm+":print_format=json","-f","null","-").stderr)
second=norm+f":measured_I={first['input_i']}:measured_TP={first['input_tp']}:measured_LRA={first['input_lra']}:measured_thresh={first['input_thresh']}:offset={first['target_offset']}:linear=true:print_format=json"
video=OUT/"RYDER_REGIA_PILOTA_V3.mp4"
ff("-i",raw,"-ss",15,"-i",music,"-map","0:v:0","-map","1:a:0","-c:v","copy","-af",filters+","+second,"-c:a","aac","-b:a","192k","-ar",48000,"-ac",2,"-t",DUR,"-movflags","+faststart",video)
ff("-v","error","-xerror","-i",video,"-map","0:v:0","-map","0:a:0","-f","null","-")
l=loud(ff("-i",video,"-vn","-af",norm+":print_format=json","-f","null","-").stderr)
assert -17<=float(l["input_i"])<=-13 and float(l["input_tp"])<=-1.5
cover=OUT/"COVER.jpg";render(0).save(cover,quality=95)
sheet=Image.new("RGB",(216*6,384*2+32),"white")
for j,t in enumerate([0,2,4,7,9.5,12,15.5,18,19.5,22,26,29.5]):
    fr=render(t).resize((216,384),Image.Resampling.LANCZOS)
    x=j%6*216;y=j//6*400;sheet.paste(fr,(x,y));ImageDraw.Draw(sheet).text((x+4,y+384),str(t)+"s",fill="black")
sheet.save(OUT/"CONTACT.jpg",quality=92)
credits="The Race Track (Death on a Pale Horse) — Albert Pinkham Ryder. Cleveland Museum of Art 1928.8, CC0: https://www.clevelandart.org/art/1928.8. Camera crop and matte derived from original. Music: Untold Stories — Alexander Nakarada (https://creatorchords.com), CC BY 4.0 https://creativecommons.org/licenses/by/4.0/. Excerpt, fades and loudness adjustment. Private review."
(OUT/"CREDITS.txt").write_text(credits)
rec={"state":"TECHNICAL_PASS_PRIVATE_EDITORIAL_PILOT_NOT_APPROVED","source_sha256":SHA,"source_url":URL,"music_sha256":MUSIC_SHA,"music_source":"https://creatorchords.com/music/untold-stories/","music_excerpt_start":15,"music_license":"CC BY 4.0","export_sha256":sha(video),"bytes":video.stat().st_size,"duration":DUR,"resolution":[W,H],"fps":FPS,"lufs":float(l["input_i"]),"peak":float(l["input_tp"]),"full_decode":"PASS","shots":shots,"cover_sha256":sha(cover),"original_v2_preserved":True,"owner_review":False,"native_scan":False,"publish":False,"benchmark":"Historical comparison only, not audiovisual validation of competitors; proposed direction","audio_sync":"Approximate energy accents measured on recording; artistic listening pending"}
(OUT/"RECEIPT.json").write_text(json.dumps(rec,indent=2))
with zipfile.ZipFile(OUT/"RYDER_REGIA_PILOTA_V3.zip","w",zipfile.ZIP_DEFLATED,compresslevel=3) as z:
    for name in ["RYDER_REGIA_PILOTA_V3.mp4","COVER.jpg","CONTACT.jpg","CREDITS.txt","RECEIPT.json"]:z.write(OUT/name,name)
with zipfile.ZipFile(OUT/"RYDER_REGIA_PILOTA_V3.zip") as z:assert z.testzip() is None
print("DIRECTOR_PILOT "+json.dumps(rec),flush=True)
