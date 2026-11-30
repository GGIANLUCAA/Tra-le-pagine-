"""Offline SQL trigger tests, with minimal parent tables as fixtures."""
import sqlite3
import unittest
from pathlib import Path
class CaptionLedgerTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("CREATE TABLE reels_jobs(page TEXT,work TEXT,fingerprint TEXT,video TEXT,state TEXT,PRIMARY KEY(page,work)); CREATE TABLE reels_page_lock(page TEXT PRIMARY KEY,work TEXT,fingerprint TEXT);")
        self.db.executescript(Path("integrations/meta-reels-v3/ledger-captions-v1.sql").read_text())
        self.db.execute("INSERT INTO reels_jobs VALUES(?,?,?,?,?)",("page","work","a"*64,"123","COVER_VERIFIED"))
    def tearDown(self):self.db.close()
    def lock(self):self.db.execute("INSERT INTO reels_page_lock VALUES(?,?,?)",("page","work","a"*64))
    def claim(self,video="123",locale="it_IT",fingerprint="a"*64):
        return self.db.execute("INSERT INTO reels_caption_intents(page,work,fingerprint,video,locale,sha) VALUES(?,?,?,?,?,?) ON CONFLICT(page,video,locale) DO NOTHING RETURNING state",("page","work",fingerprint,video,locale,"b"*64)).fetchall()
    def test_requires_lock(self):
        with self.assertRaises(sqlite3.IntegrityError):self.claim()
    def test_wrong_identity(self):
        self.lock()
        for args in (dict(video="999"),dict(fingerprint="c"*64),dict(locale="xx_XX")):
            with self.subTest(args=args):
                with self.assertRaises(sqlite3.IntegrityError):self.claim(**args)
    def test_once_and_history(self):
        self.lock()
        self.assertEqual(self.claim(),[("INTENT",)])
        self.assertEqual(self.claim(),[])
        with self.assertRaises(sqlite3.IntegrityError):self.db.execute("UPDATE reels_caption_intents SET state='ACK',sha=?",("c"*64,))
        self.assertEqual(self.db.execute("UPDATE reels_caption_intents SET state='ACK' WHERE state='INTENT' RETURNING state").fetchall(),[("ACK",)])
        with self.assertRaises(sqlite3.IntegrityError):self.db.execute("UPDATE reels_caption_intents SET state='ACK'")
        with self.assertRaises(sqlite3.IntegrityError):self.db.execute("DELETE FROM reels_caption_intents")
    def test_no_late_upload(self):
        self.lock()
        self.db.execute("UPDATE reels_jobs SET state='FINISH_INTENT'")
        with self.assertRaises(sqlite3.IntegrityError):self.claim(locale="en_US")
