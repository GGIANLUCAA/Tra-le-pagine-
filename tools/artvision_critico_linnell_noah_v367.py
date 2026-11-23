#!/usr/bin/env python3
"""ArtVision Critico V367: John Linnell, Noah: The Eve of the Deluge (1848), new Standard Critico.

Phases:
  preflight: verify exact The Cleveland Museum of Art 1972.119 original photographic SHA256 and licensed recorded music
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
CONFIG=ROOT/"config"/"artvision_critico_linnell_noah_v367.json"
CONF=json.loads(CONFIG.read_text(encoding="utf-8"))
ART=CONF["artwork"]; VOICE=CONF["voice"];MUSIC=CONF["music"]
WORK=Path("output/artvision_linnell_noah_critico_v367")
ASSET=WORK/"assets"; TTS=WORK/"voice";DELIVER=WORK/"deliver"
for folder in (ASSET,TTS,DELIVER):folder.mkdir(parents=True,exist_ok=True)
UA="ArtVisionCriticoV367/1.0 (GitHub GGIANLUCAA/Tra-le-pagine-; verified museum research)"
session=requests.Session();session.headers.update({"User-Agent":UA})
FPS=30
MUSIC_TAIL=4.5
# Known owner voice ID from previously confirmed successful V343-V347, compare against secret.
OWNER_MARCO_ID="tkjyl8Joo8r3RALgNJDV"
VOICE_ARTIFACT_NAME="ARTVISION_LINNELL_NOAH_V367_ONE_VOICE"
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
    # Cleveland Museum of Art Open Access - exact accession CC0 photo of original wide landscape canvas.
    import urllib.parse
    query=urllib.parse.urlencode({"q":ART["title"],"limit":100,"has_image":1})
    api="https://openaccess-api.clevelandart.org/api/artworks/?"+query
    result=session.get(api,timeout=45)
    result.raise_for_status()
    matches=[x for x in result.json().get("data",[]) if x.get("accession_number")==ART["accession"]]
    assert len(matches)==1,"BLOCKED_CMA_ACCESSION_NOT_FOUND"
    rec=matches[0]
    assert rec.get("share_license_status")=="CC0","BLOCKED_CMA_RIGHTS_NOT_CC0"
    # Exact accession + curator artist are stronger than catalogue title punctuation/casing.
    museum_title=str(rec.get("title") or "")
    canonical=lambda x:"".join(c for c in x.casefold() if c.isalnum())
    if canonical(museum_title)!=canonical(ART["title"]):
        # Official collection can store title abbreviated or typographically styled;
        # reject a different subject, never silently switch source.
        if not all(q in canonical(museum_title) for q in ("noah","deluge")):
            raise RuntimeError(f"BLOCKED_CMA_WRONG_SUBJECT_1972_119: {museum_title!r}")
    print("CMA_EXACT_ACCESSION_TITLE_CONFIRMED",ART["accession"],repr(museum_title),flush=True)
    assert "John Linnell" in str(rec.get("creators",[])),"BLOCKED_CMA_WRONG_ARTIST"
    ims=rec.get("images") or {}
    candidates=[(ims.get(k) or {}).get("url") for k in ("print","full","web")]
    candidates=[u for u in candidates if u and u.startswith("https://openaccess-cdn.clevelandart.org/")]
    candidates.append("https://openaccess-cdn.clevelandart.org/"+ART["accession"]+"/"+ART["accession"]+"_print.jpg")
    raw=None; used_url=None;errors=[]
    from io import BytesIO
    for u in list(dict.fromkeys(candidates)):
        try:
            b=get(u,450000,timeout=65)
            with Image.open(BytesIO(b)) as im:
                w,h=im.size
                assert im.format=="JPEG","Not a JPEG"
                assert min(w,h)>=1650,"Museum image too small for genuine detail"
                assert 1.35<=w/h<=1.72,"Wrong full horizontal landscape aspect"
                assert np.asarray(im.convert("RGB")).std()>20,"Image has insufficient detail"
            raw=b;used_url=u;break
        except Exception as e:
            errors.append(u[:70]+": "+str(e)[:130])
    if raw is None:raise RuntimeError("BLOCKED_CMA_VERIFIED_IMAGE_UNAVAILABLE: "+" | ".join(errors))
    original=ASSET/"ORIGINAL_CLEVELAND_1972_119_CC0.jpg"
    original.write_bytes(raw)
    audio=get(MUSIC["official_url"],300000,timeout=65)
    music=ASSET/SCORE_BASENAME;music.write_bytes(audio)
    p=probe(music)
    assert any(x.get("codec_name")=="mp3" for x in p["streams"]),"Music not recorded MP3"
    assert float(p["format"]["duration"])>=70,"Music too short"
    info={"verified":True,
      "source":{"object":"1972.119","museum":ART["museum"],"accession":ART["accession"],
        "image_url":used_url,"reference":ART["source_page"],
        "photo_license":"CC0 — Cleveland Museum of Art Open Access",
        "photo_credit":"The Cleveland Museum of Art",
        "w":w,"h":h,"bytes":len(raw),"sha256":sha(raw),"object_url":ART["object_url"]},
      "music":{"url":MUSIC["official_url"],"isrc":MUSIC["isrc"],"license":MUSIC["license"],
        "title":MUSIC["title"],"sha256":sha(audio),"bytes":len(audio),
        "duration":float(p["format"]["duration"])},
      "no_paid_calls_in_preflight":True,
      "variant":"NEW John Linnell 1848 unique first Critico Standard V367; prior videos untouched",
      "sources":{"museum":ART["object_url"],"score_license":MUSIC["source"]}}
    dump(ASSET/"PREFLIGHT.json",info)
    print("V367_LINNELL_NOAH_PREFLIGHT_PASS",w,h,len(raw),sha(raw),used_url,flush=True)
    return info

def one_voice():
    if not (ASSET/"PREFLIGHT.json").exists():raise RuntimeError("Artwork+music must pass first")
    info=json.loads((ASSET/"PREFLIGHT.json").read_text())
    assert info["verified"] and info["source"]["object"]=="1972.119"
    key=os.getenv("ELEVENLABS_API_KEY","")
    vid=os.getenv("OWNER_MARCO_VOICE_ID","")
    if not key or vid!=OWNER_MARCO_ID:raise RuntimeError("Owner Eleven key or voice ID missing/mismatch: ZERO paid calls")
    if (TTS/"MARCO_ROMEO_V367_ONE_TAKE.mp3").exists():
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
        raise RuntimeError("V367 voice artifact already exists: NO SECOND TTS POST")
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
    print("V367_BEGIN_EXACTLY_ONE_ELEVEN_POST",len(actual_text),"characters",flush=True)
    # CRITICAL: never retry this POST after any timeout/unknown charge.
    try:
        data=call(f"/v1/text-to-speech/{vid}/with-timestamps?output_format=mp3_44100_128",
                  {"text":actual_text,"model_id":"eleven_v4","language_code":"it",
                   "voice_settings":{"stability":VOICE["stability"],"similarity_boost":VOICE["similarity_boost"]}})
    except Exception as e:
        print("V367_TTS_UNKNOWN_CHARGE_NO_AUTORETRY",type(e).__name__,str(e)[:140],flush=True)
        raise
    binary=base64.b64decode(data.get("audio_base64",""),validate=True)
    if len(binary)<10000:raise RuntimeError("Output unavailable AFTER POST; no second request")
    path=TTS/"MARCO_ROMEO_V367_ONE_TAKE.mp3";path.write_bytes(binary)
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
    print("V367_VOICE_READY_ONE_TAKE",json.dumps(report,ensure_ascii=False),flush=True)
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
    voice=probe(TTS/"MARCO_ROMEO_V367_ONE_TAKE.mp3")
    duration=float(voice["format"]["duration"])
    if not (times[0]>=0 and times[-1]<duration-2):
        raise RuntimeError(f"Bad timing relative to duration: {times}, {duration}")
    return times,duration

def pace_without_revoicing(voice_mp3, original_starts, dest):
    """Insert only measured quiet pauses in the ORIGINAL one-take audio; no TTS regenerate.
    This is an audible pacing edit, not synthesized breaths or a new performance."""
    import wave
    decoded=dest/"ONE_TAKE_DECODED_TEMP.wav"
    run(["ffmpeg","-hide_banner","-v","error","-y","-i",str(voice_mp3),
        "-ar","44100","-ac","1","-c:a","pcm_s16le",str(decoded)])
    with wave.open(str(decoded),"rb") as f:
        sr=f.getframerate(); ch=f.getnchannels(); samp=f.getsampwidth()
        pcm=np.frombuffer(f.readframes(f.getnframes()),dtype="<i2").copy()
    decoded.unlink()
    if sr!=44100 or ch!=1 or samp!=2:raise RuntimeError("PACING_CODEC_MISMATCH")
    # Deliberately uneven conversational pauses after paragraph boundaries.
    requests=[0.0,0.29,0.55,0.37,0.22,0.57]
    p90=max(100.,float(np.percentile(np.abs(pcm.astype(np.float32)),90)))
    intervals=[]; edits=[];cursor=0;shift=0.
    new_starts=[float(original_starts[0])]
    for i in range(1,len(original_starts)):
        boundary=float(original_starts[i])
        best=None
        # Find a naturally quiet point BEFORE the next paragraph starts.
        start=max(cursor+sr//5,int((boundary-.48)*sr))
        end=min(len(pcm)-sr//20,int((boundary-.045)*sr))
        for sample in range(start,end,max(220,sr//70)):
            left=max(0,sample-sr//65);right=min(len(pcm),sample+sr//65)
            rms=float(np.sqrt(np.mean(pcm[left:right].astype(np.float64)**2)))
            if best is None or rms<best[0]:best=(rms,sample)
        pause=float(requests[i])
        if best is None or best[0]>p90*.45:
            pause=0.
            sample=max(cursor,min(len(pcm),int((boundary-.10)*sr)))
        else:sample=best[1]
        intervals.append(pcm[cursor:sample])
        if pause>0:
            intervals.append(np.zeros(int(sr*pause),dtype=np.int16))
        cursor=sample
        shift+=pause
        new_starts.append(boundary+shift)
        edits.append({"before_paragraph":i+1,"pause_inserted_seconds":pause,
                      "splice_rms_vs_p90":round((best[0]/p90 if best else 1.),3)})
    intervals.append(pcm[cursor:])
    new_samples=np.concatenate(intervals)
    voice_out=dest/"VOCE_MARCO_ROMEO_CADENZA_EDIT.wav"
    with wave.open(str(voice_out),"wb") as f:
        f.setnchannels(1);f.setsampwidth(2);f.setframerate(sr)
        f.writeframes(new_samples.tobytes())
    new_duration=len(new_samples)/sr
    if not all(x<y for x,y in zip(new_starts,new_starts[1:])):
        raise RuntimeError("PACING_ALIGNMENT_NOT_MONOTONIC")
    if new_duration<=0 or new_duration>120 or shift>3.0:
        raise RuntimeError("PACING_DURATION_OUT_OF_RANGE")
    dump(dest/"REPORT_PAUSE_E_CADENZA.json",{
      "original_voice_sha256":sha(voice_mp3.read_bytes()),
      "paced_voice_sha256":sha(voice_out.read_bytes()),
      "voice_only_pacing_edit":True,"no_synthetic_breaths_or_new_performance":True,
      "inserted_total_seconds":round(shift,3),"edits":edits,
      "speech_start_times_adjusted":new_starts,
      "audio_duration_seconds":round(new_duration,3),
      "no_extra_api_charge_for_edit":True})
    return voice_out,new_starts,new_duration,edits

def val(p,whole):return [whole if z is None else z for z in p]
def eased(p):
    p=max(0.,min(1.,p));return p*p*(3-2*p)
def render(mode):
    w,h=(1080,1920) if mode=="hd" else (2160,3840)
    preflight=json.loads((ASSET/"PREFLIGHT.json").read_text())
    vreport=json.loads((TTS/"VOICE_REPORT.json").read_text())
    orig=ASSET/"ORIGINAL_CLEVELAND_1972_119_CC0.jpg";music=ASSET/SCORE_BASENAME
    wav=TTS/"MARCO_ROMEO_V367_ONE_TAKE.mp3"
    assert all(p.is_file() for p in (orig,music,wav))
    assert sha(orig.read_bytes())==preflight["source"]["sha256"]
    assert sha(music.read_bytes())==preflight["music"]["sha256"]
    assert sha(wav.read_bytes())==vreport["audio_sha256"]
    src=cv2.imread(str(orig),cv2.IMREAD_COLOR)
    assert src is not None and (src.shape[1],src.shape[0])==(preflight["source"]["w"],preflight["source"]["h"])
    ih,iw=src.shape[:2];fill=max(w/iw,h/ih);fit=min(w/iw,h/ih);whole=fit/fill
    cam=CONF["directing_visuals"]
    times,dur=word_timing()
    place=DELIVER/mode;place.mkdir(parents=True,exist_ok=True)
    paced_wav,times,dur,pacing_edits=pace_without_revoicing(wav,times,place)
    # The camera uses the ACTUAL adjusted voice paragraph onsets, not equal-time template.
    # Audio starts with a 0.3 sec lead and ends with 4.5s musical air.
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
        lines=[("NOAH: THE EVE",title_f,ty),("OF THE DELUGE",title_f,ty+round(70*style_scale)),("JOHN LINNELL",artist_f,ty+round(160*style_scale))]
        bx=[]
        for string,font,y in lines:
            span=d.textbbox((0,0),string,font=font)
            width=span[2]-span[0]
            if width>w*.76:
                font=ImageFont.truetype(title_font if string.startswith("NOAH: THE EVE") or string.startswith("OF THE DELUGE") else artist_font,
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
        yline=int(ty+132*style_scale)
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
        for t,font in [("NOAH: THE EVE",ff),("OF THE DELUGE",ff),("JOHN LINNELL",fa)]:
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
    mp4=place/f"LINNELL_NOAH_CRITICO_V367_{'4K' if mode=='4k' else 'FULLHD'}.mp4"
    silent=place/"V367_SILENT_INTERMEDIATE.mp4"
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
    af=f"[0:a]adelay=300|300,volume=1.0,loudnorm=I=-16:TP=-2.0:LRA=8[v];[1:a]atrim=duration={total},asetpts=PTS-STARTPTS,loudnorm=I=-42:TP=-8:LRA=12,afade=t=in:st=0:d=1.0,afade=t=out:st={max(0,total-3.2)}:d=3.2[m];[m][v]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,alimiter=limit=.9[a]"
    run(["ffmpeg","-hide_banner","-v","error","-y","-i",str(paced_wav),"-stream_loop","-1","-i",str(music),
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
    contact_img.save(place/"V367_QA_CONTACT.jpg",quality=93)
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
    refs=f"""ARTVISION CRITICO V367 — ORIGINAL JOHN LINNELL LANDSCAPE
