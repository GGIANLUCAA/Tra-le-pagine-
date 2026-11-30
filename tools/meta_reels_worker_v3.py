"""Resumable, fail-closed Reel orchestration core.

No built-in Meta write adapter, credentials, CLI or scheduled trigger.
A caller must supply independently verified evidence and a durable private
SQLite location shared by all workers for this page. Never use runner temp
storage in production. All external writes are journaled before invocation.
An ambiguous write is never repeated; recovery is read-only.
"""
import hashlib
import json
import sqlite3
from pathlib import Path
from tools.meta_reels_gate_v3 import manifest_gate, finish_gate, calendar_gate, post_gate, timestamp, PAGE

class Hold(RuntimeError):
    pass

def canonical(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)

def digest(x):
    return hashlib.sha256(canonical(x).encode()).hexdigest()

class Ledger:
    def __init__(self, path):
        if str(path)==":memory:":
            raise Hold("DURABLE_LEDGER_REQUIRED")
        self.db=sqlite3.connect(path, timeout=5, isolation_level=None)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute("""CREATE TABLE IF NOT EXISTS jobs (
            page TEXT NOT NULL, work TEXT NOT NULL, fingerprint TEXT NOT NULL,
            state TEXT NOT NULL, video TEXT, post TEXT, detail TEXT NOT NULL,
            PRIMARY KEY(page,work))""")
        self.db.execute("""CREATE TABLE IF NOT EXISTS reservations (
            page TEXT NOT NULL, work TEXT NOT NULL, slot INTEGER NOT NULL,
            PRIMARY KEY(page,work))""")
        self.db.execute("""CREATE TABLE IF NOT EXISTS events (
            seq INTEGER PRIMARY KEY AUTOINCREMENT, page TEXT, work TEXT,
            state TEXT, detail TEXT NOT NULL,
            created TEXT DEFAULT CURRENT_TIMESTAMP)""")
    def close(self): self.db.close()
    def load(self, work):
        row=self.db.execute("SELECT fingerprint,state,video,post,detail FROM jobs WHERE page=? AND work=?",(PAGE,work)).fetchone()
        if row is None:return None
        return dict(zip(("fingerprint","state","video","post","detail"),row[:4]+(json.loads(row[4]),)))
    def register(self, work, fingerprint, slot):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            row=self.load(work)
            if row is None:
                collision=self.db.execute("SELECT work FROM reservations WHERE page=? AND ABS(slot-?)<3600",(PAGE,slot)).fetchone()
                if collision:raise Hold("LOCAL_SLOT_RESERVED")
                self.db.execute("INSERT INTO reservations VALUES(?,?,?)",(PAGE,work,slot))
                self.db.execute("INSERT INTO jobs VALUES(?,?,?,?,?,?,?)",(PAGE,work,fingerprint,"NEW",None,None,"{}"))
                self.db.execute("INSERT INTO events(page,work,state,detail) VALUES(?,?,?,?)",(PAGE,work,"NEW","{}"))
            elif row["fingerprint"]!=fingerprint: raise Hold("WORK_ALREADY_REGISTERED_DIFFERENT_MANIFEST")
            self.db.execute("COMMIT")
        except BaseException:
            self.db.execute("ROLLBACK");raise
        return self.load(work)
    def advance(self, work, old, new, detail=None, video=None, post=None):
        detail=detail or {}
        self.db.execute("BEGIN IMMEDIATE")
        try:
            row=self.load(work)
            if row is None or row["state"]!=old:raise Hold("CONCURRENT_OR_STALE_TRANSITION")
            self.db.execute("UPDATE jobs SET state=?,video=?,post=?,detail=? WHERE page=? AND work=?",
                (new,video if video is not None else row["video"],post if post is not None else row["post"],canonical(detail),PAGE,work))
            self.db.execute("INSERT INTO events(page,work,state,detail) VALUES(?,?,?,?)",(PAGE,work,new,canonical(detail)))
            self.db.execute("COMMIT")
        except BaseException:
            self.db.execute("ROLLBACK");raise
        return self.load(work)

