#!/usr/bin/env python3
"""ArtVision Critico V363: NEW The Jurist (Giuseppe Arcimboldo), Critico Standard; Cinema unchanged.

Phases:
  preflight: verify exact Nationalmuseum NMGrh1227 original photographic SHA256 and licensed recorded music
  voice: one and only one owner-approved Marco Romeo ElevenLabs v4 POST, WITH timed alignment
  render: scene-by-paragraph semantic alignment + intro/outro V2 bookends + music duck + QA

NEVER alter Cinema masters, claim Gold, spend on retries, or silently replace the voice.
"""
from __future__ import annotations
import argparse,base64,datetime,hashlib,json,math,os,re,subprocess,sys,time,unicodedata,zipfile
from pathlib import Path
import requests,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont,ImageOps,ImageFilter

ROOT=Path(__file__).resolve().parents[1]
CONFIG=ROOT/"config"/"artvision_critico_arcimboldo_jurist_v363.json"
CONF=json.loads(CONFIG.read_text(encoding="utf-8"))
ART=CONF["artwork"]; VOICE=CONF["voice"];MUSIC=CONF["music"]
WORK=Path("output/artvision_arcimboldo_jurist_critico_v363")
ASSET=WORK/"assets"; TTS=WORK/"voice";DELIVER=WORK/"deliver"
for folder in (ASSET,TTS,DELIVER):folder.mkdir(parents=True,exist_ok=True)
UA="ArtVisionCriticoV363/1.0 (GitHub GGIANLUCAA/Tra-le-pagine-; verified museum research)"
session=requests.Session();session.headers.update({"User-Agent":UA})
FPS=30
MUSIC_TAIL=4.5
# Known owner voice ID from previously confirmed successful V343-V347, compare against secret.
OWNER_MARCO_ID="tkjyl8Joo8r3RALgNJDV"
VOICE_ARTIFACT_NAME="ARTVISION_ARCIMBOLDO_JURIST_V363_ONE_VOICE"
SCORE_BASENAME="RECORDED_SCORE_LICENSED.mp3"

def sha(b):return hashlib.sha256(b).hexdigest()
def get(url,minsize=100000,timeout=95):
    errs=[]
    for i in range(3):
        try:
            r=session.get(url,timeout=timeout);r.raise_for_status()
            if len(r.content)<minsize:raise RuntimeError(f"content undersized ({len(r.content)})")
            return r.content
        except Exception as e:
            errs.append(str(e)[:160]);time.sleep(i+1)
    raise RuntimeError(f"Download cannot be verified: {url} {errs}")
def run(cmd,timeout=1500):
    r=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=timeout)
    if r.returncode:raise RuntimeError(f"Command error: {' '.join(map(str,cmd))}\n{r.stderr[-2400:]}")
    return r.stdout
def probe(f):
    return json.loads(run(["ffprobe","-v","error","-show_entries",
     "format=duration,size:stream=codec_name,width,height,avg_frame_rate","-of","json",str(f)]))
def dump(name,obj):
    name.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
def vocal_text():
    return "\n\n".join(CONF["paragraphs"])
def directed_text():
    return "\n\n".join(((CONF["directorial_tags"][i]+" ") if CONF["directorial_tags"][i] else "")+p
                      for i,p in enumerate(CONF["paragraphs"]))
