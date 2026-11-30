"""Owner-approved manual entry point; no implicit dispatch or publication.

Bundle contains manifest.json, scan.json, reel.mp4, cover.jpg, and optionally
master.mp4. It must come from a reviewed successful same-repository run.
The owner approves the exact manifest SHA via manual workflow dispatch.
No credentials or raw response data are written to the public repository.
"""
import argparse,hashlib,importlib.util,json,os,sys,time
from pathlib import Path
from tools.meta_reels_gate_v3 import PAGE,manifest_gate,media_audio_gate
from tools.meta_reels_worker_v3 import Hold,file_check,digest,IMMUTABLE
from tools.meta_reels_native_read_v3 import NativeRead
from tools.meta_page_auth_v3 import resolve_page_token
from tools.meta_reels_d1_ledger_v3 import D1Ledger
from tools.meta_reels_coordinator_v3 import CoordinatorAdapter,step
from tools.meta_reels_live_quality_v3 import analyze_media,compare_cover,post_audit

def load_client():
    spec=importlib.util.spec_from_file_location("d1_client",Path(__file__).resolve().parents[1]/"integrations/meta-reels-v3/d1-client.py")
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod.D1Client.from_env()

def read_json(p):
    if not p.is_file() or p.is_symlink() or p.stat().st_size>1000000:raise Hold("MANIFEST_FILE_INVALID")
    return json.loads(p.read_text(encoding="utf-8"))

def verify_music_bundle(root,m):
    """Check exact source/stem/evidence bytes against owner-approved manifest.
    File identity is not proof of legal clearance or of audible mix identity.
    """
    from tools.meta_reels_gate_v3 import music_gate,SHA
    root=Path(root).resolve()
    errors=music_gate(m)
    if errors:raise Hold("MUSIC_HOLD:"+",".join(errors))
    for t in m["music_tracks"]:
        for name,sha in (("source_file","source_sha256"),("stem_file","stem_sha256"),
                         ("license_file","license_sha256")):
            rel=t.get(name)
            if not isinstance(rel,str) or not rel or Path(rel).is_absolute():
                raise Hold("MUSIC_EVIDENCE_FILE_REQUIRED")
            expected=t.get(sha)
            if not isinstance(expected,str) or not SHA.fullmatch(expected):raise Hold("MUSIC_EVIDENCE_HASH_REQUIRED")
            file=root/rel
            if file.is_symlink() or not file.resolve().is_relative_to(root) or not file.is_file():
                raise Hold("MUSIC_EVIDENCE_FILE_INVALID")
            file_check(file,expected)
    return True

