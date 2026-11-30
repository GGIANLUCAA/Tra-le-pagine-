"""Private SQLite journal for caption draft tests. No provider calls.
Use only a persistent private disk shared by the test invocations. Not D1.
"""
import sqlite3,re
from pathlib import Path
from tools.meta_reels_captions_v3 import LOCALES

class CaptionJournal:
    def __init__(self,path):
        if str(path)==":memory:" or not Path(path).is_absolute():raise ValueError("PERSISTENT_PATH_REQUIRED")
        self.db=sqlite3.connect(path,timeout=10,isolation_level=None)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute("""CREATE TABLE IF NOT EXISTS caption_intents(
            video TEXT NOT NULL, locale TEXT NOT NULL, sha TEXT NOT NULL,
            state TEXT NOT NULL CHECK(state IN ('INTENT','ACK')),
            PRIMARY KEY(video,locale))""")
    def close(self):self.db.close()
    def _valid(self,vid,loc,sha):
        if not isinstance(vid,str) or not vid.isdecimal() or loc not in LOCALES or not re.fullmatch(r"[a-f0-9]{64}",sha):
            raise ValueError("CAPTION_JOURNAL_ID")
    def claim(self,vid,loc,sha):
        self._valid(vid,loc,sha)
        r=self.db.execute("INSERT INTO caption_intents VALUES(?,?,?,'INTENT') ON CONFLICT(video,locale) DO NOTHING",(vid,loc,sha))
        return r.rowcount==1
    def ack(self,vid,loc,sha):
        self._valid(vid,loc,sha)
        r=self.db.execute("UPDATE caption_intents SET state='ACK' WHERE video=? AND locale=? AND sha=? AND state='INTENT'",(vid,loc,sha))
        return r.rowcount==1
    def acknowledged(self,vid,loc,sha):
        self._valid(vid,loc,sha)
        return self.db.execute("SELECT state FROM caption_intents WHERE video=? AND locale=? AND sha=?",(vid,loc,sha)).fetchone()==("ACK",)
