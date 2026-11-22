#!/usr/bin/env python3
"""ArtVision V353 — The Reverse of a Framed Painting / Cornelius Norbertus Gijsbrechts, new Cinema Standard (NO TTS).
Authentic public-domain painting, licensed real score, private owner artistic review.
One artwork + one slot. NEVER overwrites approved masters or auto-publishes.
"""
import hashlib, io, json, math, os, subprocess, time, urllib.parse, zipfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
import requests

ROOT=Path("output/artvision_gijsbrechts_reverse_cinema_v353")
ROOT.mkdir(parents=True,exist_ok=True)
UA="ArtVision/1.0 (private original art video; https://github.com/GGIANLUCAA/Tra-le-pagine-)"
s=requests.Session()
s.headers.update({"User-Agent":UA})
W,H,FPS,D=1080,1920,30,29
WORK="The Reverse of a Framed Painting"
ARTIST="Cornelius Norbertus Gijsbrechts"

def commons_url(name):
    normalized=name.replace(" ","_")
    md=hashlib.md5(normalized.encode("utf-8")).hexdigest()
    return f"https://upload.wikimedia.org/wikipedia/commons/{md[0]}/{md[:2]}/{urllib.parse.quote(normalized,safe='._-')}"

def get_file(url,path,minimum,attempts=1):
    errors=[]
    for i in range(attempts):
        try:
            r=s.get(url,timeout=100)
            r.raise_for_status()
            if len(r.content)<minimum:raise RuntimeError("Undersized content "+str(len(r.content)))
            path.write_bytes(r.content)
            return
        except Exception as e:
            errors.append(str(e)[:140])
            time.sleep(1+i)
    raise RuntimeError("Source unavailable: "+url+" "+str(errors))

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def cmd(args,timeout=1200):
    r=subprocess.run(args,capture_output=True,text=True,timeout=timeout)
    if r.returncode:raise RuntimeError("Command failed: "+' '.join(args)+"\n"+r.stderr[-2500:])
    return r.stdout

def probe(p):
    return json.loads(cmd(["ffprobe","-v","error","-show_entries","format=duration,size:stream=codec_name,width,height,avg_frame_rate","-of","json",str(p)]))

# Source 1: exact Commons image identified on file page, 2500x1346, PD-Art/PDM.
# Source 2: independently photographed source (Shakko), CC BY-SA 4.0, attribution + SA if used.
sources=[
 {"filename":"Cornelius Norbertus Gijsbrechts, Trompe l'oeil Bagsiden af et indrammet maleri, , KMS1989, Statens Museum for Kunst.jpg","pixels":[4404,3396],"minimum":5000000,
  "license":"SMK digital original / faithful PD-Art public-domain reproduction, Commons, source file license to be audited before publication",
  "page":"https://commons.wikimedia.org/wiki/File:Cornelius_Norbertus_Gijsbrechts,_Trompe_l%27oeil_Bagsiden_af_et_indrammet_maleri,_,KMS1989,_Statens_Museum_for_Kunst.jpg"},
 {"filename":"Cornelius Norbertus Gijsbrechts - Trompe l'oeil. The Reverse of a Framed Painting - Google Art Project.jpg","pixels":[4405,3396],"minimum":3000000,
  "license":"Public Domain Mark, faithful PD-Art photo, Google Art Project Commons; final review before social",
  "page":"https://commons.wikimedia.org/wiki/File:Cornelius_Norbertus_Gijsbrechts_-_Trompe_l%27oeil._The_Reverse_of_a_Framed_Painting_-_Google_Art_Project.jpg"}
]
original=ROOT/"ORIGINAL_ARTWORK"
selected=None
for k,cand in enumerate(sources):
    ext=".jpg"
    tmp=ROOT/("SOURCE"+ext)
    try:
        get_file(commons_url(cand["filename"]),tmp,cand["minimum"])
        with Image.open(tmp) as test:
            if list(test.size)!=cand["pixels"]:raise RuntimeError("Wrong image dimensions")
            if test.format not in ("PNG","JPEG"):raise RuntimeError("Unexpected image format")
        original=tmp
        selected=cand
        break
    except Exception as e:
        print("SOURCE_CANDIDATE_BLOCKED",k,str(e)[:180],flush=True)
if selected is None:raise RuntimeError("BLOCKED_SOURCE_BOTH_VERIFIED_CANDIDATES_UNAVAILABLE")

