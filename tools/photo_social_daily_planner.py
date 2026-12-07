"""Private daily photo planning only. No publish/schedule endpoint and no inferred owner approval."""
import datetime as dt
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo
from tools.photo_social_gate_v2 import norm

PAGE_ID="1510949542095441"
BASE="v65-20-2c734d3e"
TZ=ZoneInfo("Europe/Rome")
BLOCKING={"scheduled","publishing","published","uncertain","uploaded_private","scheduling","accepted","failed"}
def digest(x):
    return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def canonical(d):
    u=urlsplit(d.get("sourceUrl",""))
    host=u.hostname or ""
    if host.startswith("www."):host=host[4:]
    path=u.path.rstrip("/")
    if host=="nga.gov" and re.fullmatch(r"/artworks/\d+",path):return "nga:"+path.split("/")[-1]
    if host=="clevelandart.org" and re.fullmatch(r"/art/\d+\.\d+",path):return "cma:"+path.split("/")[-1]
    if host=="metmuseum.org" and re.fullmatch(r"/art/collection/search/\d+",path):return "met:"+path.split("/")[-1]
    if host=="api.smk.dk" and u.query.startswith("object_number="):return "smk:"+u.query.split("=")[1]
    return d.get("canonicalId") or "artist-title:"+norm(d["artist"])+":"+norm(d["title"])

def pool_from_source(path):
    lines=Path(path).read_text().splitlines()
    out=[]
    for key in ("const DRAFTS=","const RESERVES="):
        out+=json.loads(next(x for x in lines if x.startswith(key))[len(key):-1])
    if len({x["id"] for x in out})!=len(out):raise ValueError("POOL_ID_DUPLICATE")
    if len({canonical(x) for x in out})!=len(out):raise ValueError("POOL_CANONICAL_DUPLICATE")
    if len({x["images"][0]["sourceSha256"] for x in out})!=len(out):raise ValueError("POOL_SOURCE_DUPLICATE")
    return out

def load_release_ledger(legacy_path="queue/photo-social-release-ledger-v1.json",runtime_dir="queue/photo-social-runtime/v1"):
    """Merge durable runtime intentions into the planning ledger, fail closed on malformed data."""
    ledger=json.loads(Path(legacy_path).read_text())
    if ledger.get("page_id")!=PAGE_ID or not isinstance(ledger.get("entries"),list):
        raise ValueError("LEDGER_FORMAT")
    for path in sorted(Path(runtime_dir).glob("*.json")):
        row=json.loads(path.read_text())
        if path.name=="page-"+PAGE_ID+"-lock.json":
            if row.get("page_id")!=PAGE_ID or row.get("state") not in {"held","released"}:
                raise ValueError("LOCK_FORMAT")
            if row["state"]=="held":ledger["page_lock_held"]=True
            continue
        if row.get("page_id")!=PAGE_ID or row.get("format")!="photo" or row.get("state") not in BLOCKING or not isinstance(row.get("canonical_id"),str) or not re.fullmatch(r"[a-f0-9]{64}",str(row.get("source_sha256",""))):
            raise ValueError("RUNTIME_LEDGER_FORMAT")
        if path.stem!=digest({"page":PAGE_ID,"work":row["canonical_id"]}):
            raise ValueError("RUNTIME_LEDGER_KEY")
        ledger["entries"].append(row)
    return ledger

def plan(pool,review,ledger,inventory,*,day,target=20):
    """Plan a review queue without altering user composition or assuming approval."""
    if not 15<=target<=25:raise ValueError("TARGET_RANGE")
    if inventory.get("page_id")!=PAGE_ID:raise ValueError("PAGE_MISMATCH")
    if ledger.get("page_id")!=PAGE_ID:raise ValueError("LEDGER_PAGE_MISMATCH")
    if review and review.get("base")!=BASE:raise ValueError("STALE_REVIEW")
    byid={d["id"]:d for d in pool}
    selected=review.get("order",[]) if review else [x["id"] for x in pool if x.get("position",0)>0]
    if len(set(selected))!=len(selected) or any(x not in byid for x in selected):raise ValueError("BAD_REVIEW_ORDER")
    excluded=set()
    blocked_hashes=set()
    for x in ledger.get("entries",[]):
        if x.get("state") in BLOCKING:
            excluded.add(x["canonical_id"]);blocked_hashes.add(x.get("source_sha256"))
    excluded.update(inventory.get("matched_photo_work_ids",[]))
    # Unknown native photo or unverified calendar means all release remains on hold.
    unknown=inventory.get("unmatched_photo_posts",[])
    gates=[]
    if ledger.get("page_lock_held"):gates.append("PAGE_RELEASE_LOCK_HELD")
    if not inventory.get("published_complete"):gates.append("PUBLISHED_INVENTORY_INCOMPLETE")
    if not inventory.get("scheduled_complete"):gates.append("NATIVE_CALENDAR_INCOMPLETE")
    if unknown:gates.append("UNMATCHED_NATIVE_PHOTOS")
    if inventory.get("ambiguous_posts"):gates.append("UNCLASSIFIED_NATIVE_POSTS")
    gates+=["OWNER_EXACT_PACKAGE_APPROVAL_REQUIRED","FACTUAL_RIGHTS_VISUAL_RELEASE_QA_REQUIRED","WRITER_CROSS_FORMAT_COMPATIBILITY_NOT_PROVEN"]
    # Preserve current owner's order; do not silently fill their explicit selection with reserves.
    chosen=[]
    for ident in selected:
        d=byid[ident];a=d["images"][0]
        if canonical(d) in excluded or a["sourceSha256"] in blocked_hashes:continue
        if (review or {}).get("requests",{}).get(ident) in {"remove","replace","crop","move"}:continue
        if len(chosen)>=target:break
        row={"id":ident,"canonical_id":canonical(d),"artist":d["artist"],"title":d["title"],"source_sha256":a["sourceSha256"],"image_sha256":a["sha256"],"source_url":d["sourceUrl"],"license":a["license"],"caption":d["caption"],"state":"REVIEW_REQUIRED","release_approved":False}
        chosen.append(row)
    reserve_count=sum(1 for x in pool if x["id"] not in selected and canonical(x) not in excluded and x["images"][0]["sourceSha256"] not in blocked_hashes)
    return {"schema":"photo_daily_plan_v1","page_id":PAGE_ID,"day":day,"timezone":"Europe/Rome","target_prepared":target,"planned_count":len(chosen),"reserve_count":reserve_count,"review_saved":bool(review),"review_saved_at":(review or {}).get("savedAt"),"review_digest":digest(review) if review else None,"inventory_digest":digest(inventory),"ledger_digest":digest(ledger),"release_gates":gates,"publish":False,"rows":chosen,"package_digest":digest({"day":day,"rows":chosen})}

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("--inventory",required=True);p.add_argument("--ledger",required=True);p.add_argument("--review")
    p.add_argument("--day",default=dt.datetime.now(TZ).date().isoformat());p.add_argument("--target",type=int,default=20)
    p.add_argument("--source",default="integrations/video_library_laboratorio/facebook-preview-v1.mjs")
    args=p.parse_args()
    load=lambda path:json.loads(Path(path).read_text()) if path else None
    print(json.dumps(plan(pool_from_source(args.source),load(args.review),load_release_ledger(args.ledger),load(args.inventory),day=args.day,target=args.target),ensure_ascii=False,indent=2))
