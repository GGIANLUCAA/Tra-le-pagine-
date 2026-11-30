"""Native read-only visual/technical QA; never modifies public media."""
import io,json,math,re,subprocess,tempfile
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request,build_opener
from tools.meta_page_auth_v3 import NoRedirect
from tools.meta_reels_worker_v3 import Hold

def fetch_cdn(url,max_bytes):
    u=urlparse(url)
    if u.scheme!="https" or not u.hostname or not any(u.hostname==h or u.hostname.endswith("."+h) for h in ("fbcdn.net","fbsbx.com","facebook.com")) or u.username or u.password or u.port not in (None,443):
        raise Hold("CDN_HOST_HOLD")
    try:
        with build_opener(NoRedirect()).open(Request(url),timeout=35) as res:
            data=res.read(max_bytes+1)
    except Exception:raise Hold("CDN_READ_HOLD") from None
    if not data or len(data)>max_bytes:raise Hold("CDN_SIZE_HOLD")
    return data

def compare_cover(reader,vid,path):
    from PIL import Image,ImageOps,ImageChops,ImageStat
    rows=list(reader._pages(reader.version,vid+"/thumbnails",reader._token,"id,is_preferred,width,height,uri"))
    preferred=[r for r in rows if r.get("is_preferred") is True]
    if len(preferred)!=1:return False
    actual=Image.open(io.BytesIO(fetch_cdn(preferred[0]["uri"],10000000))).convert("RGB")
    expected=Image.open(path).convert("RGB")
    if abs(actual.width/actual.height-9/16)>.02:return False
    a=ImageOps.fit(actual,(108,192));b=ImageOps.fit(expected,(108,192))
    return sum(ImageStat.Stat(ImageChops.difference(a,b)).mean)/3<=8

def silence_report(log,duration):
    """Parse raw decoded audio, not loudnorm output; silence is a review cue."""
    intervals=[];start=None
    for line in log.splitlines():
        a=re.search(r"silence_start:\s*(-?\d+(?:\.\d+)?)",line)
        b=re.search(r"silence_end:\s*(-?\d+(?:\.\d+)?)",line)
        if a:start=max(0.0,float(a[1]))
        if b and start is not None:
            end=min(duration,float(b[1]))
            if end>=start:intervals.append((start,end))
            start=None
    if start is not None and duration>=start:intervals.append((start,duration))
    opening=intervals[0][1] if intervals and intervals[0][0]<=0.05 else 0.0
    return {"opening_quiet_seconds":round(opening,3),
            "longest_quiet_seconds":round(max((b-a for a,b in intervals),default=0),3),
            "quiet_intervals":[[round(a,3),round(b,3)] for a,b in intervals]}

def analyze_media(path):
    probe=subprocess.run(["ffprobe","-v","error","-show_entries","stream=codec_type,codec_name,width,height,channels,sample_rate:format=duration","-of","json",str(path)],capture_output=True,check=True,timeout=60)
    info=json.loads(probe.stdout)
    video=[x for x in info["streams"] if x.get("codec_type")=="video"]
    audio=[x for x in info["streams"] if x.get("codec_type")=="audio"]
    if len(video)!=1:raise Hold("VIDEO_STREAM_COUNT_HOLD")
    if not audio:raise Hold("AUDIO_STREAM_MISSING")
    if len(audio)!=1:raise Hold("AUDIO_STREAM_COUNT_HOLD")
    dec=subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(path),"-map","0","-f","null","-"],capture_output=True,timeout=240)
    loud=subprocess.run(["ffmpeg","-hide_banner","-i",str(path),"-vn","-af","loudnorm=print_format=json","-f","null","-"],capture_output=True,text=True,timeout=240)
    blocks=re.findall(r'\{[^{}]*"input_i"[^{}]*\}',loud.stderr,re.S)
    if loud.returncode or not blocks:raise Hold("AUDIO_MEASUREMENT_HOLD")
    j=json.loads(blocks[-1])
    vals={k:float(j[v]) for k,v in (("lufs","input_i"),("peak","input_tp"),("lra","input_lra"))}
    if vals["lufs"]==float("-inf") and vals["peak"]==float("-inf"):raise Hold("AUDIO_DIGITAL_SILENCE")
    if not all(math.isfinite(x) for x in vals.values()):raise Hold("AUDIO_NONFINITE_HOLD")
    duration=float(info["format"]["duration"])
    if not math.isfinite(duration) or duration<=0:raise Hold("MEDIA_DURATION_HOLD")
    quiet=subprocess.run(["ffmpeg","-hide_banner","-i",str(path),"-vn","-af","silencedetect=n=-45dB:d=0.5","-f","null","-"],capture_output=True,text=True,timeout=240)
    if quiet.returncode:raise Hold("AUDIO_SILENCE_MEASUREMENT_HOLD")
    return dict(full_decode=dec.returncode==0,audio_present=vals["lufs"]>-60,
                width=video[0]["width"],height=video[0]["height"],video_codec=video[0]["codec_name"],audio_codec=audio[0]["codec_name"],channels=audio[0]["channels"],duration=duration,**vals,**silence_report(quiet.stderr,duration))

def post_audit(reader,vid,pid,m,cover):
    source=reader.get(vid,"source").get("source")
    if not source:raise Hold("SERVED_SOURCE_UNAVAILABLE")
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/"served.mp4";path.write_bytes(fetch_cdn(source,100000000))
        info=analyze_media(path)
    matches=reader.reconcile(dict(m,known_ids=[vid,pid]))
    return dict(cover_visual_match=compare_cover(reader,vid,cover),served_full_decode=info["full_decode"],
                served_audio_present=info["audio_present"],matching_public_posts=len(matches["published_posts"]["matching_ids"]),
                served_lufs=info["lufs"],served_true_peak=info["peak"],served_lra=info["lra"],
                served_opening_quiet_seconds=info["opening_quiet_seconds"],served_longest_quiet_seconds=info["longest_quiet_seconds"],
                human_playback_verified=False,territory_verified=False,monetization_verified=False,recommendation_eligibility_verified=False)
