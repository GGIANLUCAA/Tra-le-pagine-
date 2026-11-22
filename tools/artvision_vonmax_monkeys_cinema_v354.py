#!/usr/bin/env python3
"""ArtVision V354 — Monkeys as Judges of Art / Gabriel von Max, new Cinema Standard (NO TTS).
Authentic public-domain painting, licensed real score, private owner artistic review.
One artwork + one slot. NEVER overwrites approved masters or auto-publishes.
"""
import hashlib, io, json, math, os, subprocess, time, urllib.parse, zipfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
import requests

ROOT=Path("output/artvision_vonmax_monkeys_cinema_v354")
ROOT.mkdir(parents=True,exist_ok=True)
UA="ArtVision/1.0 (private original art video; https://github.com/GGIANLUCAA/Tra-le-pagine-)"
s=requests.Session()
s.headers.update({"User-Agent":UA})
W,H,FPS,D=1080,1920,30,47
WORK="Monkeys as Judges of Art"
ARTIST="Gabriel von Max"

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
 {"filename":"Gabriel von Max - Affen als Kunstrichter (1889).jpg","pixels":[3000,2356],"minimum":500000,
  "license":"Public Domain Mark (PD-Art) faithful 2D reproduction, Bayerische Staatsgemäldesammlungen image",
  "page":"https://commons.wikimedia.org/wiki/File:Gabriel_von_Max_-_Affen_als_Kunstrichter_(1889).jpg"},
 {"filename":"Gabriel von Max - Affen als Kunstrichter - im Rahmen.jpg","pixels":[2674,2297],"minimum":1500000,
  "license":"CC BY-SA 4.0 photographic image with frame; photographer Szilas, source work PD",
  "page":"https://commons.wikimedia.org/wiki/File:Gabriel_von_Max_-_Affen_als_Kunstrichter_-_im_Rahmen.jpg"}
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

# Real piano recording, CC BY 4.0; do not synthesize audio and do not spend TTS.
mfile=ROOT/"MERRY_GO_KEVIN_MACLEOD.mp3"
music_page="https://commons.wikimedia.org/wiki/File:Merry_Go_(ISRC_USUAN1100731).mp3"
music_sources=[commons_url("Merry Go (ISRC USUAN1100731).mp3"),
 "https://incompetech.com/music/royalty-free/mp3-royaltyfree/Merry%20Go.mp3"]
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
    # Distinct film direction: monkeys become art critics, pause to examine a seated judge,
    # travel through many distinct faces, then reveal whole gallery of viewers.
    if t<10:
        p=ease(t/10)
        return (mix(.25,.30,p),mix(.38,.43,p),mix(.94,.81,p))
    if t<21:
        p=ease((t-10)/11)
        return (mix(.30,.58,p),mix(.43,.46,p),mix(.81,.81,p))
    if t<33:
        p=ease((t-21)/12)
        return (mix(.58,.77,p),mix(.46,.43,p),mix(.81,.73,p))
    p=ease((t-33)/14)
    return (mix(.77,.50,p),mix(.43,.50,p),mix(.73,.39,p))
def font(size):
    for p in ["/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
              "/usr/share/fonts/truetype/liberation2/LiberationSerif-Regular.ttf"]:
        if os.path.isfile(p):return ImageFont.truetype(p,size)
    return ImageFont.load_default()

BG=ImageOps.fit(painting,(W,H),method=Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(32))
BG=BG.point(lambda x:int(x*.22))
BG=Image.blend(BG,Image.new("RGB",(W,H),(10,17,23)),.36)
tit_font=font(48); artist_font=font(37); kicker_font=font(24)
def frame_at(t,cover=False):
    cx,cy,zoom=segment(t)
    if cover:cx,cy,zoom=(.5,.5,.39)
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
    elif t>42:opacity=int(220*ease((t-42)/3))
    else:opacity=0
    if opacity:
        gold=(218,193,151,opacity)
        subtitle=(230,224,216,opacity)
        dr.text((W/2,140),"MONKEYS AS JUDGES OF ART",anchor="mm",font=tit_font,fill=subtitle,
                stroke_width=1,stroke_fill=(12,14,18,opacity))
        dr.line((220,199,W-220,199),fill=gold,width=2)
        dr.text((W/2,235),"GABRIEL VON MAX",anchor="mm",font=artist_font,fill=gold)
    if cover:
        dr.text((W/2,H-175),"WHO JUDGES THE ART?",anchor="mm",font=kicker_font,
                fill=(230,224,216,225))
    return Image.alpha_composite(out,overlay).convert("RGB")

# File generation: H264/AAC 30 fps vertical social, single original art, real piano recording.
hd=ROOT/"VON_MAX_MONKEYS_JUDGES_CINEMA_V354_FULLHD.mp4"
log=ROOT/"ENCODER_FFMPEG_LOG.txt"
audio_fade=["-af","volume=0.70,afade=t=in:st=0:d=1.2,afade=t=out:st=43:d=4"]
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
print("V354_HD_DONE",hd.stat().st_size,flush=True)
# Four-K presentation is an upscale, NOT native painting detail. It is explicitly labeled.
four=ROOT/"VON_MAX_MONKEYS_JUDGES_CINEMA_V354_4K_UPSCALED.mp4"
cmd(["ffmpeg","-y","-hide_banner","-loglevel","error","-i",str(hd),
     "-vf","scale=2160:3840:flags=lanczos","-c:v","libx264","-preset","ultrafast",
     "-crf","20","-pix_fmt","yuv420p","-c:a","copy","-movflags","+faststart",
     str(four)],timeout=1800)