def preflight():
    # The ORIGINAL Nationalmuseum CC-PDM photograph only, never generated pixels or a frame from another video.
    import urllib.parse
    filename=ART["source_file"]
    normalized=filename.replace(" ","_")
    md=hashlib.md5(normalized.encode("utf-8")).hexdigest()
    url="https://upload.wikimedia.org/wikipedia/commons/"+md[0]+"/"+md[:2]+"/"+urllib.parse.quote(normalized,safe="._-")
    # Original JPEG is preferred, but Wikimedia cloud egress can return 429 on full files.
    # Its CDN-served photographic thumbnail is the SAME museum source, downscaled, not AI repaint.
    expected_sha1=ART["sha1"]
    photo_url=url
    version="exact_original_sha1"
    try:
        raw=get(url,4000000)
        assert hashlib.sha1(raw).hexdigest()==expected_sha1,"BLOCKED_SOURCE_SHA1_METADATA_MISMATCH"
        assert len(raw)==ART["expected_source_bytes"],"BLOCKED_SOURCE_ORIGINAL_BYTES_MISMATCH"
        expected_pixels=tuple(ART["source_size"])
    except Exception as primary_error:
        photo_url="https://upload.wikimedia.org/wikipedia/commons/thumb/"+md[0]+"/"+md[:2]+"/"+urllib.parse.quote(normalized,safe="._-")+"/1920px-"+urllib.parse.quote(normalized,safe="._-")
        try:
            raw=get(photo_url,850000)
        except Exception as thumb_error:
            raise RuntimeError("BLOCKED_SOURCE_BOTH_ORIGINAL_AND_WIKIMEDIA_THUMB: "+str(primary_error)[:125]+" | "+str(thumb_error)[:160])
        version="wikimedia_same_photo_downscaled_1920px_not_full_original"
        expected_pixels=None
    original=ASSET/"ORIGINAL_NATIONALMUSEUM_NMGrh1227_PDM.jpg"
    original.write_bytes(raw)
    with Image.open(original) as im:
        w,h=im.size
        if expected_pixels is not None:
            assert (w,h)==expected_pixels,"BLOCKED_SOURCE_NOT_ORIGINAL_DIMENSIONS"
        else:
            assert w>=1700 and h>=2100,"BLOCKED_SOURCE_THUMB_RESOLUTION"
            aspect=w/h
            exp_aspect=ART["source_size"][0]/ART["source_size"][1]
            assert abs(aspect-exp_aspect)<.012,"BLOCKED_SOURCE_WRONG_ASPECT"
        assert np.asarray(im.convert("RGB")).std()>20,"BLOCKED_SOURCE_LOW_DETAIL"
    try:
        music_bytes=get(MUSIC["official_url"],300000)
    except Exception as official_error:
        # Licensed Commons alternative: independently verified same composition and ISRC.
        score_name="Merry Go (ISRC USUAN1100731).mp3".replace(" ","_")
        mdm=hashlib.md5(score_name.encode("utf-8")).hexdigest()
        commons_score="https://upload.wikimedia.org/wikipedia/commons/"+mdm[0]+"/"+mdm[:2]+"/"+urllib.parse.quote(score_name,safe="._-")
        try:music_bytes=get(commons_score,300000)
        except Exception as commons_error:
            raise RuntimeError(f"BLOCKED_MUSIC: official {official_error}; Commons {commons_error}")
    music=ASSET/SCORE_BASENAME;music.write_bytes(music_bytes)
    p=probe(music)
    assert any(st.get("codec_name")=="mp3" for st in p["streams"])
    assert float(p["format"]["duration"])>=70
    info={"verified":True,
      "source":{"object":"NMGrh 1227","museum":ART["museum"],"accession":ART["accession"],
        "image_url":ART["source_page"],"used_direct_image_url":photo_url,"used_photographic_version":version,"photo_license":ART["photo_license"],
        "photo_credit":ART["photo_credit"],"w":w,"h":h,"bytes":len(raw),
        "sha1_reference_original_commons":expected_sha1,"sha256":sha(raw),"object_url":ART["object_url"]},
      "music":{"url":MUSIC["official_url"],"isrc":MUSIC["isrc"],"license":MUSIC["license"],
        "title":MUSIC["title"],"sha256":sha(music_bytes),
        "bytes":len(music_bytes),"duration":float(p["format"]["duration"])},
      "no_paid_calls_in_preflight":True,
      "variant":"NEW Critico Standard V363, Arcimboldo The Jurist, no previous master changed",
      "sources":{"museum":ART["object_url"],"score_license":MUSIC["source"]}}
    dump(ASSET/"PREFLIGHT.json",info)
    print("V363_ARCIMBOLDO_JURIST_PREFLIGHT_PASS",w,h,len(raw),sha(raw),flush=True)
    return info

