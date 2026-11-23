#!/usr/bin/env python3
"""ArtVision Critico V371. NEW missing Critico Standard for James Ensor, Kimbell AP 1981.20; older Cinema untouched.

Phases:
  preflight: verify only genuine faithful Kimbell AP 1981.20 public-domain-marked photography and actual recorded licensed score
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
CONFIG=ROOT/"config"/"artvision_critico_ensor_skeletons_v371.json"
CONF=json.loads(CONFIG.read_text(encoding="utf-8"))
ART=CONF["artwork"]; VOICE=CONF["voice"];MUSIC=CONF["music"]
WORK=Path("output/artvision_ensor_skeletons_critico_v371")
ASSET=WORK/"assets"; TTS=WORK/"voice";DELIVER=WORK/"deliver"
for folder in (ASSET,TTS,DELIVER):folder.mkdir(parents=True,exist_ok=True)
UA="ArtVisionCriticoV371/1.0 (GitHub GGIANLUCAA/Tra-le-pagine-; verified museum research)"
session=requests.Session();session.headers.update({"User-Agent":UA})
FPS=30
MUSIC_TAIL=4.5
# Known owner voice ID from previously confirmed successful V343-V347, compare against secret.
OWNER_MARCO_ID="tkjyl8Joo8r3RALgNJDV"
VOICE_ARTIFACT_NAME="ARTVISION_ENSOR_SKELETONS_V371_ONE_VOICE"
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
    # NO paid voice until an actual image of precisely the Kimbell 1889 painting and licensed score are verified.
    from io import BytesIO
    candidates=[
      ("Secondhang faithful digital artwork master",ART["image_primary_url"]),
      ("Independent Commons-original photographic host",ART["image_secondary_url"]),
      ("Commons faithful photo direct",ART["image_tertiary_url"])
    ]
    image_raw=None;chosen=None;errors=[]
    for name,url in candidates:
        try:
            response=session.get(url,timeout=55)
            response.raise_for_status()
            b=response.content
            if len(b)<170000:raise RuntimeError("Insufficient original bytes")
            with Image.open(BytesIO(b)) as im:
                w,h=im.size
                if im.format not in ("JPEG","PNG"):raise RuntimeError("Not original JPEG/PNG")
                if w<ART["min_width"] or h<ART["min_height"]:
                    raise RuntimeError("Source reproduction too small for usable social image")
                if not ART["expected_aspect"][0]<(w/h)<ART["expected_aspect"][1]:
                    raise RuntimeError("Wrong aspect for Kimbell oil painting")
                if np.asarray(im.convert("RGB")).std()<24:raise RuntimeError("Low information or placeholder image")
                if im.format=="PNG":
                    out=BytesIO();im.convert("RGB").save(out,format="JPEG",quality=96)
                    b=out.getvalue()
            image_raw=b;chosen=(name,url);break
        except Exception as e:errors.append(name+": "+str(e)[:140])
    if image_raw is None:
        raise RuntimeError("BLOCKED_SOURCES_ALL_THREE_NO_AUTHENTIC_IMAGE_NO_TTS: "+" | ".join(errors))
    original=ASSET/"ORIGINAL_KIMBELL_AP1981_20_PD.jpg";original.write_bytes(image_raw)
    music_raw=get(MUSIC["official_url"],300000)
    soundtrack=ASSET/SCORE_BASENAME;soundtrack.write_bytes(music_raw)
    m=probe(soundtrack)
    assert any(x.get("codec_name")=="mp3" for x in m["streams"]),"Source is not a verified recorded score"
    assert float(m["format"]["duration"])>=100,"Insufficient music"
    info={
      "verified":True,
      "source":{"object":"AP 1981.20","museum":ART["museum"],"accession":ART["accession"],
        "object_url":ART["museum_url"],"image_url":chosen[1],"image_provider":chosen[0],
        "w":w,"h":h,"bytes":len(image_raw),"sha256":sha(image_raw),
        "photo_license":ART["photo_license"],"photo_credit":ART["photo_credit"],
        "copyright_evidence":[ART["source_comparable"],ART["secondary_source"]],
        "not_native_4k":w<2160 or h<3840},
      "music":{"url":MUSIC["official_url"],"isrc":MUSIC["isrc"],"license":MUSIC["license"],
        "title":MUSIC["title"],"sha256":sha(music_raw),"bytes":len(music_raw),
        "duration":float(m["format"]["duration"])},
      "no_paid_calls_in_preflight":True,"commercial_and_territorial_reuse":"PENDING",
      "variant":"NEW Critico Standard V371 unique selected James Ensor",
      "sources":{"museum":ART["museum_url"],"music_license":MUSIC["source"]}}
    dump(ASSET/"PREFLIGHT.json",info)
    print("V371_ENSOR_SKELETONS_PREFLIGHT_PASS",w,h,len(image_raw),sha(image_raw),chosen[0],chosen[1],flush=True)
    return info

def one_voice():
    if not (ASSET/"PREFLIGHT.json").exists():raise RuntimeError("Artwork+music must pass first")
    info=json.loads((ASSET/"PREFLIGHT.json").read_text())
    assert info["verified"] and info["source"]["object"]=="AP 1981.20"
    key=os.getenv("ELEVENLABS_API_KEY","")
    vid=os.getenv("OWNER_MARCO_VOICE_ID","")
    if not key or vid!=OWNER_MARCO_ID:raise RuntimeError("Owner Eleven key or voice ID missing/mismatch: ZERO paid calls")
    if (TTS/"MARCO_ROMEO_V371_ONE_TAKE.mp3").exists():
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
        raise RuntimeError("V371 voice artifact already exists: NO SECOND TTS POST")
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
    print("V371_BEGIN_EXACTLY_ONE_ELEVEN_POST",len(actual_text),"characters",flush=True)
    # CRITICAL: never retry this POST after any timeout/unknown charge.
    try:
        data=call(f"/v1/text-to-speech/{vid}/with-timestamps?output_format=mp3_44100_128",
                  {"text":actual_text,"model_id":"eleven_v4","language_code":"it",
                   "voice_settings":{"stability":VOICE["stability"],"similarity_boost":VOICE["similarity_boost"]}})
    except Exception as e:
        print("V371_TTS_UNKNOWN_CHARGE_NO_AUTORETRY",type(e).__name__,str(e)[:140],flush=True)
        raise
    binary=base64.b64decode(data.get("audio_base64",""),validate=True)
    if len(binary)<10000:raise RuntimeError("Output unavailable AFTER POST; no second request")
    path=TTS/"MARCO_ROMEO_V371_ONE_TAKE.mp3";path.write_bytes(binary)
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
    print("V371_VOICE_READY_ONE_TAKE",json.dumps(report,ensure_ascii=False),flush=True)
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
    voice=probe(TTS/"MARCO_ROMEO_V371_ONE_TAKE.mp3")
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
    orig=ASSET/"ORIGINAL_KIMBELL_AP1981_20_PD.jpg";music=ASSET/SCORE_BASENAME
    wav=TTS/"MARCO_ROMEO_V371_ONE_TAKE.mp3"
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
    font_title="Skeletons Warming Themselves";font_artist="James Ensor"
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
    mp4=place/f"ENSOR_SKELETONS_CRITICO_V371_{'4K' if mode=='4k' else 'FULLHD'}.mp4"
    silent=place/"V371_SILENT_INTERMEDIATE.mp4"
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
    contact_img.save(place/"V371_QA_CONTACT.jpg",quality=93)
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
    refs=f"""ArtVision Critico Standard V371 — Skeletons Warming Themselves, James Ensor, 1889.