def bundle(path,approved_sha):
    root=Path(path).resolve()
    for name in ("manifest.json","scan.json","reel.mp4","cover.jpg","editorial-review.json"):
        p=root/name
        if not p.is_file() or p.is_symlink():raise Hold("BUNDLE_FILE_MISSING")
    file_check(root/"manifest.json",approved_sha)
    m=read_json(root/"manifest.json");scan=read_json(root/"scan.json")
    if not isinstance(m,dict) or not isinstance(scan,dict):raise Hold("BUNDLE_JSON_INVALID")
    if m.get("private_scan_digest")!=digest(scan):raise Hold("SCAN_DIGEST_HOLD")
    if m.get("page_id")!=PAGE or m.get("owner_authorized") is not True:raise Hold("OWNER_AUTH_HOLD")
    verify_music_bundle(root,m)
    file_check(root/"reel.mp4",m["export_sha256"],m["export_bytes"])
    file_check(root/"cover.jpg",m["cover_sha256"])
    master=root/"reel.mp4" if m["master_sha256"]==m["export_sha256"] else root/"master.mp4"
    if master.is_symlink():raise Hold("MASTER_LINK_HOLD")
    file_check(master,m["master_sha256"])
    tech=analyze_media(root/"reel.mp4")
    if not tech["full_decode"] or not tech["audio_present"] or tech["video_codec"]!="h264" or tech["audio_codec"]!="aac" or abs(tech["width"]/tech["height"]-9/16)>.01:raise Hold("TECH_QA_HOLD")
    if m.get("format")=="critico" or m.get("subtitle_sha256") is not None:
        from tools.meta_reels_captions_v3 import validate_bundle
        try:
            count=validate_bundle(root,m,int(tech["duration"]*1000))
        except (ValueError,OSError):raise Hold("SUBTITLE_BUNDLE_HOLD") from None
        print("SUBTITLE_BUNDLE_VALIDATED",count,flush=True)
    audio_gate=media_audio_gate(tech,m.get("format"))
    if audio_gate["decision"]!="PASS":raise Hold("AUDIO_HOLD:"+",".join(audio_gate["errors"]))
    print("AUDIO_QA",",".join(audio_gate["warnings"]) or "NO_REVIEW_FLAGS",flush=True)
    master_tech=tech if master==root/"reel.mp4" else analyze_media(master)
    if not master_tech["full_decode"] or not master_tech["audio_present"] or abs(master_tech["lufs"]-float(m["master_lufs"]))>.5 or abs(master_tech["lra"]-float(m["master_lra"]))>1:raise Hold("MASTER_QA_MISMATCH")
    from PIL import Image
    with Image.open(root/"cover.jpg") as im:
        if im.format!="JPEG" or im.size!=(1080,1920):raise Hold("COVER_FORMAT_HOLD")
        im.verify()
    # Owner-approved manifest must bind the exact editorial receipt.
    review=read_json(root/"editorial-review.json")
    if m.get("editorial_review_digest")!=digest(review):raise Hold("EDITORIAL_REVIEW_DIGEST_HOLD")
    from tools.meta_reels_editorial_v3 import check
    from tools.meta_reels_external_benchmark_v3 import summarize
    evidence=read_json(Path(__file__).resolve().parents[1]/"research/visionevideo-apify-historical-evidence-20261127.json")
    summarize(evidence)
    gate=check(review,evidence,m,tech)
    if gate["decision"]!="REVIEW_DOCUMENTED":raise Hold("EDITORIAL_HOLD:"+",".join(gate["errors"]))
    print("EDITORIAL_REVIEW_DOCUMENTED",",".join(gate["warnings"]),flush=True)
    return root,m,scan

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--bundle",required=True)
    parser.add_argument("--manifest-sha",required=True)
    parser.add_argument("--mode",choices=("shadow","schedule","queued"),default="shadow")
    args=parser.parse_args()
    root,m,scan=bundle(args.bundle,args.manifest_sha)
    ledger=D1Ledger(load_client())
    v,t,_=resolve_page_token();reader=NativeRead(v,t)
    if args.mode=="shadow":
        # No job registration, lock acquisition or Meta writes in shadow.
        inv=reader.inventory();hist=ledger.historical()
        known={str(x[k]) for x in hist for k in ("video","post")}
        matches=reader.reconcile(m,inv)
        unknown={str(x["id"]) for rows in inv.values() for x in rows}-known
        print("SHADOW",json.dumps({"history_count":len(hist),"unmapped_native_ids":len(unknown),"matching_counts":{k:len(x["matching_ids"]) for k,x in matches.items()},"copyright_scan_receipt_bound":True}),flush=True)
        return
    if args.mode=="queued":
        from tools.meta_reels_periodic_v3 import approved_entry
        if os.environ.get("GITHUB_EVENT_NAME")!="schedule":raise Hold("SCHEDULE_EVENT_REQUIRED")
        approved_entry(m,args.manifest_sha,os.environ.get("REELS_BUNDLE_RUN_ID",""))
    elif os.environ.get("REELS_OWNER_DISPATCH")!="CONFIRMED" or os.environ.get("GITHUB_EVENT_NAME")!="workflow_dispatch":
        raise Hold("MANUAL_OWNER_DISPATCH_REQUIRED")
    # timestamp() deliberately rejects fractional epochs.
    clock=lambda:int(time.time())
    import requests
    adapter=CoordinatorAdapter(ledger,reader,requests,t,m,scan,
        lambda vid,p:compare_cover(reader,vid,p),
        lambda vid,pid,manifest:post_audit(reader,vid,pid,manifest,root/"cover.jpg"),
        clock,enabled=True)
    for _ in range(10):
        row=step(ledger,adapter,clock,m,root/"reel.mp4",root/"cover.jpg")
        print("REELS_STATE",row["state"],flush=True)
        if row["state"] in ("SCHEDULE_CONFIRMED","POST_REVIEW_PENDING","PUBLISHED_VERIFIED"):
            return
        if row["state"] in ("START_INTENT","HOLD"):
            raise Hold("RECONCILIATION_REQUIRED")
    raise Hold("STEP_LIMIT")
if __name__=="__main__":
    try:main()
    except Hold as exc:
        # Only sanitized internal reason codes; no provider payload or secret.
        msg=str(exc)
        import re
        print("REELS_HOLD",msg if re.fullmatch(r"[A-Z0-9_:,]+",msg) else "UNCLASSIFIED",flush=True)
        sys.exit(1)
    except Exception as exc:
        print("REELS_HOLD",type(exc).__name__,flush=True)
        sys.exit(1)
