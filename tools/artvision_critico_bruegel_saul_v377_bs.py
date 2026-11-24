#!/usr/bin/env python3
"""One-shot Critico Standard The Suicide of Saul; original reproduction, no approved master changes."""
from __future__ import annotations
import argparse,base64,datetime,hashlib,json,math,os,re,subprocess,sys,time,unicodedata,zipfile
from pathlib import Path
import requests,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont,ImageOps,ImageFilter

ROOT=Path(__file__).resolve().parents[1]
CONFIG=ROOT/"config"/"artvision_critico_bruegel_saul_v377_bs.json"
CONF=json.loads(CONFIG.read_text(encoding="utf-8"))
ART=CONF["artwork"]; VOICE=CONF["voice"];MUSIC=CONF["music"]
WORK=Path("output/artvision_bruegel_saul_critico_v377_bs")
ASSET=WORK/"assets"; TTS=WORK/"voice";DELIVER=WORK/"deliver"
for folder in (ASSET,TTS,DELIVER):folder.mkdir(parents=True,exist_ok=True)
UA="ArtVisionCriticoV377_BS/1.0 (GitHub GGIANLUCAA/Tra-le-pagine-; verified museum research)"
session=requests.Session();session.headers.update({"User-Agent":UA})
FPS=30
MUSIC_TAIL=4.5
# Known owner voice ID from previously confirmed successful V343-V347, compare against secret.
OWNER_MARCO_ID="tkjyl8Joo8r3RALgNJDV"
VOICE_ARTIFACT_NAME="ARTVISION_BRUEGEL_SAUL_V377_BS_ONE_VOICE"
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
    # Strict independent host test. Original Renaissance painting only; no AI or reused MP4 frames.
    import urllib.parse
    from io import BytesIO
    name=ART["source_file"].replace(" ","_")
    md=hashlib.md5(name.encode("utf-8")).hexdigest()
    source_commons="https://upload.wikimedia.org/wikipedia/commons/"+md[0]+"/"+md[:2]+"/"+urllib.parse.quote(name,safe="._-")
    alt_name=ART["secondary_file"].replace(" ","_")
    alt_md=hashlib.md5(alt_name.encode("utf-8")).hexdigest()
    alt_url="https://upload.wikimedia.org/wikipedia/commons/"+alt_md[0]+"/"+alt_md[:2]+"/"+urllib.parse.quote(alt_name,safe="._-")
    candidates=[("Wikimedia KHM exact original",source_commons),("Wikimedia alternate KHM scan",alt_url)]
    raw=None;used="";error_list=[]
    for label,url in candidates:
        try:
            response=session.get(url,timeout=65)
            if response.status_code==429: raise RuntimeError("WIKIMEDIA_RATE_LIMIT_STOP_NO_RETRY")
            response.raise_for_status()
            b=response.content
            assert len(b)>=450000,"JPEG insufficient bytes"
            with Image.open(BytesIO(b)) as im:
                w,h=im.size
                assert im.format=="JPEG","Source must be actual JPEG"
                assert w>=3000 and h>=1800,"No real HD photographic detail"
                assert 1.63<w/h<1.67,"Wrong museum-object aspect"
                if label=="Wikimedia KHM exact original": assert hashlib.sha1(b).hexdigest()==ART["source_sha1"],"Unexpected original bytes"
                assert np.asarray(im.convert("RGB")).std()>20,"Invalid image variance"
            raw=b;used=url;break
        except Exception as e:
            error_list.append(label+": "+repr(e)[:170])
            if "RATE_LIMIT_STOP" in str(e): break
    if raw is None:raise RuntimeError("BLOCKED_TWO_INDEPENDENT_SOURCES: "+" | ".join(error_list))
    source=ASSET/"ORIGINAL_GG_1011_PD.jpg";source.write_bytes(raw)
    score_b=get(MUSIC["official_url"],300000)
    score=ASSET/SCORE_BASENAME;score.write_bytes(score_b)
    info={"verified":True,
       "source":{"object":"GG_1011","museum":ART["museum"],"accession":ART["accession"],
         "object_url":ART["object_url"],"image_url":used,"license":ART["photo_license"],
         "photo_evidence":[ART["source_page"],ART["secondary_page"]],
         "w":w,"h":h,"bytes":len(raw),"sha256":sha(raw)},
       "music":{"url":MUSIC["official_url"],"isrc":MUSIC["isrc"],"license":MUSIC["license"],
         "title":MUSIC["title"],"sha256":sha(score_b),"bytes":len(score_b),
         "duration":float(probe(score)["format"]["duration"])},
       "no_paid_calls_in_preflight":True,"no_auto_publication":True,
       "territorial_commercial_use":"PENDING","variant":"NEW Critico Standard V377_BS unique owner selected",
       "sources":{"museum":ART["object_url"],"score_license":MUSIC["source"]}}
    assert info["music"]["duration"]>=70
    dump(ASSET/"PREFLIGHT.json",info)
    print("BRUEGEL_SAUL_V377_BS_PREFLIGHT_PASS",w,h,len(raw),sha(raw),used,flush=True)
    return info