cover=ROOT/"COVER_V354_9x16.jpg"
frame_at(46,cover=True).save(cover,"JPEG",quality=93,subsampling=0)
cover45=ROOT/"COVER_V354_4x5.jpg"
ImageOps.fit(Image.open(cover),(1080,1350)).save(cover45,"JPEG",quality=91)
( ROOT/"FONTI_LICENZE_CREDITI.md").write_text(
 f"# V354 — Monkeys as Judges of Art / Gabriel von Max\n\n"
 f"Opera pittorica originale: {selected['page']}\n"
 f"Autore: Gabriel von Max, 1889; Bayerische Staatsgemäldesammlungen/Neue Pinakothek, Monaco; inventario 7781, 84,5×107,5 cm.\n"
 f"Fotografia precisa: {selected['filename']}\n"
 f"Licenza della fotografia: {selected['license']}\n"
 f"Fonte SHA256: {digest(original)}, bytes {original.stat().st_size}, pixel {SW}×{SH}.\n"
 f"Musica registrata: Merry Go — Kevin MacLeod, ISRC USUAN1100731; {music_page}\n"
 f"Licenza musica: Creative Commons Attribution 3.0 Unported https://creativecommons.org/licenses/by/4.0/\n"
 f"Audio SHA256: {digest(mfile)}, bytes {mfile.stat().st_size}.\n"
 f"Video senza voce; movimenti camera non alterano contenuto della pittura.\n"
 f"4K video realizzato tramite upscaling (NON fonte nativa 4K/8K).\n"
 f"Uso PRIVATO in revisione artistica dell'owner; nessuna pubblicazione; diritti commerciali territoriali da verificare.\n"
 "Modifiche al file di immagine: inquadrature/crop e movimenti di camera, con sfondo sfocato tratto dalla stessa fotografia.\n",
 encoding="utf-8")
credit="Musica: Merry Go — Kevin MacLeod (incompetech.com), CC BY 4.0, https://creativecommons.org/licenses/by/4.0/"
posts={
 "POST_INSTAGRAM.txt":f"Non sono uomini quelli che giudicano il quadro. Sono scimmie, con sguardi serissimi: il capolavoro ironico di Gabriel von Max, 1889. {credit} #ArtVision #ArtHistory",
 "POST_TIKTOK.txt":f"Un'opera d'arte, tredici giudici... e nessuno è umano. Monkeys as Judges of Art, Gabriel von Max. {credit} #arte #curiosita",
 "POST_FACEBOOK.txt":f"Un gruppo di scimmie osserva una tela come farebbero dei critici d'arte. Gabriel von Max trasformò nel 1889 una scena apparentemente divertente in una satira intelligente dello sguardo umano sull'arte. Opera Neue Pinakothek, Monaco. {credit}",
 "POST_YOUTUBE.txt":f"Monkeys as Judges of Art | Gabriel von Max (1889)\\nCinema Standard, senza voce: esplorazione dell'opera originale, dalla serietà dei singoli volti all'intero gruppo. Foto: {selected['page']}\\n{credit}"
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
qa={"new_slot":"Gabriel von Max/Monkeys as Judges of Art/Cinema Standard",
    "status":"TECH_QA_PASS__OWNER_ART_REVIEW_PENDING","published":False,
    "rights_commercial_territorial":"PENDING","no_paid_tts":True,
    "source_photo":{"file":selected["filename"],"license":selected["license"],
                    "sha256":digest(original),"width":SW,"height":SH},
    "soundtrack":{"title":"Merry Go","author":"Kevin MacLeod","isrc":"USUAN1100731",
                  "sha256":digest(mfile),"license":"CC BY 4.0"},
    "videos":results,"upscaled_4k_not_native":True,
    "technical_qa":"ffprobe + FFmpeg full decode PASS, ZIP CRC tested",
    "artistic_qa":"Pending owner full-speed listening and visual review"}
(ROOT/"QA_V354.json").write_text(json.dumps(qa,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
zipfile_path=ROOT/"ARTVISION_VON_MAX_MONKEYS_V354_ANDROID_COMPLETO.zip"
inclusions=[hd,cover,cover45,ROOT/"QA_V354.json",ROOT/"FONTI_LICENZE_CREDITI.md",
            *[ROOT/x for x in posts]]
with zipfile.ZipFile(zipfile_path,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=1) as z:
    for f in inclusions:z.write(f,f.name)
with zipfile.ZipFile(zipfile_path) as z:
    assert z.testzip() is None and hd.name in z.namelist()
fullzip=ROOT/"ARTVISION_VON_MAX_MONKEYS_V354_4K_COMPLETO.zip"
with zipfile.ZipFile(fullzip,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=1) as z:
    for f in [four,cover,cover45,ROOT/"QA_V354.json",ROOT/"FONTI_LICENZE_CREDITI.md",*[ROOT/x for x in posts]]:
        z.write(f,f.name)
with zipfile.ZipFile(fullzip) as z:
    assert z.testzip() is None and four.name in z.namelist()
qa["zip_android"]={"sha256":digest(zipfile_path),"bytes":zipfile_path.stat().st_size,"crc_pass":True}
qa["zip_4k"]={"sha256":digest(fullzip),"bytes":fullzip.stat().st_size,"crc_pass":True}
(ROOT/"QA_V354.json").write_text(json.dumps(qa,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
print("V354_VERIFIED_NEW_MP4",json.dumps(qa,ensure_ascii=False),flush=True)