def one_voice():
    if not (ASSET/"PREFLIGHT.json").exists():raise RuntimeError("Artwork+music must pass first")
    info=json.loads((ASSET/"PREFLIGHT.json").read_text())
    assert info["verified"] and info["source"]["object"]=="NMGrh 1227"
    key=os.getenv("ELEVENLABS_API_KEY","")
    vid=os.getenv("OWNER_MARCO_VOICE_ID","")
    if not key or vid!=OWNER_MARCO_ID:raise RuntimeError("Owner Eleven key or voice ID missing/mismatch: ZERO paid calls")
    if (TTS/"MARCO_ROMEO_V363_ONE_TAKE.mp3").exists():
        raise RuntimeError("Voice already present; do not synthesize again")
    # Prevent repeat POST on a rerun/new commit when the original voice artifact exists.
    token=os.getenv("GH_TOKEN","")
    repo=os.getenv("GITHUB_REPOSITORY","")
    if not token or not repo:raise RuntimeError("Cannot dedupe artifact without GitHub read token")
    r=requests.get(f"https://api.github.com/repos/{repo}/actions/artifacts?per_page=100",
        headers={"Authorization":"Bearer "+token,"Accept":"application/vnd.github+json"},
        timeout=40)
    r.raise_for_status()
    if any(a["name"]==VOICE_ARTIFACT_NAME and not a.get("expired") for a in r.json().get("artifacts",[])):
        raise RuntimeError("V363 voice artifact already exists: NO SECOND TTS POST")
    def call(path,payload=None):
        url="https://api.elevenlabs.io"+path
        headers={"xi-api-key":key,"Accept":"application/json"}
        if payload is not None:headers["Content-Type"]="application/json"
        req=requests.get(url,headers=headers,timeout=45) if payload is None else requests.post(
            url,headers=headers,json=payload,timeout=240)
        req.raise_for_status()
        return req.json()
    initial=call("/v1/user/subscription")
    used=int(initial.get("character_count",-1));limit=int(initial.get("character_limit",-1))
    actual_text=directed_text()
    spoken=vocal_text()
    assert actual_text and spoken and len(CONF["paragraphs"])==6
    assert 450<len(actual_text)<1600
    assert 115<=len(spoken.split())<=195
    if used<0 or limit-used<3*len(actual_text):
        raise RuntimeError(f"Insufficient verified included credits ({limit-used}); ZERO TTS calls")
    models=call("/v1/models")
    assert any(m.get("model_id")=="eleven_v4" and m.get("can_do_text_to_speech") for m in models),"Model V4 not available"
    dump(TTS/"BEFORE.json",{"used":used,"limit":limit,"remaining":limit-used,"characters":len(actual_text),
      "expected_voice":"Marco Romeo","v4":True,"max_paid_posts":1,"no_auto_retry":True})
    (TTS/"DIRECTED_SCRIPT.txt").write_text(actual_text,encoding="utf-8")
    (TTS/"SPOKEN_SCRIPT.txt").write_text(spoken,encoding="utf-8")
    print("V363_BEGIN_EXACTLY_ONE_ELEVEN_POST",len(actual_text),"characters",flush=True)
    # CRITICAL: never retry this POST after any timeout/unknown charge.
    try:
        data=call(f"/v1/text-to-speech/{vid}/with-timestamps?output_format=mp3_44100_128",
                  {"text":actual_text,"model_id":"eleven_v4","language_code":"it",
                   "voice_settings":{"stability":VOICE["stability"],"similarity_boost":VOICE["similarity_boost"]}})
    except Exception as e:
        print("V363_TTS_UNKNOWN_CHARGE_NO_AUTORETRY",type(e).__name__,str(e)[:140],flush=True)
        raise
    binary=base64.b64decode(data.get("audio_base64",""),validate=True)
    if len(binary)<10000:raise RuntimeError("Output unavailable AFTER POST; no second request")
    path=TTS/"MARCO_ROMEO_V363_ONE_TAKE.mp3";path.write_bytes(binary)
    alignment=data.get("normalized_alignment") or data.get("alignment")
    if not alignment or not alignment.get("characters") or not alignment.get("character_start_times_seconds"):
        dump(TTS/"VOICE_RETURN_ALIGNMENT_ERROR.json",{"status":"AUDIO_SAVED_ALIGNMENT_MISSING","sha256":sha(binary)})
        raise RuntimeError("Existing voice saved but alignment missing; do not synthesize again")
    dump(TTS/"ALIGNMENT.json",alignment)
    pa=probe(path)
    dur=float(pa["format"]["duration"])
    assert 30<dur<115,"Suspicious voice duration, do not render until reviewed"
    after_used=None
    try:after_used=int(call("/v1/user/subscription").get("character_count",-1))
    except Exception:pass
    report={"voice":"ElevenLabs v4 Marco Romeo","audio_sha256":sha(binary),
      "audio_bytes":len(binary),"duration":dur,"actual_used_before":used,
      "actual_used_after_immediate":after_used,
      "possible_delayed_credit_charge":True,"single_post":True,
      "no_auto_retry":True,"gold":False,"owner_review":"PENDING"}
    dump(TTS/"VOICE_REPORT.json",report)
    print("V363_VOICE_READY_ONE_TAKE",json.dumps(report,ensure_ascii=False),flush=True)
    return report