def file_check(path, sha, size=None):
    p=Path(path)
    if not p.is_file():raise Hold("MEDIA_MISSING")
    if size is not None and p.stat().st_size!=size:raise Hold("MEDIA_SIZE_MISMATCH")
    h=hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    if h.hexdigest()!=sha:raise Hold("MEDIA_HASH_MISMATCH")

# Immutable identity binds approval, caption, assets, slot and evidence references.
IMMUTABLE=("page_id","platform","work_id","version","format","master_sha256",
    "export_sha256","export_bytes","cover_sha256","caption","title","scheduled_at",
    "authorization_ref","listening_ref","rights_evidence_ref","policy_evidence_ref",
    "ai_disclosure_required","privacy","organic","boost","crosspost","custom_targeting",
    "artist","title_aliases","private_scan_digest","owner_authorized","editorial_approved",
    "listening_verified","rights_worldwide_commercial_verified","source_verified","full_decode",
    "audio_present","cover_visual_verified","caption_facts_verified","policy_review_verified",
    "ai_disclosure_reviewed","ai_disclosure_supported_and_set","voice_verified","credits_verified",
    "aspect_ratio","master_lufs","master_lra","editorial_review_digest")

def immutable_values(m):
    # Preserve the fingerprint of legacy non-subtitled jobs. Bind new captions.
    values={k:m.get(k) for k in IMMUTABLE}
    for k in ("subtitle_sha256","subtitle_default_locale","subtitle_translation_reviewed","music_tracks"):
        if k in m:values[k]=m[k]
    return values