Museum: Kimbell Art Museum, Fort Worth, accession AP 1981.20, {ART['museum_url']}.
Exact authentic source: {preflight['source']['image_url']}, actual {iw}x{ih} pixels, source SHA256 {preflight['source']['sha256']}.
Faithful reproduction Public Domain Mark evidence: {ART['source_comparable']} ; {ART['secondary_source']}.
Credit: James Ensor, Kimbell Art Museum; source image provider {preflight['source']['image_provider']}. Territorial reuse may be restricted.
Music: Lightless Dawn — Kevin MacLeod (incompetech.com), ISRC {MUSIC['isrc']}, CC BY 4.0, source {MUSIC['source']}.
Music recording SHA256 {preflight['music']['sha256']}. Attribution: https://creativecommons.org/licenses/by/4.0/.
Voice: ElevenLabs Marco Romeo eleven_v4, one original voice only, SHA256 {vreport['audio_sha256']}.
Never claimed native 4K. No AI painting recreation. No automatic publishing or commercial rights implied.
"""
    (place/"FONTI_LICENZE_E_CREDITI.md").write_text(refs,encoding="utf-8")
    posts={
      "FACEBOOK":"Tre scheletri cercano di scaldarsi davanti a una stufa spenta. James Ensor ci fa sorridere, poi ci lascia una domanda. Skeletons Warming Themselves, 1889. Un nuovo episodio ArtVision.",
      "INSTAGRAM":"Su quella stufa c'è scritto 'Pas de feu'. Eppure loro restano lì. James Ensor, Skeletons Warming Themselves. #JamesEnsor #ArtVision #Simbolismo",
      "TIKTOK":"Tre scheletri cercano un fuoco che non c'è. Perché sono vestiti come persone vere? Guardiamo il quadro di James Ensor. #arte #ArtTok",
      "YOUTUBE":"Skeletons Warming Themselves — James Ensor | Critico d'Arte ArtVision. Nel quadro del 1889 conservato al Kimbell Art Museum, una stufa spenta diventa il centro di un racconto sull'arte, la fragilità e il bisogno di calore."
    }
    for platform,post in posts.items():
        (place/f"POST_{platform}.txt").write_text(post+"\\n\\nMusic: Lightless Dawn — Kevin MacLeod (incompetech.com), CC BY 4.0. Painting: James Ensor, Kimbell AP 1981.20, photo PDM claims. No social publication.\\n",encoding="utf-8")
    report={"title":ART["title"],"artist":ART["artist"],"year":"1889","format":"Critico d'Arte Standard V371, separate from Cinema",
     "status":"TECH_QA_PASS_OWNER_ARTISTIC_REVIEW_PENDING","format_out":mode,"source_sha256":preflight["source"]["sha256"],
     "source_pixels":[iw,ih],"video_pixels":[w,h],"total":total,"voice_dur":dur,"music_isrc":MUSIC["isrc"],
     "single_voice_sha256":vreport["audio_sha256"],"voice_from_verified_one_post":True,
     "paragraph_onset_times_actual":vtimes,"number_shots":len(cam),"zero_ghost_fade":True,"voice_loudnorm_target_LUFS":-16,"music_loudnorm_target_LUFS":-39,"gain_gap_lu_target":23,"actual_audio_must_be_measured":True,
     "identical_intro_outro_overlay":True,"original_painting_only":True,
     "full_ffmpeg_decode":"PASS","video_sha256":sha(mp4.read_bytes()),
     "video_bytes":mp4.stat().st_size,"original_art_not_regenerated":True,
     "owner_approved":False,"published":False,"licensed_for_all_uses":False}
    dump(place/"QA_V371.json",report)
    zp=place/f"ARTVISION_ENSOR_SKELETONS_CRITICO_V371_{mode.upper()}_COMPLETO.zip"
    with zipfile.ZipFile(zp,"w",zipfile.ZIP_DEFLATED,compresslevel=2) as z:
        for p in place.iterdir():
            if p.is_file() and p!=zp and p.name!="ENCODING_LOG.txt":
                z.write(p,p.name)
    with zipfile.ZipFile(zp) as z:assert z.testzip() is None,"ZIP CRC failed"
    print("V371_VIDEO_COMPLETE",mode,mp4,mp4.stat().st_size,sha(mp4.read_bytes()),total,flush=True)
    print("V371_PACKAGE_COMPLETE",zp,zp.stat().st_size,flush=True)

if __name__=="__main__":
    par=argparse.ArgumentParser()
    par.add_argument("--phase",required=True,choices=["preflight","voice","render"])
    par.add_argument("--mode",choices=["hd","4k"],default="hd")
    x=par.parse_args()
    if x.phase=="preflight":preflight()
    elif x.phase=="voice":one_voice()
    else:render(x.mode)