Noah: The Eve of the Deluge, 1848, John Linnell (1792–1882).
Oil on canvas, 146 x 221 cm unframed, Cleveland Museum of Art accession 1972.119.
Museum collection record, accurate attribution and CC0 license: {ART['object_url']}
Authentic verified source photographic file: {preflight['source']['image_url']}
Cleveland Museum of Art Open Access CC0 photograph; exact object accession 1972.119 validated via official API.
Original pixels: {iw} x {ih}; JPEG source SHA256 {preflight['source']['sha256']}.
Context reference: the official Cleveland Museum article notes Linnell mixing biblical narrative, Milton's Paradise Lost, and observed English landscape.
Original music: "Lightless Dawn" Kevin MacLeod (incompetech.com), ISRC USUAN1100655.
Music licensed CC BY 4.0; composer page: {MUSIC['source']}, recorded music SHA256 {preflight['music']['sha256']}.
Attribution REQUIRED: "Lightless Dawn" Kevin MacLeod (incompetech.com). Licensed under Creative Commons: By Attribution 4.0 License https://creativecommons.org/licenses/by/4.0/
Voice: Italian ElevenLabs eleven_v4 Marco Romeo, one authorized paid take only, SHA256 {vreport['audio_sha256']}.
No false painterly content; no AI repaint. Six organically paced sequences aligned with voice paragraphs and gentle editor-only silence additions.
The original English painting title and John Linnell name repeat identically at intro and outro (Critico V2).
Private QA delivery. Owner artistic approval pending; no automatic posting or monetization.
"""
    (place/"FONTI_LICENZE_E_CREDITI.md").write_text(refs,encoding="utf-8")
    posts={
      "FACEBOOK":"Non sta ancora piovendo. Ma sopra questa valle, il cielo sembra sul punto di crollare. Una fila di animali si avvicina all'arca, mentre le figure umane diventano minuscole. John Linnell, Noah: The Eve of the Deluge (1848), Cleveland Museum of Art.",
      "INSTAGRAM":"Una luce bellissima, un cielo minaccioso. Nel dipinto di John Linnell l'evento più drammatico deve ancora accadere: Noah: The Eve of the Deluge, 1848. #ArtVision #JohnLinnell #StoriaDellArte",
      "TIKTOK":"Guarda il cielo. Poi cerca la fila degli animali. È la sera PRIMA del diluvio: John Linnell, 1848. #ArtTok #Arte #Dipinti",
      "YOUTUBE":"Noah: The Eve of the Deluge — John Linnell | ArtVision Critico d'Arte Standard. Prima della tempesta, la piccola umanità attende sotto un cielo immenso, in un originale dipinto del 1848 al Cleveland Museum of Art."
    }
    for plat,body in posts.items():
        (place/f"POST_{plat}.txt").write_text(body+"\\n\\nMusica: Lightless Dawn — Kevin MacLeod (incompetech.com), CC BY 4.0. Immagine: The Cleveland Museum of Art, Open Access CC0. Non pubblicato automaticamente.\\n",encoding="utf-8")
    report={"title":ART["title"],"artist":ART["artist"],"year":"1848","format":"Critico d'Arte Standard V367, separate from Cinema",
     "status":"TECH_QA_PASS_OWNER_ARTISTIC_REVIEW_PENDING","format_out":mode,"source_sha256":preflight["source"]["sha256"],
     "source_pixels":[iw,ih],"video_pixels":[w,h],"total":total,"voice_dur":dur,"music_isrc":MUSIC["isrc"],
     "single_voice_sha256":vreport["audio_sha256"],"paced_voice_sha256":sha(paced_wav.read_bytes()),"voice_from_verified_one_post":True,"editorial_pauses_seconds":round(sum(x["pause_inserted_seconds"] for x in pacing_edits),3),"zero_extra_tts_posts_on_pacing_edit":True,
     "paragraph_onset_times_actual":vtimes,"number_shots":len(cam),"zero_ghost_fade":True,"voice_loudnorm_target_LUFS":-16,"music_loudnorm_target_LUFS":-42,"gain_gap_lu_target":26,"actual_audio_must_be_measured":True,
     "identical_intro_outro_overlay":True,"original_painting_only":True,
     "full_ffmpeg_decode":"PASS","video_sha256":sha(mp4.read_bytes()),
     "video_bytes":mp4.stat().st_size,"original_art_not_regenerated":True,
     "owner_approved":False,"published":False,"licensed_for_all_uses":False}
    dump(place/"QA_V367.json",report)
    zp=place/f"ARTVISION_LINNELL_NOAH_CRITICO_V367_{mode.upper()}_COMPLETO.zip"
    with zipfile.ZipFile(zp,"w",zipfile.ZIP_DEFLATED,compresslevel=2) as z:
        for p in place.iterdir():
            if p.is_file() and p!=zp and p.name!="ENCODING_LOG.txt":
                z.write(p,p.name)
    with zipfile.ZipFile(zp) as z:assert z.testzip() is None,"ZIP CRC failed"
    print("V367_VIDEO_COMPLETE",mode,mp4,mp4.stat().st_size,sha(mp4.read_bytes()),total,flush=True)
    print("V367_PACKAGE_COMPLETE",zp,zp.stat().st_size,flush=True)

if __name__=="__main__":
    par=argparse.ArgumentParser()
    par.add_argument("--phase",required=True,choices=["preflight","voice","render"])
    par.add_argument("--mode",choices=["hd","4k"],default="hd")
    x=par.parse_args()
    if x.phase=="preflight":preflight()
    elif x.phase=="voice":one_voice()
    else:render(x.mode)