class Worker:
    """Adapter protocol:
      preflight(manifest, known_video) -> fresh evidence mapping (no mutation)
      start() -> video ID (adapter retains validated upload URL privately)
      upload(id, file) -> True only on acknowledged transfer
      upload_readback(id) -> exact verified native transfer evidence or None
      cover(id, file) -> True only on acknowledgment
      cover_readback(id, file) -> True only on visual match
      finish_evidence(id, manifest) -> (private_scan, session, listings)
      finish(id, manifest) -> True only on acknowledgment
      calendar(id, manifest) -> (normalized rows, pagination_complete)
      published(id, post, manifest) -> observed mapping or None
    An adapter must never synthesize evidence, retry writes, or expose tokens.
    Only offline fake adapter exists until private durable storage and live
    evidence collector have been separately reviewed.
    """
    def __init__(self, ledger, adapter, clock):
        self.ledger,self.api,self.clock=ledger,adapter,clock
    def step(self, m, video_file, cover_file):
        work=m.get("work_id")
        if not isinstance(work,str) or not work.strip():raise Hold("WORK_ID_REQUIRED")
        if m.get("page_id")!=PAGE or m.get("owner_authorized") is not True:raise Hold("EXPLICIT_AUTH_REQUIRED")
        if not isinstance(m.get("title"),str) or not m["title"].strip():raise Hold("TITLE_REQUIRED")
        fp=digest(immutable_values(m))
        row=self.ledger.register(work,fp,timestamp(m["scheduled_at"]));state=row["state"];vid=row["video"]
        if state in ("START_INTENT","HOLD"):
            return row # unknown new session ID cannot be safely recovered automatically
        if state in ("FINISH_INTENT","FINISH_ACK","SCHEDULE_CONFIRMED","POST_REVIEW_PENDING","PUBLISHED_VERIFIED"):
            return self.reconcile(m,row)
        # Revalidate prior to every possible write, even on restart.
        file_check(video_file,m["export_sha256"],m["export_bytes"])
        file_check(cover_file,m["cover_sha256"])
        evidence=self.api.preflight(m,vid)
        if not isinstance(evidence,dict):raise Hold("PREFLIGHT_UNAVAILABLE")
        fresh_required=("calendar_complete","ledger_complete","lock_acquired","occupied_slots",
                        "matching_public_or_scheduled_count","unreconciled_session_count")
        if not all(k in evidence for k in fresh_required):raise Hold("FRESH_EVIDENCE_INCOMPLETE")
        # No adapter may rewrite immutable owner-approved metadata.
        merged=dict(m,**{k:evidence[k] for k in fresh_required})
        check=manifest_gate(merged,self.clock())
        if check["decision"]!="PASS":raise Hold("PREFLIGHT:"+",".join(check["errors"]))
        if state=="NEW":
            self.ledger.advance(work,state,"START_INTENT")
            new=self.api.start()
            if not isinstance(new,str) or not new.isdecimal():raise Hold("START_UNCERTAIN")
            return self.ledger.advance(work,"START_INTENT","SESSION_CREATED",video=new)
        if state=="SESSION_CREATED":
            self.ledger.advance(work,state,"UPLOAD_INTENT")
            if self.api.upload(vid,video_file) is not True:raise Hold("UPLOAD_UNCERTAIN")
            return self.ledger.advance(work,"UPLOAD_INTENT","UPLOAD_ACK")
        if state in ("UPLOAD_INTENT","UPLOAD_ACK"):
            proof=self.api.upload_readback(vid)
            if not isinstance(proof,dict) or proof.get("id")!=vid or proof.get("sha256")!=m["export_sha256"] or proof.get("bytes")!=m["export_bytes"] or proof.get("complete") is not True:raise Hold("UPLOAD_READBACK_HOLD")
            return self.ledger.advance(work,state,"UPLOAD_VERIFIED")
        if state=="UPLOAD_VERIFIED":
            self.ledger.advance(work,state,"COVER_INTENT")
            if self.api.cover(vid,cover_file) is not True:raise Hold("COVER_UNCERTAIN")
            return self.ledger.advance(work,"COVER_INTENT","COVER_ACK")
        if state in ("COVER_INTENT","COVER_ACK"):
            if self.api.cover_readback(vid,cover_file) is not True:raise Hold("COVER_READBACK_HOLD")
            return self.ledger.advance(work,state,"COVER_VERIFIED")
        if state=="COVER_VERIFIED":
            scan,session,lists=self.api.finish_evidence(vid,merged)
            if session.get("id")!=vid:raise Hold("SESSION_MISMATCH")
            check=finish_gate(merged,scan,session,lists)
            if check["decision"]!="PASS":raise Hold("FINISH_GATE:"+",".join(check["errors"]))
            if timestamp(m["scheduled_at"])-timestamp(self.clock())<900:raise Hold("SLOT_EXPIRED")
            self.ledger.advance(work,state,"FINISH_INTENT")
            if self.api.finish(vid,m) is not True:raise Hold("FINISH_UNCERTAIN")
            return self.ledger.advance(work,"FINISH_INTENT","FINISH_ACK")
        raise Hold("UNKNOWN_STATE")
    def reconcile(self,m,row):
        work,state,vid,post=m["work_id"],row["state"],row["video"],row["post"]
        if state in ("FINISH_INTENT","FINISH_ACK"):
            rows,complete=self.api.calendar(vid,m)
            expected=dict(work_id=work,video_id=vid,scheduled_at=m["scheduled_at"])
            check=calendar_gate(expected,rows,complete)
            if check["decision"]!="PASS":raise Hold("CALENDAR_READBACK_HOLD")
            found=next(x for x in rows if x.get("work_id")==work)
            return self.ledger.advance(work,state,"SCHEDULE_CONFIRMED",post=found["post_id"])
        observed=self.api.published(vid,post,m)
        if observed is None:return row
        expected=dict(m,video_id=vid,post_id=post)
        check=post_gate(expected,observed)
        new="PUBLISHED_VERIFIED" if check["decision"]=="PASS" and not check["warnings"] else "POST_REVIEW_PENDING"
        return self.ledger.advance(work,state,new,detail=check)
