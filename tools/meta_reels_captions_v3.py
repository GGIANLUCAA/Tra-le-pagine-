"""Local subtitle verification and readback policy. No Meta writes here."""
import hashlib
import re
from pathlib import Path

LOCALES=("it_IT","en_US","es_ES","fr_FR","de_DE","pt_BR")
STAMP=r"(\d{2}):(\d{2}):(\d{2}),(\d{3})"
TIMING=re.compile(STAMP+r" --> "+STAMP)
SHA=re.compile(r"[0-9a-f]{64}")

def stamp(parts):
    h,m,s,ms=map(int,parts)
    if m>=60 or s>=60:raise ValueError("SRT_TIME")
    return ((h*60+m)*60+s)*1000+ms

def parse(raw,duration_ms):
    if not raw or len(raw)>200000:raise ValueError("SRT_SIZE")
    lines=raw.decode("utf-8-sig").replace("\r\n","\n").strip()
    times=[];last=0
    for i,block in enumerate(re.split(r"\n[ \t]*\n",lines),1):
        a=block.split("\n")
        if len(a) not in (3,4) or a[0]!=str(i):raise ValueError("SRT_STRUCTURE")
        match=TIMING.fullmatch(a[1])
        if not match:raise ValueError("SRT_TIMING")
        start,end=stamp(match.groups()[:4]),stamp(match.groups()[4:])
        if not last<=start<end<=duration_ms:raise ValueError("SRT_ORDER")
        if any(not x.strip() or len(x)>42 for x in a[2:]):raise ValueError("SRT_LINES")
        if sum(map(len,a[2:]))/(end-start)*1000>21:raise ValueError("SRT_SPEED")
        times.append((start,end));last=end
    return times

def manifest_ok(m):
    tracks=m.get("subtitle_sha256")
    return (isinstance(tracks,dict) and set(tracks)==set(LOCALES)
            and all(isinstance(v,str) and SHA.fullmatch(v) for v in tracks.values())
            and m.get("subtitle_default_locale")=="it_IT"
            and m.get("subtitle_translation_reviewed") is True)

def validate_bundle(root,m,duration_ms):
    if not manifest_ok(m):raise ValueError("SUBTITLE_MANIFEST_HOLD")
    times=None
    for loc in LOCALES:
        p=Path(root)/"subtitles"/("reel."+loc+".srt")
        if p.is_symlink() or not p.is_file():raise ValueError("SUBTITLE_MISSING")
        raw=p.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=m["subtitle_sha256"][loc]:raise ValueError("SUBTITLE_HASH")
        current=parse(raw,duration_ms)
        if times is not None and current!=times:raise ValueError("SUBTITLE_SYNC")
        times=current
    return len(times)

def readback_ok(m,vid,proof):
    # A caller must supply independently collected native evidence on the
    # exact final video, not a local manifest or a previous draft.
    return (manifest_ok(m) and isinstance(proof,dict)
            and proof.get("video_id")==vid
            and proof.get("complete") is True
            and isinstance(proof.get("locales"),list)
            and len(proof["locales"])==len(LOCALES)
            and set(proof["locales"])==set(LOCALES)
            and proof.get("default_locale")=="it_IT"
            and proof.get("verified_upload_sha256")==m["subtitle_sha256"])
