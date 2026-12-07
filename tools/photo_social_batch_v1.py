"""Sequential batch executor, no automatic entrypoint.
All live transports and proof callbacks are injected by an authorized runner.
No test approval or cross-format proof is generated here.
"""
import time
from tools.photo_social_release_v1 import validate_package,release_one,require,Hold
from tools.photo_social_daily_planner import PAGE_ID,digest,canonical

def execute_batch(packet,approval,read_review,read_proof,read_blob,store,transport,lock,clock=time.time):
    """One explicit approval, one shared lock, ordered sends, stop on first uncertainty.
    read_proof must independently prove QA, current native inventory, and participation
    of all relevant writers. It must not derive approval from the gallery save.
    Revalidate after acquiring the lock and before each send.
    """
    require(approval.get("package_digest")==digest(packet) and approval.get("decision")=="approve_exact_schedule" and bool(approval.get("owner_evidence")),"EXACT_APPROVAL_REQUIRED")
    require(lock.acquire(),"PAGE_BUSY")
    done=[];failure=None
    try:
        # Validate all bytes before the first POST, not halfway through the batch.
        import hashlib
        rows=validate_package(packet,approval,read_review(),read_proof(),clock())
        blobs={}
        for row in rows:
            blob=read_blob(row)
            require(isinstance(blob,bytes) and hashlib.sha256(blob).hexdigest()==row["sha256"],"MEDIA_HASH_CHANGED")
            blobs[row["id"]]=blob
        for row in rows:
            require(lock.held(PAGE_ID),"LOCK_LOST")
            proof=read_proof()
            # Fresh inventory must classify our own confirmed IDs, and no new external
            # conflict may appear. Previous completed rows are part of the same packet.
            require(proof.get("calendar_complete") is True and proof.get("inventory_complete") is True and proof.get("shared_page_lock_proven") is True,"CROSS_FORMAT_PREFLIGHT_REQUIRED")
            require(proof.get("qa_verified") is True and proof.get("package_digest")==digest(packet) and 0<=clock()-proof.get("verified_at",0)<=600,"FRESH_QA_REQUIRED")
            require(read_review().get("savedAt")==packet.get("saved_review_at"),"REVIEW_CHANGED")
            require(canonical(row) not in set(proof.get("blocked_work_ids",[])) and row["sourceSha256"] not in set(proof.get("blocked_source_hashes",[])),"ALREADY_USED")
            from tools.photo_social_release_v1 import timestamp
            require(clock()+600<=timestamp(row["scheduled_at"]),"SLOT_EXPIRED")
            require(all(abs(timestamp(row["scheduled_at"])-x)>=5400 for x in proof.get("occupied_slots",[])),"CALENDAR_COLLISION")
            require(proof.get("remaining_capacity_ok") is True,"DAILY_CAPACITY_UNPROVEN")
            done.append(release_one(row,digest(packet),blobs[row["id"]],store,transport,lock))
    except Exception as e:
        failure=str(e) if isinstance(e,Hold) else "BATCH_OUTCOME_UNCERTAIN"
    # Never release the lock automatically after an uncertain or incomplete send.
    # An operator must reconcile native state before unlocking.
    if failure is None:
        try:
            require(lock.release(),"LOCK_RELEASE_UNCONFIRMED")
        except Exception:
            failure="LOCK_RELEASE_UNCONFIRMED"
    return {"package_digest":digest(packet),"confirmed":done,"confirmed_count":len(done),"requested":len(packet["rows"]),"status":"COMPLETE" if failure is None else "HOLD","reason":failure,"retry_automatically":False}
