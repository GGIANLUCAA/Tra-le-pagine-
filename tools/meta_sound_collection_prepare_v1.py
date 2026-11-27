#!/usr/bin/env python3
"""Private Cinema export from a legally acquired Meta Sound Collection file.
Never fetches a login session, uploads, edits or schedules a Reel.
Checks documentary inputs and exact bytes, not independent legal clearance.
"""
import argparse, datetime, hashlib, json, math, re, subprocess
from pathlib import Path
from urllib.parse import urlparse

def sha(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    return h.hexdigest()

def run(*args):
    r=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True)
    return r.stdout.decode("utf-8","replace")

def probe(path):
    return json.loads(run("ffprobe","-v","error","-show_streams","-show_format","-of","json",str(path)))

def official(url):
    u=urlparse(str(url))
    return u.scheme=="https" and u.hostname in ("www.facebook.com","facebook.com","business.facebook.com","www.meta.com","meta.com","www.instagram.com","instagram.com","developers.facebook.com")

def validate(m,video,audio,evidence):
    if m.get("origin")!="meta_sound_collection" or m.get("format")!="artvision_cinema":
        raise ValueError("Only Cinema with official downloaded Sound Collection audio supported")
    if m.get("targets")!=["facebook"] and m.get("targets")!=["instagram"] and m.get("targets")!=["facebook","instagram"]:
        raise ValueError("Meta-only version; no external distribution")
    for field in ("title","artist","track_id","source_url","license_url","license_checked_on","permission_reference"):
        if not isinstance(m.get(field),str) or not m[field].strip() or m[field].lower() in ("unknown","pending","replace","todo"):
            raise ValueError("Missing real "+field)
    if not official(m["source_url"]) or not official(m["license_url"]):
        raise ValueError("Official Meta evidence URL required")
    if datetime.date.fromisoformat(m["license_checked_on"])>datetime.date.today():
        raise ValueError("Future license date")
    for field in ("commercial_confirmed","monetization_confirmed","worldwide_confirmed","sync_confirmed","download_authorized"):
        if m.get(field) is not True:raise ValueError("Rights evidence pending: "+field)
    for field,p in (("video_sha256",video),("audio_sha256",audio),("license_evidence_sha256",evidence)):
        if not re.fullmatch(r"[a-f0-9]{64}",str(m.get(field,""))) or sha(p)!=m[field]:
            raise ValueError("Exact input hash mismatch: "+field)
    if m.get("no_voice_confirmed") is not True:
        raise ValueError("Never replace an unverified voice/narration track")
    if m.get("source_is_extracted_reel") is not False:
        raise ValueError("Do not reuse extracted Reel audio")
    return True

def loudness(path):
    r=subprocess.run(["ffmpeg","-hide_banner","-nostats","-i",str(path),"-vn","-af","loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json","-f","null","-"],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,check=True)
    matches=re.findall(r'\{[^{}]*"input_i"[^{}]*\}',r.stderr.decode("utf-8","replace"),re.S)
    if not matches:raise ValueError("Loudness measurement unavailable")
    return json.loads(matches[-1])

def main():
    p=argparse.ArgumentParser()
    for name in ("manifest","video","audio","evidence","out"):p.add_argument("--"+name,required=True,type=Path)
    a=p.parse_args()
    m=json.loads(a.manifest.read_text())
    validate(m,a.video,a.audio,a.evidence)
    if a.out.exists() or a.out.resolve() in (a.video.resolve(),a.audio.resolve()):raise ValueError("Never overwrite a master or previous export")
    vp,ap=probe(a.video),probe(a.audio)
    vs=[x for x in vp["streams"] if x["codec_type"]=="video"]
    if len(vs)!=1 or vs[0]["codec_name"]!="h264" or not any(x["codec_type"]=="audio" for x in ap["streams"]):
        raise ValueError("Unsupported source streams")
    duration=float(vs[0].get("duration") or vp["format"]["duration"])
    offset=float(m.get("cue_start_seconds",0))
    if not math.isfinite(offset) or offset<0 or float(ap["format"]["duration"])<offset+duration:raise ValueError("Music too short; no artificial loop")
    fade=min(1.8,duration/4)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    report=a.out.with_suffix(".json")
    if report.exists():raise ValueError("Receipt already exists")
    # Render one private audio version; keep the encoded video stream bit-exact.
    try:
        run("ffmpeg","-v","error","-xerror","-n","-i",str(a.video),"-ss",str(offset),"-i",str(a.audio),"-map","0:v:0","-map","1:a:0","-c:v","copy","-af",f"atrim=duration={duration},asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.4,afade=t=out:st={duration-fade}:d={fade},loudnorm=I=-16:TP=-2:LRA=11","-t",str(duration),"-c:a","aac","-b:a","192k","-ar","48000","-ac","2","-movflags","+faststart",str(a.out))
        run("ffmpeg","-v","error","-xerror","-i",str(a.out),"-map","0","-f","null","-")
        def stream_hash(path):
            return run("ffmpeg","-v","error","-i",str(path),"-map","0:v:0","-c:v","copy","-f","hash","-hash","sha256","-").strip()
        if stream_hash(a.video)!=stream_hash(a.out):raise ValueError("Video stream differs")
        q=loudness(a.out)
        if not -17<=float(q["input_i"])<=-14 or float(q["input_tp"])>-1.5:raise ValueError("Audio level outside target; private review required")
        report.write_text(json.dumps({"state":"PRIVATE_TECHNICAL_PASS_REVIEW_REQUIRED","track_id":m["track_id"],"title":m["title"],"artist":m["artist"],"source_url":m["source_url"],"license_url":m["license_url"],"license_checked_on":m["license_checked_on"],"license_evidence_sha256":m["license_evidence_sha256"],"audio_sha256":m["audio_sha256"],"video_sha256":m["video_sha256"],"export_sha256":sha(a.out),"duration":duration,"video_stream_unchanged":True,"integrated_lufs":float(q["input_i"]),"true_peak_dbtp":float(q["input_tp"]),"targets":m["targets"],"credit":"Musica: "+m["title"]+" — "+m["artist"]+" (Meta Sound Collection); estratto, volume e dissolvenze adattati. "+m["source_url"],"publication_performed":False,"artistic_listening":"PENDING","native_copyright_check":"PENDING","legal_certification":False},ensure_ascii=False,indent=2)+"\n")
    except Exception:
        if a.out.exists():a.out.unlink()
        raise
    print("Private technical export only; artistic, rights and native copyright review remain")

if __name__=="__main__":main()