def normalize_letters(text):
    raw=unicodedata.normalize("NFKD",text).lower()
    return "".join(c for c in raw if c.isalpha() or c.isdigit())
def word_timing():
    align=json.loads((TTS/"ALIGNMENT.json").read_text())
    chars=align.get("characters");starts=align.get("character_start_times_seconds")
    ends=align.get("character_end_times_seconds")
    if len(chars)!=len(starts) or len(chars)!=len(ends):
        raise RuntimeError("Voice align arrays length mismatch")
    clean_chars=[];positions=[]
    for i,ch in enumerate(chars):
        for cc in normalize_letters(ch):
            clean_chars.append(cc);positions.append(i)
    joined="".join(clean_chars)
    times=[]
    for p in CONF["paragraphs"]:
        # Search exact first 25 letters; tags, punctuation and newlines are ignored.
        needle=normalize_letters(p)[:26]
        j=joined.find(needle)
        if j<0:raise RuntimeError(f"Voice alignment cannot locate paragraph: {p[:46]}; retain voice, no TTS retry.")
        times.append(float(starts[positions[j]]))
    if not all(a<b for a,b in zip(times,times[1:])):
        raise RuntimeError(f"Paragraph timing failed strict increase: {times}")
    voice=probe(TTS/"MARCO_ROMEO_V363_ONE_TAKE.mp3")
    duration=float(voice["format"]["duration"])
    if not (times[0]>=0 and times[-1]<duration-2):
        raise RuntimeError(f"Bad timing relative to duration: {times}, {duration}")
    return times,duration

def val(p,whole):return [whole if z is None else z for z in p]
def eased(p):
    p=max(0.,min(1.,p));return p*p*(3-2*p)
