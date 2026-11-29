"""D1-backed ledger interface for the reusable worker.

Candidate: not activated by a live workflow. Uses the deployed schema and
D1Client transport. Persistent state is authoritative; detailed post QA
still requires a separate private receipt store before live deployment.
"""
from tools.meta_reels_gate_v3 import PAGE
from tools.meta_reels_worker_v3 import Hold

class D1Ledger:
    def __init__(self, client, page=PAGE):
        self.client,self.page=client,page
    def load(self,work):
        rows=self.client.query("SELECT fingerprint,state,video,post,revision,slot FROM reels_jobs WHERE page=? AND work=?",(self.page,work))
        if not rows:return None
        if len(rows)!=1:raise Hold("LEDGER_NOT_UNIQUE")
        row=rows[0]
        if type(row.get("revision")) is not int:raise Hold("LEDGER_REVISION_INVALID")
        return dict(row,detail={})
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
        # No loss of QA detail: refuse to advance until a private durable
        # evidence sink is implemented. No fake completion.
        if detail:raise Hold("PRIVATE_DETAIL_STORE_REQUIRED")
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
