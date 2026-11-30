"""Read-only technical inventory of published Reels. No writes or analytics."""
import json,re,tempfile
from pathlib import Path
from tools.meta_reels_native_read_v3 import NativeRead
from tools.meta_reels_live_quality_v3 import analyze_media,fetch_cdn
from tools.meta_reels_worker_v3 import Hold
from tools.meta_reels_gate_v3 import PAGE

def audit(reader,inspect=None):
    if inspect is None:
        def inspect(vid):
            source=reader.get(vid,"source").get("source")
            if not source:raise Hold("SERVED_SOURCE_UNAVAILABLE")
            with tempfile.TemporaryDirectory() as d:
                p=Path(d)/"served.mp4"
                p.write_bytes(fetch_cdn(source,100000000))
                return analyze_media(p)
    inv=reader.inventory()
    reel_ids={str(r["id"]) for r in inv["video_reels"]}
    rows=[];unmatched=0;unresolved=[];seen=set();non_reel_posts=0
    for p in inv["published_posts"]:
        pid=str(p["id"])
        try:
            post=reader.get(pid,"id,permalink_url,is_published")
            permalink=post.get("permalink_url") or ""
            match=re.search(r"/(?:reel|videos)/(\d+)(?:/|$|\?)",permalink)
            if not match:
                match=re.search(r"[?&]v=(\d+)(?:&|$)",permalink)
            if not match:
                non_reel_posts+=1;continue
            vid=match[1]
            if vid not in reel_ids or post.get("is_published") is not True:
                unmatched+=1;unresolved.append(pid);continue
        except Exception:
            unresolved.append(pid);continue
        if vid in seen:
            unresolved.append(pid);continue
        seen.add(vid)
        row={"video_id":vid,"post_id":pid,"findings":[],"state":"REVIEW_REQUIRED",
             "human_playback_verified":False,"territory_verified":False,"rights_verified":False}
        flags=row["findings"]
        try:
            identity=reader.published_identity(vid,pid)
            if identity.get("owner_page")!=PAGE or identity.get("native_published") is not True:
                flags.append("IDENTITY_UNVERIFIED");rows.append(row);continue
            caption=identity.get("caption") or ""
            row["caption_present"]=bool(caption.strip())
            row["hashtag_count"]=len(set(x.casefold() for x in re.findall(r"(?<!\w)#[\w]+",caption)))
            if not row["caption_present"]:flags.append("CAPTION_MISSING")
            elif row["hashtag_count"]<3 or row["hashtag_count"]>5:flags.append("HASHTAGS_REVIEW")
            if not identity.get("title"):flags.append("TITLE_MISSING")
            if not identity.get("caption_video_agrees"):flags.append("CAPTION_MISMATCH")
            if re.search(r"mac\s*leod|incompetech",caption,re.I):flags.append("QUARANTINED_TRACK_MENTION")
            if not re.search(r"musica|music|audio|sound",caption,re.I):flags.append("MUSIC_CREDITS_REVIEW")
            if identity.get("copyright_no_match") is not True:flags.append("COPYRIGHT_STATUS_REVIEW")
            if identity.get("privacy")!="EVERYONE" or identity.get("hidden") is not False or identity.get("expired") is not False:flags.append("VISIBILITY_REVIEW")
            a=inspect(vid)
            row["technical"]={k:a[k] for k in ("duration","width","height","full_decode","audio_present","lufs","peak","lra","opening_quiet_seconds","longest_quiet_seconds")}
            if not a["full_decode"]:flags.append("DECODE_FAILURE")
            if not a["audio_present"]:flags.append("AUDIO_ABSENT_OR_SILENT")
            if a["lufs"]<-22:flags.append("AUDIO_TOO_QUIET")
            if a["peak"]>-1.5:flags.append("AUDIO_PEAK_REVIEW")
            if a["opening_quiet_seconds"]>=1.5:flags.append("OPENING_QUIET_REVIEW")
            if a["longest_quiet_seconds"]>=3:flags.append("LONG_QUIET_REVIEW")
            if a["duration"]<10:flags.append("DURATION_REVIEW")
            row["state"]="TECHNICAL_REVIEW" if flags else "TECHNICAL_NO_FLAGS"
        except Hold as exc:
            code=str(exc)
            flags.append(code if re.fullmatch(r"[A-Z0-9_]+",code) else "MEDIA_HOLD")
        except Exception:
            flags.append("READ_OR_MEASUREMENT_UNAVAILABLE")
        row.update(human_playback_verified=False,territory_verified=False,rights_verified=False)
        rows.append(row)
    return {"schema":1,"inventory_counts":{k:len(v) for k,v in inv.items()},"unmatched_public_reels":unmatched,"unresolved_post_ids":unresolved,"reel_edge_ids_not_matched":sorted(reel_ids-seen),"non_reel_or_unrecognized_posts":non_reel_posts,"rows":rows,"writes":0,"note":"Source technical measurements only; no player, territorial, artistic or licensing approval."}

if __name__=="__main__":
    try:
        report=audit(NativeRead.connect())
        for row in report["rows"]:
            print("LEGACY_REEL_QA",json.dumps(row,allow_nan=False),flush=True)
        print("LEGACY_AUDIT_SUMMARY",json.dumps({k:v for k,v in report.items() if k!="rows"}),flush=True)
    except Exception as exc:
        print("LEGACY_AUDIT_HOLD",type(exc).__name__,flush=True)
        raise SystemExit(1)
