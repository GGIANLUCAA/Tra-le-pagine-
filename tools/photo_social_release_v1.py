"""Photo-only scheduling state machine. Dependency-injected transport/store.
No live entry point, no credentials, no automatic approval.
Production adapters must implement durable conditional writes and shared page lock.
"""
import datetime as dt
import hashlib
import json
import re
from collections import Counter
from zoneinfo import ZoneInfo
from tools.photo_social_daily_planner import PAGE_ID, digest, canonical

TZ=ZoneInfo("Europe/Rome")
class Hold(RuntimeError): pass

def require(cond, reason):
    if not cond: raise Hold(reason)

def numeric_id(s):
    return isinstance(s,str) and bool(re.fullmatch(r"[0-9]+",s))

def native_post_id(s):
    return isinstance(s,str) and bool(re.fullmatch(PAGE_ID+r"_[0-9]+",s))

def timestamp(t):
    x=dt.datetime.fromisoformat(t)
    require(x.tzinfo is not None,"TIMEZONE_REQUIRED")
    return int(x.timestamp())

def validate_package(packet,approval,review,proof,now):
    require(packet.get("page_id")==PAGE_ID and packet.get("schema")=="photo_pilot_release_candidate_v1","PAGE_OR_SCHEMA")
    require(packet.get("publish") is False and packet.get("release_approved") is False,"IMMUTABLE_CANDIDATE_REQUIRED")
    require(approval.get("page_id")==PAGE_ID and approval.get("package_digest")==digest(packet) and approval.get("decision")=="approve_exact_schedule" and bool(approval.get("owner_evidence")),"EXACT_OWNER_APPROVAL_REQUIRED")
    require(review.get("savedAt")==packet.get("saved_review_at") and not review.get("requests") and not review.get("note"),"REVIEW_CHANGED")
    rows=packet["rows"]
    require(1<=len(rows)<=5 and review.get("order",[])[:len(rows)]==[r["id"] for r in rows],"PILOT_ORDER_OR_SIZE")
    require(proof.get("calendar_complete") is True and proof.get("inventory_complete") is True and proof.get("shared_page_lock_proven") is True,"CROSS_FORMAT_PREFLIGHT_REQUIRED")
    require(proof.get("package_digest")==digest(packet) and proof.get("qa_verified") is True,"QA_REQUIRED")
    require(0<=now-proof.get("verified_at",0)<=600,"STALE_PREFLIGHT")
    require(len({canonical(r) for r in rows})==len(rows) and len({r["sourceSha256"] for r in rows})==len(rows),"DUPLICATE_WORK")
    used=set(proof.get("blocked_work_ids",[]));hashes=set(proof.get("blocked_source_hashes",[]))
    slots=[];days=Counter()
    for r in rows:
        require(canonical(r) not in used and r["sourceSha256"] not in hashes,"ALREADY_USED")
        require(r["license"] in {"CC0","Public Domain"} and bool(r["caption"]) and min(r["width"],r["height"])>=1080,"MEDIA_OR_RIGHTS")
        require(all(re.fullmatch("[a-f0-9]{64}",r[k]) for k in ("sha256","sourceSha256")),"HASH_FORMAT")
        t=timestamp(r["scheduled_at"]);require(now+600<=t<=now+75*86400,"SLOT_EXPIRED_OR_OUTSIDE_WINDOW")
        require(all(abs(t-x)>=90*60 for x in slots+proof.get("occupied_slots",[])),"CALENDAR_COLLISION")
        slots.append(t);day=dt.datetime.fromtimestamp(t,TZ).date().isoformat()
        days[day]+=1
        require(days[day]<=3 and days[day]+proof.get("existing_daily_totals",{}).get(day,0)<=5,"DAILY_LIMIT")
    require(slots==sorted(slots),"SLOT_ORDER")
    return rows

def release_one(row,packet_digest,blob,store,transport,lock):
    """Call only after validation and with a currently held shared page lock.
    store.reserve(key, intent) must atomically create and durably read back.
    store.transition(key, expected, new) must durably compare-and-set.
    transport.upload_private(bytes) -> photo ID; schedule(photo_id, message, unix)
    -> PagePost ID; confirm(post_id, photo_id, message, unix) -> exact readback bool.
    Never retry a write on timeout, rejected/invalid response or readback failure.
    """
    require(lock.held(PAGE_ID),"PAGE_LOCK_REQUIRED")
    require(hashlib.sha256(blob).hexdigest()==row["sha256"],"MEDIA_HASH_CHANGED")
    # Identity rather than a mutable caption or slot: same work never creates another intent.
    key=digest({"page":PAGE_ID,"work":canonical(row)})
    intent={"state":"publishing","page_id":PAGE_ID,"canonical_id":canonical(row),"source_sha256":row["sourceSha256"],"image_sha256":row["sha256"],"package_digest":packet_digest,"scheduled_at":row["scheduled_at"],"format":"photo"}
    require(store.reserve(key,intent),"EXISTING_INTENT_HOLD")
    require(store.get(key)==intent,"INTENT_READBACK_REQUIRED")
    current=intent
    try:
        require(lock.held(PAGE_ID),"LOCK_LOST")
        photo_id=transport.upload_private(blob)
        require(numeric_id(photo_id),"PHOTO_ID_UNCONFIRMED")
        new={**current,"state":"uploaded_private","photo_id":photo_id}
        require(store.transition(key,current,new),"UPLOAD_RECEIPT_FAILED");current=new
        require(lock.held(PAGE_ID),"LOCK_LOST")
        new={**current,"state":"scheduling"}
        require(store.transition(key,current,new),"SCHEDULE_INTENT_FAILED");current=new
        post_id=transport.schedule(photo_id,row["caption"],timestamp(row["scheduled_at"]))
        require(native_post_id(post_id),"POST_ID_UNCONFIRMED")
        new={**current,"state":"accepted","post_id":post_id}
        require(store.transition(key,current,new),"ACCEPTANCE_RECEIPT_FAILED");current=new
        require(transport.confirm(post_id,photo_id,row["caption"],timestamp(row["scheduled_at"])) is True,"CALENDAR_READBACK_REQUIRED")
        new={**current,"state":"scheduled"}
        require(store.transition(key,current,new),"FINAL_RECEIPT_FAILED")
        return new
    except Exception:
        # Even if this transition fails, the pre-existing nonterminal intent blocks reuse.
        try:store.transition(key,current,{**current,"state":"uncertain"})
        except Exception:pass
        raise Hold("RECONCILE_BEFORE_ANY_RETRY") from None

def upload_fields():
    return {"published":"false","temporary":"true"}

def schedule_fields(photo_id,caption,unix):
    require(numeric_id(photo_id),"PHOTO_ID")
    return {"message":caption,"attached_media[0]":json.dumps({"media_fbid":photo_id},separators=(",",":")),"published":"false","scheduled_publish_time":str(unix),"unpublished_content_type":"SCHEDULED"}