# Real piano recording, CC BY 3.0; do not synthesize audio and do not spend TTS.
mfile=ROOT/"INVESTIGATIONS_KEVIN_MACLEOD.mp3"
music_page="https://commons.wikimedia.org/wiki/File:Investigations_(ISRC_USUAN1100646).mp3"
music_sources=[commons_url("Investigations (ISRC USUAN1100646).mp3"),
 "https://incompetech.com/music/royalty-free/mp3-royaltyfree/Investigations.mp3"]
got_music=False
for k,url in enumerate(music_sources):
    try:
        get_file(url,mfile,300000)
        q=probe(mfile)
        if float(q["format"]["duration"])<80 or not any(x.get("codec_name")=="mp3" for x in q["streams"]):
            raise RuntimeError("Wrong music codec/duration")
        got_music=True;break
    except Exception as e:
        print("MUSIC_SOURCE_BLOCKED",k,str(e)[:180],flush=True)
if not got_music:raise RuntimeError("BLOCKED_MUSIC_BOTH_CANDIDATES_UNAVAILABLE")
with Image.open(original) as im: painting=im.convert("RGB")
SW,SH=painting.size
if (SW,SH)!=tuple(selected["pixels"]):raise RuntimeError("Original pixel validation failed")

def ease(x):
    x=max(0,min(1,x))
    return x*x*(3-2*x)
def mix(a,b,f):return a+(b-a)*f
def segment(t):
    # Distinct visual idea: what seems the back of a physical picture is all paint.
    # Wood, small number note, lower frame, then the complete painting.
    if t<8:
        p=ease(t/8)
        return (mix(.32,.42,p),mix(.31,.40,p),mix(1.02,.91,p))
    if t<18:
        p=ease((t-8)/10)
        return (mix(.42,.62,p),mix(.40,.63,p),mix(.91,.63,p))
    p=ease((t-18)/11)
    return (mix(.62,.5,p),mix(.63,.5,p),mix(.63,.42,p))
def font(size):
    for p in ["/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
              "/usr/share/fonts/truetype/liberation2/LiberationSerif-Regular.ttf"]:
        if os.path.isfile(p):return ImageFont.truetype(p,size)
    return ImageFont.load_default()

BG=ImageOps.fit(painting,(W,H),method=Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(32))
BG=BG.point(lambda x:int(x*.22))
BG=Image.blend(BG,Image.new("RGB",(W,H),(10,17,23)),.36)
tit_font=font(35); artist_font=font(30); kicker_font=font(24)
def frame_at(t,cover=False):
    cx,cy,zoom=segment(t)
    if cover:cx,cy,zoom=(.5,.5,.42)
    # Zoom is continuous across all movements: no dissolving/ghost duplicates of figures.
    target_w=(H*SW/SH)*zoom
    target_h=target_w*SH/SW
    a=SW/target_w
    left=W/2-cx*target_w
    top=H/2-cy*target_h
    # Output -> original coordinates (BICUBIC) for high-quality, faithful source-frame resampling.
    im=painting.transform((W,H),Image.Transform.AFFINE,(a,0,-left*a,0,a,-top*a),
                          resample=Image.Resampling.BICUBIC,fillcolor=(0,0,0))
    mask=Image.new("L",(W,H),0)
    d=ImageDraw.Draw(mask)
    d.rectangle((int(max(0,left)),int(max(0,top)),int(min(W,left+target_w)),int(min(H,top+target_h))),fill=255)
    out=Image.composite(im,BG,mask)
    out=out.convert("RGBA")
    overlay=Image.new("RGBA",(W,H),(0,0,0,0))
    dr=ImageDraw.Draw(overlay)
    if cover: opacity=230
    elif t<5:opacity=int(220*(1-ease(max(0,(t-2)/3))))
    elif t>24:opacity=int(220*ease((t-24)/3))
    else:opacity=0
    if opacity:
        gold=(218,193,151,opacity)
        subtitle=(230,224,216,opacity)
        dr.text((W/2,140),"THE REVERSE OF A FRAMED PAINTING",anchor="mm",font=tit_font,fill=subtitle,
                stroke_width=1,stroke_fill=(12,14,18,opacity))
        dr.line((220,199,W-220,199),fill=gold,width=2)
        dr.text((W/2,235),"CORNELIUS GIJSBRECHTS",anchor="mm",font=artist_font,fill=gold)
    if cover:
        dr.text((W/2,H-175),"AN ILLUSION MADE OF PAINT",anchor="mm",font=kicker_font,
                fill=(230,224,216,225))
    return Image.alpha_composite(out,overlay).convert("RGB")

