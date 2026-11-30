"""Candidate D1 caption journal. No migration or external calls on import."""
import re
from tools.meta_reels_captions_v3 import LOCALES
from tools.meta_reels_gate_v3 import PAGE

class D1CaptionJournal:
    def __init__(self,client,work,fingerprint,manifest):
        if not isinstance(work,str) or not work or not re.fullmatch(r"[a-f0-9]{64}",fingerprint):
            raise ValueError("CAPTION_JOB_ID")
        from tools.meta_reels_worker_v3 import immutable_values,digest
        from tools.meta_reels_captions_v3 import manifest_ok
        if not manifest_ok(manifest) or manifest.get("page_id")!=PAGE or manifest.get("work_id")!=work or digest(immutable_values(manifest))!=fingerprint:
            raise ValueError("CAPTION_MANIFEST_MISMATCH")
        self.client,self.work,self.fp=client,work,fingerprint
        self.hashes=dict(manifest["subtitle_sha256"])
    def _args(self,vid,loc,sha):
        if not isinstance(vid,str) or not vid.isdecimal() or loc not in LOCALES or self.hashes[loc]!=sha:
            raise ValueError("CAPTION_JOURNAL_ID")
        return (PAGE,self.work,self.fp,vid,loc,sha)
    def claim(self,vid,loc,sha):
        rows=self.client.query("INSERT INTO reels_caption_intents(page,work,fingerprint,video,locale,sha) VALUES(?,?,?,?,?,?) ON CONFLICT(page,video,locale) DO NOTHING RETURNING state",self._args(vid,loc,sha))
        return rows==[{"state":"INTENT"}]
    def ack(self,vid,loc,sha):
        rows=self.client.query("UPDATE reels_caption_intents SET state='ACK' WHERE page=? AND work=? AND fingerprint=? AND video=? AND locale=? AND sha=? AND state='INTENT' RETURNING state",self._args(vid,loc,sha))
        return rows==[{"state":"ACK"}]
    def acknowledged(self,vid,loc,sha):
        rows=self.client.query("SELECT state FROM reels_caption_intents WHERE page=? AND work=? AND fingerprint=? AND video=? AND locale=? AND sha=?",self._args(vid,loc,sha))
        return rows==[{"state":"ACK"}]