def one_voice():
    if not (ASSET/"PREFLIGHT.json").exists():raise RuntimeError("Artwork+music must pass first")
    info=json.loads((ASSET/"PREFLIGHT.json").read_text())
    assert info["verified"] and info["source"]["object"]=="GG_1011"
    key=os.getenv("ELEVENLABS_API_KEY","")
    vid=os.getenv("OWNER_MARCO_VOICE_ID","")
    if not key or vid!=OWNER_MARCO_ID:raise RuntimeError("Owner Eleven key or voice ID missing/mismatch: ZERO paid calls")
    if (TTS/"MARCO_ROMEO_V377_BS_ONE_TAKE.mp3").exists():
        raise RuntimeError("Voice already present; do not synthesize again")
    # Prevent repeat POST on a rerun/new commit when the original voice artifact exists.
    token=os.getenv("GH_TOKEN","")
    repo=os.getenv("GITHUB_REPOSITORY","")
    if not token or not repo:raise RuntimeError("Cannot dedupe artifact without GitHub read token")
    r=requests.get(f"https://api.github.com/repos/{repo}/actions/artifacts?per_page=100",
        headers={"Authorization":"Bearer "+token,"Accept":"application/vnd.github+json"},
        timeout=40)
    r.raise_for_status()
    if os.getenv("GITHUB_RUN_ATTEMPT","1")!="1" or any(a["name"]==VOICE_ARTIFACT_NAME for a in r.json().get("artifacts",[])):
        raise RuntimeError("V377_BS voice artifact already exists: NO SECOND TTS POST")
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
    print("V377_BS_BEGIN_EXACTLY_ONE_ELEVEN_POST",len(actual_text),"characters",flush=True)
    # CRITICAL: never retry this POST after any timeout/unknown charge.
    try:
        data=call(f"/v1/text-to-speech/{vid}/with-timestamps?output_format=mp3_44100_128",
                  {"text":actual_text,"model_id":"eleven_v4","language_code":"it",
                   "voice_settings":{"stability":VOICE["stability"],"similarity_boost":VOICE["similarity_boost"]}})
    except Exception as e:
        print("V377_BS_TTS_UNKNOWN_CHARGE_NO_AUTORETRY",type(e).__name__,str(e)[:140],flush=True)
        raise
    binary=base64.b64decode(data.get("audio_base64",""),validate=True)
    if len(binary)<10000:raise RuntimeError("Output unavailable AFTER POST; no second request")
    path=TTS/"MARCO_ROMEO_V377_BS_ONE_TAKE.mp3";path.write_bytes(binary)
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
    print("V377_BS_VOICE_READY_ONE_TAKE",json.dumps(report,ensure_ascii=False),flush=True)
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
    voice=probe(TTS/"MARCO_ROMEO_V377_BS_ONE_TAKE.mp3")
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
    orig=ASSET/"ORIGINAL_GG_1011_PD.jpg";music=ASSET/SCORE_BASENAME
    wav=TTS/"MARCO_ROMEO_V377_BS_ONE_TAKE.mp3"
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
    # Shared V356 glyph-measured typography, original Critico V2 style.
    from artvision_title_safe_v1 import layer as _safe_layer, cover as _safe_cover
    font_title="The Suicide of Saul";font_artist="Pieter Bruegel the Elder"
    overlay_bgr,overlay_a=_safe_layer(w,h,font_title,font_artist)
    def title_overlay(frame,alpha):
        if alpha<=.001:return frame
        a=overlay_a*float(alpha)
        return np.clip(frame.astype(np.float32)*(1-a)+overlay_bgr.astype(np.float32)*a,0,255).astype(np.uint8)
    def make_cover(width,height,filename):
        _safe_cover(Image.open(orig),(width),(height),font_title,font_artist,filename)
    place=DELIVER/mode;place.mkdir(parents=True,exist_ok=True)
    make_cover(1080,1920,place/"COVER_CRITICO_V2_9x16.jpg")
    make_cover(1080,1350,place/"COVER_CRITICO_V2_4x5.jpg")
    mp4=place/f"BRUEGEL_SAUL_CRITICO_V377_BS_{'4K' if mode=='4k' else 'FULLHD'}.mp4"
    silent=place/"V377_BS_SILENT_INTERMEDIATE.mp4"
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
    contact_img.save(place/"V377_BS_QA_CONTACT.jpg",quality=93)
    android=place/"BRUEGEL_SAUL_V377_BS_ANDROID.mp4"
    run(["ffmpeg","-v","error","-y","-i",str(mp4),"-vf","scale=720:1280","-c:v","libx264","-preset","veryfast","-crf","23","-c:a","aac","-b:a","128k","-movflags","+faststart",str(android)])
    run(["ffmpeg","-v","error","-xerror","-i",str(android),"-f","null","-"])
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
    refs=f"""ArtVision Critico Standard V377_BS — The Suicide of Saul, Pieter Bruegel the Elder, 1562.
Authentic original: Kunsthistorisches Museum Vienna, object GG_1011, {ART['object_url']}.
Photograph: {preflight['source']['image_url']} ({iw}x{ih}; SHA256 {preflight['source']['sha256']}). Photo public domain evidence: {ART['source_page']}; alternative archive {ART['secondary_page']}.
Recorded music: Lightless Dawn — Kevin MacLeod, CC BY 4.0, ISRC {MUSIC['isrc']}; SHA256 {preflight['music']['sha256']}; license https://creativecommons.org/licenses/by/4.0/
Narrator: ElevenLabs eleven_v4 Marco Romeo single take SHA256 {vreport['audio_sha256']}.
No generated/AI artwork, no commercial clearance or auto-publication implied.
"""
    (place/"FONTI_LICENZE_E_CREDITI.md").write_text(refs,encoding="utf-8")
    posts={
      "FACEBOOK":"Bruegel racconta la caduta di un re attraverso un paesaggio smisurato: un piccolo dipinto capace di contenere un mondo. #Arte #Bruegel #ArtVision",
      "INSTAGRAM":"Montagne, eserciti e minuscole figure: il paesaggio come protagonista. Bruegel, 1562. #RenaissanceArt #ArtVision",
      "TIKTOK":"Perché il protagonista è così difficile da trovare nel quadro? Bruegel cambia il nostro modo di guardare la storia. #ArtTok #Arte",
      "YOUTUBE":"The Suicide of Saul | Pieter Bruegel the Elder | Critico d'Arte. Una lettura del paesaggio e della fragilità del potere nel dipinto del 1562."
    }
    for plat,body in posts.items():
        (place/f"POST_{plat}.txt").write_text(body+"\\nMusica: Lightless Dawn — Kevin MacLeod CC BY 4.0. Fotografia dell'opera: Public Domain Mark. Video non pubblicato.\\n",encoding="utf-8")
    report={"title":ART["title"],"artist":ART["artist"],"year":"1562","format":"Critico d'Arte Standard V377_BS, separate from Cinema",
     "status":"TECH_QA_PASS_OWNER_ARTISTIC_REVIEW_PENDING","format_out":mode,"source_sha256":preflight["source"]["sha256"],
     "source_pixels":[iw,ih],"video_pixels":[w,h],"total":total,"voice_dur":dur,"music_isrc":MUSIC["isrc"],
     "single_voice_sha256":vreport["audio_sha256"],"voice_from_verified_one_post":True,
     "paragraph_onset_times_actual":vtimes,"number_shots":len(cam),"zero_ghost_fade":True,"voice_loudnorm_target_LUFS":-16,"music_loudnorm_target_LUFS":-39,"gain_gap_lu_target":23,"actual_audio_must_be_measured":True,
     "identical_intro_outro_overlay":True,"original_painting_only":True,
     "full_ffmpeg_decode":"PASS","video_sha256":sha(mp4.read_bytes()),
     "video_bytes":mp4.stat().st_size,"original_art_not_regenerated":True,
     "owner_approved":False,"published":False,"licensed_for_all_uses":False}
    report["android_sha256"]=sha(android.read_bytes())
    report["android_full_decode"]="PASS"
    report["artistic_review"]="PENDING_INDEPENDENT_LISTEN_AND_FRAME_CHECK"
    dump(place/"QA_V377_BS.json",report)
    with zipfile.ZipFile(place/"BRUEGEL_SAUL_V377_BS_ANDROID.zip","w",zipfile.ZIP_DEFLATED) as z:
        z.write(android,android.name)
        for a in place.iterdir():
            if a.suffix in (".jpg",".txt",".md",".srt",".json") and a.name!="ENCODING_LOG.txt":z.write(a,a.name)
    with zipfile.ZipFile(place/"BRUEGEL_SAUL_V377_BS_ANDROID.zip") as z:assert z.testzip() is None
    zp=place/f"ARTVISION_BRUEGEL_SAUL_CRITICO_V377_BS_{mode.upper()}_COMPLETO.zip"
    with zipfile.ZipFile(zp,"w",zipfile.ZIP_DEFLATED,compresslevel=2) as z:
        for p in place.iterdir():
            if p.is_file() and p!=zp and p.name!="ENCODING_LOG.txt":
                z.write(p,p.name)
    with zipfile.ZipFile(zp) as z:assert z.testzip() is None,"ZIP CRC failed"
    print("V377_BS_VIDEO_COMPLETE",mode,mp4,mp4.stat().st_size,sha(mp4.read_bytes()),total,flush=True)
    print("V377_BS_PACKAGE_COMPLETE",zp,zp.stat().st_size,flush=True)

if __name__=="__main__":
    par=argparse.ArgumentParser()
    par.add_argument("--phase",required=True,choices=["preflight","voice","render"])
    par.add_argument("--mode",choices=["hd","4k"],default="hd")
    x=par.parse_args()
    if x.phase=="preflight":preflight()
    elif x.phase=="voice":one_voice()
    else:render(x.mode)