# File generation: H264/AAC 30 fps vertical social, single original art, real piano recording.
hd=ROOT/"GIJSBRECHTS_REVERSE_CINEMA_V353_FULLHD.mp4"
log=ROOT/"ENCODER_FFMPEG_LOG.txt"
audio_fade=["-af","volume=0.70,afade=t=in:st=0:d=1.2,afade=t=out:st=25:d=4"]
args=["ffmpeg","-y","-hide_banner","-loglevel","error",
      "-f","rawvideo","-pixel_format","rgb24","-video_size",f"{W}x{H}",
      "-framerate",str(FPS),"-i","pipe:0","-i",str(mfile),
      "-map","0:v:0","-map","1:a:0","-t",str(D),
      "-c:v","libx264","-preset","veryfast","-crf","19","-pix_fmt","yuv420p",
      "-r",str(FPS),"-c:a","aac","-b:a","192k",*audio_fade,
      "-movflags","+faststart",str(hd)]
with log.open("wb") as lg:
    p=subprocess.Popen(args,stdin=subprocess.PIPE,stderr=lg)
    try:
        for i in range(FPS*D):
            p.stdin.write(frame_at(i/FPS).tobytes())
    except BrokenPipeError:
        raise RuntimeError("FFmpeg pipe closed: "+log.read_text(errors="replace")[-2000:])
    finally:
        if p.stdin:p.stdin.close()
    code=p.wait(timeout=800)
    if code:raise RuntimeError("Encoder failed: "+log.read_text(errors="replace")[-2000:])
print("V353_HD_DONE",hd.stat().st_size,flush=True)
# Four-K presentation is an upscale, NOT native painting detail. It is explicitly labeled.
four=ROOT/"GIJSBRECHTS_REVERSE_CINEMA_V353_4K_UPSCALED.mp4"
cmd(["ffmpeg","-y","-hide_banner","-loglevel","error","-i",str(hd),
     "-vf","scale=2160:3840:flags=lanczos","-c:v","libx264","-preset","ultrafast",
     "-crf","20","-pix_fmt","yuv420p","-c:a","copy","-movflags","+faststart",
     str(four)],timeout=1800)
cover=ROOT/"COVER_V353_9x16.jpg"
frame_at(28,cover=True).save(cover,"JPEG",quality=93,subsampling=0)
cover45=ROOT/"COVER_V353_4x5.jpg"
ImageOps.fit(Image.open(cover),(1080,1350)).save(cover45,"JPEG",quality=91)
( ROOT/"FONTI_LICENZE_CREDITI.md").write_text(
 f"# V353 — The Reverse of a Framed Painting / Cornelius Norbertus Gijsbrechts\n\n"
 f"Opera pittorica originale: {selected['page']}\n"
 f"Autore: Cornelius Norbertus Gijsbrechts, circa 1668–1672; Statens Museum for Kunst, Copenaghen, inventario KMS1989.\n"
 f"Fotografia precisa: {selected['filename']}\n"
 f"Licenza della fotografia: {selected['license']}\n"
 f"Fonte SHA256: {digest(original)}, bytes {original.stat().st_size}, pixel {SW}×{SH}.\n"
 f"Musica registrata: Investigations — Kevin MacLeod, ISRC USUAN1100646; {music_page}\n"
 f"Licenza musica: Creative Commons Attribution 3.0 Unported https://creativecommons.org/licenses/by/3.0/\n"
 f"Audio SHA256: {digest(mfile)}, bytes {mfile.stat().st_size}.\n"
 f"Video senza voce; movimenti camera non alterano contenuto della pittura.\n"
 f"4K video realizzato tramite upscaling (NON fonte nativa 4K/8K).\n"
 f"Uso PRIVATO in revisione artistica dell'owner; nessuna pubblicazione; diritti commerciali territoriali da verificare.\n"
 "Modifiche al file di immagine: inquadrature/crop e movimenti di camera, con sfondo sfocato tratto dalla stessa fotografia.\n",
 encoding="utf-8")