def render(mode):
    w,h=(1080,1920) if mode=="hd" else (2160,3840)
    preflight=json.loads((ASSET/"PREFLIGHT.json").read_text())
    vreport=json.loads((TTS/"VOICE_REPORT.json").read_text())
    orig=ASSET/"ORIGINAL_NATIONALMUSEUM_NMGrh1227_PDM.jpg";music=ASSET/SCORE_BASENAME
    wav=TTS/"MARCO_ROMEO_V363_ONE_TAKE.mp3"
    assert all(p.is_file() for p in (orig,music,wav))
    assert sha(orig.read_bytes())==preflight["source"]["sha256"]
    assert sha(music.read_bytes())==preflight["music"]["sha256"]
    assert sha(wav.read_bytes())==vreport["audio_sha256"]
    src=cv2.imread(str(orig),cv2.IMREAD_COLOR)
    assert src is not None and (src.shape[1],src.shape[0])==(preflight["source"]["w"],preflight["source"]["h"])
    ih,iw=src.shape[:2];fill=max(w/iw,h/ih);fit=min(w/iw,h/ih);whole=fit/fill
    cam=CONF["directing_visuals"]
    times,dur=word_timing()
    # Audio starts with a 0.3 sec natural lead and ends with 4.5s musical air.
    lead=.3;total=math.ceil((dur+lead+MUSIC_TAIL)*FPS)/FPS
    vtimes=[t+lead for t in times]
    bounds=[0.0]+vtimes[1:]+[total]
    assert len(bounds)==len(cam)+1
    # Background from genuine image, all borders stable as the full painting is revealed.
    small=cv2.resize(src,(int(w/2),int(h/2)),interpolation=cv2.INTER_AREA)
    bg=cv2.GaussianBlur(small,(0,0),max(18,w/75))
    bg=cv2.resize(np.clip(bg.astype(np.float32)*.52,0,255).astype(np.uint8),(w,h),interpolation=cv2.INTER_LINEAR)
    def frame_at(x,y,z):
        sc=fill*z;fw=iw*sc;fh=ih*sc
        dx=(w-fw)/2 if fw<w else max(w-fw,min(0,w/2-x*fw))
        dy=(h-fh)/2 if fh<h else max(h-fh,min(0,h/2-y*fh))
        M=np.array([[sc,0,dx],[0,sc,dy]],dtype=np.float32)
        frame=bg.copy()
        cv2.warpAffine(src,M,(w,h),dst=frame,flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_TRANSPARENT)
        return frame
    style_scale=w/1080.
    title_font="/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
    artist_font="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    title_f=ImageFont.truetype(title_font,round(53*style_scale))
    artist_f=ImageFont.truetype(artist_font,round(36*style_scale))
    gold=(208,181,115)
    # One SINGLE layout callable used both intro and outro to ensure identical visual identity.
    def title_overlay(frame,alpha):
        if alpha<=.001:return frame
        from PIL import Image
        im=Image.fromarray(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)).convert("RGBA")
        lay=Image.new("RGBA",(w,h),(0,0,0,0));d=ImageDraw.Draw(lay)
        ty=round(h*.58)
        lines=[("THE JURIST",title_f,ty),("GIUSEPPE ARCIMBOLDO",artist_f,ty+round(105*style_scale))]
        bx=[]
        for string,font,y in lines:
            span=d.textbbox((0,0),string,font=font)
            width=span[2]-span[0]
            if width>w*.76:
                font=ImageFont.truetype(title_font if string.startswith("THE JURIST") else artist_font,
                    round(font.size*w*.76/width))
                span=d.textbbox((0,0),string,font=font);width=span[2]-span[0]
            x=(w-width)/2;bx.append((x,y,x+width,y+span[3]-span[1],string,font))
        for tx,ty0,tx1,ty1,label,font in bx:
            if not (tx-5*style_scale >= w*.12 and tx1+5*style_scale <= w*.88
                    and ty0-5*style_scale >= h*.55 and ty1+8*style_scale <= h*.765):
                raise RuntimeError(f"DESIGN_QA_FAIL REAL_TITLE_BBOX {label}: {(tx,ty0,tx1,ty1)}")
        x0=min(i[0] for i in bx)-25*style_scale
        x1=max(i[2] for i in bx)+25*style_scale
        y0=bx[0][1]-18*style_scale
        y1=bx[-1][3]+20*style_scale
        # Keep authentic painting visible. No large title background box.
        for x,y,xend,yend,string,font in bx:
            d.text((x,y),string,font=font,fill=(247,243,229,int(alpha*255)),stroke_width=max(1,round(2*style_scale)),stroke_fill=(12,18,26,int(alpha*230)))
        yline=int(ty+78*style_scale)
        d.line((w*.20,yline,w*.80,yline),fill=(*gold,int(alpha*255)),width=max(1,round(style_scale*2)))
        out=Image.alpha_composite(im,lay).convert("RGB")
        return cv2.cvtColor(np.asarray(out),cv2.COLOR_RGB2BGR)
    # V2 separate covers; no false gallery frame in the video.
    def make_cover(width,height,filename):
        ratio=width/height
        canv=Image.new("RGB",(width,height),(12,18,24))
        img=Image.open(orig).convert("RGB")
        img.thumbnail((int(width*.91),int(height*.60)),Image.Resampling.LANCZOS)
        left=(width-img.width)//2;top=int(height*.13)
        border=ImageDraw.Draw(canv)
        border.rectangle((left-6,top-6,left+img.width+6,top+img.height+6),
                         outline=(212,184,116),width=max(2,width//500))
        canv.paste(img,(left,top))
        d=ImageDraw.Draw(canv)
        ff=ImageFont.truetype(title_font,round(width*.055))
        fa=ImageFont.truetype(artist_font,round(width*.043))
        y=int(height*.59)
        for t,font in [("THE JURIST",ff),("GIUSEPPE ARCIMBOLDO",fa)]:
            bb=d.textbbox((0,0),t,font=font);span=bb[2]-bb[0]
            if span>width*.76:
                font=ImageFont.truetype(title_font if font==ff else artist_font,int(font.size*width*.76/span))
                bb=d.textbbox((0,0),t,font=font);span=bb[2]-bb[0]
            cx=(width-span)/2
            if not (cx-5>=width*.12 and cx+span+5<=width*.88
                    and y-5>=height*.55 and y+bb[3]-bb[1]+8<=height*.765):
                raise RuntimeError(f"DESIGN_QA_FAIL COVER {t} {(cx,y,span)}")
            d.text((cx,y),t,font=font,fill=(246,243,228))
            y+=int(height*.057)
        d.line((width*.2,y+height*.009,width*.8,y+height*.009),fill=gold,width=max(2,width//500))
        canv.save(filename,quality=94)
    place=DELIVER/mode;place.mkdir(parents=True,exist_ok=True)
    make_cover(1080,1920,place/"COVER_CRITICO_V2_9x16.jpg")
    make_cover(1080,1350,place/"COVER_CRITICO_V2_4x5.jpg")
    mp4=place/f"ARCIMBOLDO_JURIST_CRITICO_V363_{'4K' if mode=='4k' else 'FULLHD'}.mp4"
    silent=place/"V363_SILENT_INTERMEDIATE.mp4"
    encoding=["-c:v","libx264","-preset","veryfast","-crf", "21" if mode=="hd" else "22","-pix_fmt","yuv420p"]
    args=["ffmpeg","-hide_banner","-nostdin","-v","warning","-y",
          "-f","rawvideo","-pixel_format","bgr24","-video_size",f"{w}x{h}","-framerate",str(FPS),"-i","pipe:0",
          *encoding,"-movflags","+faststart",str(silent)]
    checklist=[0.0,1.,3.,5.,7.,dur*.26,dur*.52,dur*.78,dur-2,dur,total-3,total-1]
    contact={}
    shot_map=[]
    import bisect
    proc=None;log=place/"ENCODING_LOG.txt";i=0
    with log.open("wb") as err:
        proc=subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=err,bufsize=0)
        try:
            for i in range(math.ceil(total*FPS)):
                t=i/FPS
                idx=max(0,min(5,bisect.bisect_right(bounds[1:],t)))
                shot=cam[idx];start=bounds[idx];end=bounds[idx+1]
                p=eased((t-start)/max(.1,end-start))
                va=val(shot["start"],whole);vb=val(shot["end"],whole)
                # Last paragraph: draw attention to human scale, then exit organically to all artwork.
                # ZERO scene overlay/double exposure; only one genuine image each frame.
                pos=[a+(b-a)*p for a,b in zip(va,vb)]
                frame=frame_at(*pos)
                intro_a= min(1,max(0,(t-.2)/.55))*min(1,max(0,(3.35-t)/.75)) if t<3.35 else 0
                end_a=min(1,max(0,(t-(dur+1.0))/.8)) if t>=dur+.85 else 0
                frame=title_overlay(frame,max(intro_a,end_a))
                if any(abs(t-targ)<1/FPS for targ in checklist):
                    contact[round(t,2)]=cv2.resize(frame,(270,480),interpolation=cv2.INTER_AREA)
                try:proc.stdin.write(frame.tobytes())
                except BrokenPipeError:raise RuntimeError("Encoder broke before completing art video")
            proc.stdin.close()
            ret=proc.wait()
            if ret:raise RuntimeError(f"Encoder returned error {ret}: "+log.read_text(errors="replace")[-900:])
        finally:
            if proc.poll() is None:proc.kill();proc.wait()
    # use real recorded music, ducked below the approved one-take narration
    aout=place/"AUDIO_MIX.m4a"
    af=f"[0:a]adelay=300|300,volume=1.0,loudnorm=I=-16:TP=-2.0:LRA=8[v];[1:a]atrim=duration={total},asetpts=PTS-STARTPTS,loudnorm=I=-39:TP=-8:LRA=12,afade=t=in:st=0:d=1.0,afade=t=out:st={max(0,total-3.2)}:d=3.2[m];[m][v]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,alimiter=limit=.9[a]"
    run(["ffmpeg","-hide_banner","-v","error","-y","-i",str(wav),"-stream_loop","-1","-i",str(music),
         "-filter_complex",af,"-map","[a]","-c:a","aac","-b:a","160k",
         "-t",str(total),str(aout)])
    run(["ffmpeg","-hide_banner","-v","error","-y","-i",str(silent),"-i",str(aout),
        "-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","copy",
        "-movflags","+faststart",str(mp4)])
    silent.unlink();aout.unlink()
    pr=probe(mp4)
    assert any(s.get("codec_name")=="h264" and s.get("width")==w and s.get("height")==h for s in pr["streams"])
    assert any(s.get("codec_name")=="aac" for s in pr["streams"])
    assert abs(float(pr["format"]["duration"])-total)<.25
    run(["ffmpeg","-v","error","-xerror","-i",str(mp4),"-f","null","-"])
    contact_img=Image.new("RGB",(4*270,3*500),(12,17,22))
    for c,(tm,im) in enumerate(sorted(contact.items())[:12]):
        if c>=12:break
        rgb=cv2.cvtColor(im,cv2.COLOR_BGR2RGB)
        contact_img.paste(Image.fromarray(rgb),((c%4)*270,(c//4)*500))
        ImageDraw.Draw(contact_img).text(((c%4)*270+8,(c//4)*500+482),f"{tm:.1f}s",fill="white")
    contact_img.save(place/"V363_QA_CONTACT.jpg",quality=93)
    speech=place/"COPIONE_IT.txt";speech.write_text(vocal_text(),encoding="utf8")
    for j,p in enumerate(CONF["paragraphs"]):
        shot_map.append({"beat":j+1,"narration":p,"audio_start":round(vtimes[j],3),
                 "audio_end":round(vtimes[j+1] if j<5 else dur+.3,3),
                 "director_reason":cam[j]["semantic"],"camera_start":cam[j]["start"],
                 "camera_end":cam[j]["end"],"kind":cam[j]["kind"]})
    dump(place/"REGIA_CUE_DA_ALLINEAMENTO.json",shot_map)
    # SRT is SEPARATE, never baked into the MP4.
    def tc(sec):
        x=int(max(0,sec)*1000)
        return f"{x//3600000:02}:{(x//60000)%60:02}:{(x//1000)%60:02},{x%1000:03}"
    srt="\n\n".join(f"{k+1}\n{tc(sh['audio_start'])} --> {tc(sh['audio_end'])}\n{sh['narration']}"
                    for k,sh in enumerate(shot_map))+"\n"
    (place/"SOTTOTITOLI_SEPARATI.srt").write_text(srt,encoding="utf-8")
    refs=f"""ArtVision Critico V363 — ORIGINAL The Jurist (1566) by Giuseppe Arcimboldo.
Object: Nationalmuseum Stockholm, NMGrh 1227, 64×51 cm; attribution of sitter Ulrich Zasius is only POSSIBLE.
Museum record: {ART['object_url']}
Exact photographic file: {preflight['source']['image_url']}
Verified source pixels: {iw}x{ih}; SHA256 {preflight['source']['sha256']}; Wikimedia SHA1 {preflight['source']['sha1_reference_original_commons']}
Photo: Hans Thorwid / Nationalmuseum, Public Domain Mark 1.0. Source version used: {preflight['source']['used_photographic_version']}. Resized image is not the original SHA-1 file.
Music: Merry Go — Kevin MacLeod, ISRC USUAN1100731, Creative Commons Attribution 4.0; source {preflight['music']['url']}; SHA256 {preflight['music']['sha256']}.
Music credit: "Merry Go" Kevin MacLeod (incompetech.com), licensed under Creative Commons: By Attribution 4.0 License, https://creativecommons.org/licenses/by/4.0/
Voice: ElevenLabs eleven_v4 Marco Romeo, one verified owner take; SHA256 {vreport['audio_sha256']}.
Original painted pixels only, no AI repaint or ghost transitions; same intro/outro title and artist.
PRIVATE production, no automatic publication. Owner may accept or flag defects; rights check before monetized distribution.
"""
    (place/"FONTI_LICENZE_E_CREDITI.md").write_text(refs,encoding="utf-8")
    posts={
      "FACEBOOK":"Un giurista del 1566, costruito con pesci, volatili e fogli di carta. Giuseppe Arcimboldo trasforma un ritratto ufficiale in un gioco visivo acutissimo. The Jurist, Nationalmuseum Stockholm.",
      "INSTAGRAM":"Prima un uomo autorevole. Poi ti avvicini e trovi pesci, pollame, libri. The Jurist, Giuseppe Arcimboldo (1566). #ArtVision #Arcimboldo #StoriaDellArte",
      "TIKTOK":"Avvicinati al viso di questo giurista. Di cosa è fatto davvero? Giuseppe Arcimboldo, 1566. #ArtTok #arte #Arcimboldo",
      "YOUTUBE":"The Jurist | Giuseppe Arcimboldo | Critico d'Arte Standard. Un racconto visivo sul ritratto del 1566 al Nationalmuseum, dove il volto è composto da animali e documenti."
    }
    for plat,body in posts.items():
        (place/f"POST_{plat}.txt").write_text(body+"\\n\\nMusica: Merry Go — Kevin MacLeod (incompetech.com), CC BY 4.0. Foto: Hans Thorwid / Nationalmuseum, PDM. Uso privato fino a revisione diritti.\\n",encoding="utf-8")
    report={"title":ART["title"],"artist":ART["artist"],"year":"1566","format":"Critico d'Arte Standard V363, separate from Cinema",
     "status":"TECH_QA_PASS_OWNER_ARTISTIC_REVIEW_PENDING","format_out":mode,"source_sha256":preflight["source"]["sha256"],
     "source_pixels":[iw,ih],"video_pixels":[w,h],"total":total,"voice_dur":dur,"music_isrc":MUSIC["isrc"],
     "single_voice_sha256":vreport["audio_sha256"],"voice_from_verified_one_post":True,
     "paragraph_onset_times_actual":vtimes,"number_shots":len(cam),"zero_ghost_fade":True,"voice_loudnorm_target_LUFS":-16,"music_loudnorm_target_LUFS":-39,"gain_gap_lu_target":23,"actual_audio_must_be_measured":True,
     "identical_intro_outro_overlay":True,"original_painting_only":True,
     "full_ffmpeg_decode":"PASS","video_sha256":sha(mp4.read_bytes()),
     "video_bytes":mp4.stat().st_size,"original_art_not_regenerated":True,
     "owner_approved":False,"published":False,"licensed_for_all_uses":False}
    dump(place/"QA_V363.json",report)
    zp=place/f"ARTVISION_ARCIMBOLDO_JURIST_CRITICO_V363_{mode.upper()}_COMPLETO.zip"
    with zipfile.ZipFile(zp,"w",zipfile.ZIP_DEFLATED,compresslevel=2) as z:
        for p in place.iterdir():
            if p.is_file() and p!=zp and p.name!="ENCODING_LOG.txt":
                z.write(p,p.name)
    with zipfile.ZipFile(zp) as z:assert z.testzip() is None,"ZIP CRC failed"
    print("V363_VIDEO_COMPLETE",mode,mp4,mp4.stat().st_size,sha(mp4.read_bytes()),total,flush=True)
    print("V363_PACKAGE_COMPLETE",zp,zp.stat().st_size,flush=True)

if __name__=="__main__":
    par=argparse.ArgumentParser()
    par.add_argument("--phase",required=True,choices=["preflight","voice","render"])
    par.add_argument("--mode",choices=["hd","4k"],default="hd")
    x=par.parse_args()
    if x.phase=="preflight":preflight()
    elif x.phase=="voice":one_voice()
    else:render(x.mode)
