"""Compose native Meta reader, guarded writer and D1 ledger.

No automatic publication or default live flag. The approved manifest and
private scan receipt must be supplied by the owner-authorized workflow.
External side effects are at most once per journaled intent.
"""
import re
from tools.meta_reels_worker_v3 import Worker,Hold,digest,immutable_values,file_check
from tools.meta_reels_gate_v3 import PAGE,timestamp,manifest_gate
from tools.meta_reels_native_write_v3 import NativeWrite

class CoordinatorAdapter:
    def __init__(self,ledger,reader,http,token,manifest,scan,cover_compare,post_audit,clock,enabled=False,photo_guard=None):
        self.ledger,self.reader,self.m,self.scan=ledger,reader,manifest,scan
        self.cover_compare,self.post_audit,self.clock=cover_compare,post_audit,clock
        self.fp=digest(immutable_values(manifest))
        self.work=manifest["work_id"]
        if manifest.get("private_scan_digest")!=digest(scan):raise Hold("PRIVATE_SCAN_DIGEST_MISMATCH")
        self.writer=NativeWrite(reader.version,token,http,self.permit,enabled)
        self.cover_file=None
        # Optional scoped cross-format guard: never infer photo IDs from titles.
        self.photo_guard=photo_guard
    def permit(self,phase,vid,m):
        if digest(immutable_values(m))!=self.fp:return False
        if not self.ledger.owns_page(self.work,self.fp):return False
        if self.photo_guard is not None and not self.photo_guard.held():return False
        return self.ledger.consume_intent(self.work,self.fp,phase,vid)
    def preflight(self,m,vid):
        if digest(immutable_values(m))!=self.fp:raise Hold("MANIFEST_CHANGED")
        old=str(self.scan.get("id",""))
        if not old.isdecimal() or old==vid or self.scan.get("sha256")!=m["export_sha256"] or self.scan.get("closed_as_draft") is not True:raise Hold("PRIVATE_SCAN_RECEIPT_HOLD")
        o=self._session(old)
        copy=o.get("status",{}).get("copyright_check_status",{})
        if o.get("published") is not False or copy.get("status")!="complete" or copy.get("matches_found") is not False:raise Hold("PRIVATE_SCAN_READBACK_HOLD")
        inv=self.reader.inventory()
        matches=self.reader.reconcile(m,inv)
        hist=self.ledger.historical()
        if any(x.get("work")==self.work for x in hist):raise Hold("HISTORICAL_WORK_MATCH")
        known={str(x[k]) for x in hist for k in ("video","post")}
        # Include confirmed jobs created by this engine after history bootstrap.
        confirmed=self.ledger.client.query("SELECT video,post FROM reels_jobs WHERE page=? AND state IN ('SCHEDULE_CONFIRMED','POST_REVIEW_PENDING','PUBLISHED_VERIFIED')",(self.ledger.page,))
        known.update(str(x[k]) for x in confirmed for k in ("video","post") if x.get(k))
        if self.photo_guard is not None:
            if not self.photo_guard.held():raise Hold('PHOTO_PAGE_LOCK_LOST')
            known.update(self.photo_guard.verify(inv,known))
        # Never silently ignore records that have no usable identity.
        unresolved={x for row in matches.values() for x in row["unidentified_ids"] if x not in known}
        if unresolved:raise Hold("UNIDENTIFIED_NATIVE_RECORDS")
        # Reconcile the entire inventory, not just records with blank captions.
        # New live IDs outside our reviewed history require classification.
        unknown={str(x.get("id","")) for rows in inv.values() for x in rows}-known
        if unknown:raise Hold("NATIVE_HISTORY_INCOMPLETE")
        pending=self.ledger.client.query("SELECT COUNT(*) AS n FROM reels_jobs WHERE page=? AND work<>? AND state NOT IN ('SCHEDULE_CONFIRMED','POST_REVIEW_PENDING','PUBLISHED_VERIFIED')",(self.ledger.page,self.work))
        if len(pending)!=1 or type(pending[0].get("n")) is not int:raise Hold("LEDGER_SESSION_COUNT_UNKNOWN")
        count=sum(len(x["matching_ids"]) for x in matches.values())
        evidence=dict(calendar_complete=True,ledger_complete=True,lock_acquired=True,
                    occupied_slots=self.reader.calendar_slots(inv),matching_public_or_scheduled_count=count,
                    unreconciled_session_count=pending[0]["n"])
        # Evaluate before acquiring the real lock. The provisional value is
        # only for this check, never returned as proof until acquired.
        check=manifest_gate(dict(m,**evidence),self.clock())
        if check["decision"]!="PASS":raise Hold("PREFLIGHT:"+",".join(check["errors"]))
        if self.photo_guard is not None and not self.photo_guard.held():raise Hold('PHOTO_PAGE_LOCK_LOST')
        if not self.ledger.acquire_page(self.work,self.fp):raise Hold("PAGE_LOCKED")
        return evidence
    def start(self):
        return self.writer.start(self.m)
    def upload(self,vid,path):
        return self.writer.upload(vid,path,self.m)
    def _session(self,vid):
        row=self.reader.get(vid,"id,from,published,status")
        if str(row.get("id"))!=vid or str(row.get("from",{}).get("id"))!=PAGE:raise Hold("SESSION_OWNER_MISMATCH")
        return row
    def upload_readback(self,vid):
        row=self._session(vid)
        st=row.get("status",{}).get("uploading_phase",{})
        local=self.ledger.load(self.work)
        # Exact hash is derived from verified bytes passed to the uploader and
        # its durable acknowledgement, NOT a hash returned by Meta.
        # Ambiguous upload with no acknowledgement cannot prove exact bytes.
        if not local or local["state"]!="UPLOAD_ACK" or local["video"]!=vid:return None
        if st.get("status")!="complete" or st.get("bytes_transferred")!=self.m["export_bytes"]:return None
        return dict(id=vid,sha256=self.m["export_sha256"],bytes=st["bytes_transferred"],complete=True)
    def cover(self,vid,path):
        self.cover_file=path
        return self.writer.cover(vid,path,self.m)
    def cover_readback(self,vid,path):
        self.cover_file=path
        file_check(path,self.m["cover_sha256"])
        return self.cover_compare(vid,path) is True
    def finish_evidence(self,vid,m):
        old=str(self.scan.get("id",""))
        if not old.isdecimal() or old==vid or self.scan.get("sha256")!=m["export_sha256"]:raise Hold("SCAN_ID_OR_HASH_HOLD")
        o=self._session(old)
        copy=o.get("status",{}).get("copyright_check_status",{})
        if o.get("published") is not False or copy.get("status")!="complete" or copy.get("matches_found") is not False:raise Hold("PRIVATE_SCAN_READBACK_HOLD")
        if self.scan.get("closed_as_draft") is not True:raise Hold("PRIVATE_SCAN_RECEIPT_HOLD")
        local=self.ledger.load(self.work)
        if not local or local["state"]!="COVER_VERIFIED" or local["video"]!=vid:raise Hold("FINISH_INTENT_NOT_READY")
        if self.cover_file is None or not self.cover_readback(vid,self.cover_file):raise Hold("COVER_RECHECK_HOLD")
        current=self._session(vid)
        lists=self.reader.reconcile(m)
        if any(x.get("unidentified_ids") for x in lists.values()):
            known={str(x[k]) for x in self.ledger.historical() for k in ("video","post")}
            if any(set(x["unidentified_ids"])-known for x in lists.values()):raise Hold("NATIVE_INVENTORY_UNRESOLVED")
        return (dict(id=old,sha256=self.scan["sha256"],closed_as_draft=True,copyright_no_match=True),
                dict(id=vid,owner_page=PAGE,published=current.get("published"),status=current.get("status"),
                     uploaded_sha256=m["export_sha256"],upload_receipt_verified=True,finish_attempt_count=0,
                     preferred_cover_verified=True,cover_sha256=m["cover_sha256"]),lists)
    def finish(self,vid,m):
        # Fresh actual time; no fixed test timestamp in a production caller.
        return self.writer.finish(vid,m,self.clock())
    def calendar(self,vid,m):
        # Independent exact caption, explicit video attachment identity and
        # timestamp. An unsupported attachment field is HOLD, never guessed.
        rows=self.reader.edge("scheduled_posts","id,message,scheduled_publish_time,attachments{target}")
        out=[]
        for x in rows:
            targets=[str(a.get("target",{}).get("id","")) for a in x.get("attachments",{}).get("data",[])]
            if x.get("message")==m["caption"] and vid in targets:
                out.append(dict(work_id=self.work,video_id=vid,post_id=x["id"],scheduled_at=x["scheduled_publish_time"]))
        return out,True
    def published(self,vid,post,m):
        info=self.reader.published_identity(vid,post)
        if not info.get("native_published"):return None
        if info.get("owner_page")!=PAGE or not info.get("caption_video_agrees"):raise Hold("PUBLISHED_IDENTITY_HOLD")
        qa=self.post_audit(vid,post,m)
        if not isinstance(qa,dict):raise Hold("POST_QA_UNAVAILABLE")
        # Independent audit cannot override native identity fields.
        return dict(qa,**info)

def step(ledger,adapter,clock,manifest,video,cover):
    # Reattach the cover path after restart, never regenerate the asset.
    adapter.cover_file=cover
    worker=Worker(ledger,adapter,clock)
    row=worker.step(manifest,video,cover)
    if row["state"] in ("SCHEDULE_CONFIRMED","POST_REVIEW_PENDING","PUBLISHED_VERIFIED") and ledger.owns_page(adapter.work,adapter.fp):
        ledger.release_page(adapter.work,adapter.fp)
    return row