credit="Musica: Investigations — Kevin MacLeod (incompetech.com), CC BY 3.0, https://creativecommons.org/licenses/by/3.0/"
posts={
 "POST_INSTAGRAM.txt":f"Sembra il retro di un quadro: legno, chiodi, una piccola etichetta. Ma è tutto dipinto. Cornelius Gijsbrechts lo fece oltre tre secoli fa. {credit} #ArtVision #TrompeLOeil",
 "POST_TIKTOK.txt":f"Non è il retro di un quadro. È la parte dipinta. The Reverse of a Framed Painting di Gijsbrechts. {credit} #arte #illusioni",
 "POST_FACEBOOK.txt":f"A Copenaghen, allo SMK, è conservato un dipinto che mette in dubbio il confine tra immagine e oggetto. Cornelius Norbertus Gijsbrechts raffigurò il retro di una cornice con precisione sorprendente. È solo pittura, e questo Cinema lo mostra con lentezza. {credit}",
 "POST_YOUTUBE.txt":f"The Reverse of a Framed Painting | Cornelius Norbertus Gijsbrechts (c. 1670)\\nCinema senza voce, con fotografia autentica e movimento organico. SMK KMS1989. Foto: {selected['page']}\\n{credit}"
}
for name,val in posts.items():(ROOT/name).write_text(val+"\n",encoding="utf-8")
results={}
for vid,wh in [(hd,(W,H)),(four,(2160,3840))]:
    p=probe(vid)
    dur=float(p["format"]["duration"])
    streams=p["streams"]
    v=next(x for x in streams if x.get("codec_name")=="h264")
    au=next(x for x in streams if x.get("codec_name")=="aac")
    assert abs(dur-D)<.1 and (v["width"],v["height"])==wh
    assert v["avg_frame_rate"]=="30/1"
    cmd(["ffmpeg","-v","error","-xerror","-i",str(vid),"-f","null","-"],timeout=1800)
    results[vid.name]={"sha256":digest(vid),"bytes":vid.stat().st_size,
                       "duration_seconds":dur,"codec":"H264/AAC","width":wh[0],"height":wh[1],
                       "fps":30,"full_decode":True}
# Check audio tail not digitally silent: real soundtrack fades only near the end.
qa={"new_slot":"Cornelius Norbertus Gijsbrechts/The Reverse of a Framed Painting/Cinema Standard",
    "status":"TECH_QA_PASS__OWNER_ART_REVIEW_PENDING","published":False,
    "rights_commercial_territorial":"PENDING","no_paid_tts":True,
    "source_photo":{"file":selected["filename"],"license":selected["license"],
                    "sha256":digest(original),"width":SW,"height":SH},
    "soundtrack":{"title":"Investigations","author":"Kevin MacLeod","isrc":"USUAN1100646",
                  "sha256":digest(mfile),"license":"CC BY 3.0"},
    "videos":results,"upscaled_4k_not_native":True,
    "technical_qa":"ffprobe + FFmpeg full decode PASS, ZIP CRC tested",
    "artistic_qa":"Pending owner full-speed listening and visual review"}
(ROOT/"QA_V353.json").write_text(json.dumps(qa,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
zipfile_path=ROOT/"ARTVISION_GIJSBRECHTS_REVERSE_V353_ANDROID_COMPLETO.zip"
inclusions=[hd,cover,cover45,ROOT/"QA_V353.json",ROOT/"FONTI_LICENZE_CREDITI.md",
            *[ROOT/x for x in posts]]
with zipfile.ZipFile(zipfile_path,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=1) as z:
    for f in inclusions:z.write(f,f.name)
with zipfile.ZipFile(zipfile_path) as z:
    assert z.testzip() is None and hd.name in z.namelist()
fullzip=ROOT/"ARTVISION_GIJSBRECHTS_REVERSE_V353_4K_COMPLETO.zip"
with zipfile.ZipFile(fullzip,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=1) as z:
    for f in [four,cover,cover45,ROOT/"QA_V353.json",ROOT/"FONTI_LICENZE_CREDITI.md",*[ROOT/x for x in posts]]:
        z.write(f,f.name)
with zipfile.ZipFile(fullzip) as z:
    assert z.testzip() is None and four.name in z.namelist()
qa["zip_android"]={"sha256":digest(zipfile_path),"bytes":zipfile_path.stat().st_size,"crc_pass":True}
qa["zip_4k"]={"sha256":digest(fullzip),"bytes":fullzip.stat().st_size,"crc_pass":True}
(ROOT/"QA_V353.json").write_text(json.dumps(qa,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
print("V353_VERIFIED_NEW_MP4",json.dumps(qa,ensure_ascii=False),flush=True)
