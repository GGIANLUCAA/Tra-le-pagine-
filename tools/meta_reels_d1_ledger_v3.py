"""D1-backed ledger interface for the reusable worker.

Candidate: not activated by a live workflow. Uses the deployed schema and
D1Client transport. Persistent state is authoritative; detailed post QA
are stored in the dedicated D1 evidence table as sanitized gate results.
"""
from tools.meta_reels_gate_v3 import PAGE
from tools.meta_reels_worker_v3 import Hold,canonical
import json
import re

class D1Ledger:
    def __init__(self, client, page=PAGE):
        self.client,self.page=client,page
    def load(self,work):
        rows=self.client.query("SELECT fingerprint,state,video,post,revision,slot FROM reels_jobs WHERE page=? AND work=?",(self.page,work))
        if not rows:return None
        if len(rows)!=1:raise Hold("LEDGER_NOT_UNIQUE")
        row=rows[0]
        if type(row.get("revision")) is not int:raise Hold("LEDGER_REVISION_INVALID")
        receipt=self.client.query("SELECT state,evidence_json FROM reels_qa_receipts WHERE page=? AND work=? AND revision=?",(self.page,work,row["revision"]))
        if len(receipt)>1:raise Hold("QA_RECEIPT_NOT_UNIQUE")
        if receipt and receipt[0]["state"]!=row["state"]:raise Hold("QA_RECEIPT_STATE_MISMATCH")
        detail=json.loads(receipt[0]["evidence_json"]) if receipt else {}
        return dict(row,detail=detail)
    def register(self,work,fingerprint,slot):
        row=self.load(work)
        if row is not None:
            if row["fingerprint"]!=fingerprint or row["slot"]!=slot:raise Hold("WORK_ALREADY_REGISTERED_DIFFERENT_MANIFEST")
            return row
        # The database trigger prevents slot collisions. Never retry an
        # ambiguous insert; the next invocation must start with readback.
        rows=self.client.query("INSERT INTO reels_jobs(page,work,fingerprint,slot) VALUES(?,?,?,?) RETURNING state,revision",(self.page,work,fingerprint,slot))
        if rows!=[{"state":"NEW","revision":0}]:raise Hold("LEDGER_REGISTER_UNCONFIRMED")
        row=self.load(work)
        if not row or row["fingerprint"]!=fingerprint or row["slot"]!=slot:raise Hold("LEDGER_REGISTER_READBACK_HOLD")
        return row
    def advance(self,work,old,new,detail=None,video=None,post=None):
        row=self.load(work)
        if not row or row["state"]!=old:raise Hold("CONCURRENT_OR_STALE_TRANSITION")
        if detail:
            # Store only fixed, sanitized gate result, never caption, token,
            # source URLs, raw provider responses, or approval contents.
            if set(detail)!={"decision","errors","warnings"} or detail["decision"] not in ("PASS","HOLD"):
                raise Hold("QA_DETAIL_INVALID")
            for key in ("errors","warnings"):
                if not isinstance(detail[key],list) or any(not isinstance(x,str) or not re.fullmatch(r"[A-Z0-9_]+",x) for x in detail[key]):
                    raise Hold("QA_DETAIL_INVALID")
            payload=canonical(detail)
            if len(payload)>8192:raise Hold("QA_DETAIL_TOO_LARGE")
            # Write ahead of transition; a competing or interrupted write
            # can only proceed if the already stored evidence is identical.
            self.client.query("INSERT INTO reels_qa_receipts(page,work,revision,state,evidence_json) VALUES(?,?,?,?,?) ON CONFLICT(page,work,revision) DO NOTHING RETURNING revision",(self.page,work,row["revision"]+1,new,payload))
            proof=self.client.query("SELECT state,evidence_json FROM reels_qa_receipts WHERE page=? AND work=? AND revision=?",(self.page,work,row["revision"]+1))
            if proof!=[{"state":new,"evidence_json":payload}]:raise Hold("QA_RECEIPT_CONFLICT")
        updated=self.client.transition(self.page,work,row["fingerprint"],row["revision"],old,new,video,post)
        if updated is None:raise Hold("CONCURRENT_OR_STALE_TRANSITION")
        result=self.load(work)
        if not result or result["revision"]!=row["revision"]+1 or result["state"]!=new:raise Hold("LEDGER_ADVANCE_READBACK_HOLD")
        return result
    def consume_intent(self,work,fingerprint,phase,vid):
        # Caller must pass approved manifest fingerprint; not an auth
        # substitute. A matching intent is consumed exactly once.
        row=self.load(work)
        if not row or row["fingerprint"]!=fingerprint or row["state"]!=phase+"_INTENT" or row["video"]!=vid:return False
        return self.client.consume_permit(self.page,work,row["revision"],phase) is True

    def acquire_page(self,work,fingerprint):
        row=self.load(work)
        if not row or row["fingerprint"]!=fingerprint:raise Hold("LOCK_JOB_MISMATCH")
        self.client.query("INSERT INTO reels_page_lock(page,work,fingerprint) VALUES(?,?,?) ON CONFLICT(page) DO NOTHING RETURNING work",(self.page,work,fingerprint))
        return self.owns_page(work,fingerprint)
    def owns_page(self,work,fingerprint):
        rows=self.client.query("SELECT work,fingerprint FROM reels_page_lock WHERE page=?",(self.page,))
        return rows==[{"work":work,"fingerprint":fingerprint}]
    def release_page(self,work,fingerprint):
        rows=self.client.query("DELETE FROM reels_page_lock WHERE page=? AND work=? AND fingerprint=? RETURNING work",(self.page,work,fingerprint))
        return rows==[{"work":work}]
    def historical(self):
        return self.client.query("SELECT video,post,work,title,observed_at FROM reels_history WHERE page=?",(self.page,))
