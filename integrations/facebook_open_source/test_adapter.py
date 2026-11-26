import hashlib
import tempfile
import unittest
from pathlib import Path
from datetime import datetime,timedelta,timezone
from unittest.mock import Mock
from adapter import checked_plan,read_audit

class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup)
        p=Path(self.t.name); v=p/"sample.mp4"; c=p/"cover.jpg"
        v.write_bytes(b"mock video"); c.write_bytes(b"mock cover")
        h=lambda f: hashlib.sha256(f.read_bytes()).hexdigest()
        self.kw=dict(media_root=p,video=v,cover=c,video_sha=h(v),cover_sha=h(c),
                     duration_s=119,requested_kind="video",when=datetime.now(timezone.utc)+timedelta(hours=2),
                     title="Test",caption="Test",rights_confirmed=True,qa_confirmed=True,owner_authorized=True)
    def test_long_video_explicit(self):
        a=checked_plan(**self.kw); self.assertEqual(a["spec"]["kind"],"video")
        self.assertEqual(a["state"],"PLAN_ONLY"); self.assertFalse(a["live_write_enabled"])
    def test_short_reel(self):
        self.kw.update(duration_s=45,requested_kind="reel")
        self.assertEqual(checked_plan(**self.kw)["spec"]["kind"],"reel")
    def test_no_implicit_conversion(self):
        self.kw["requested_kind"]="reel"
        with self.assertRaises(ValueError): checked_plan(**self.kw)
    def test_wrong_cover(self):
        self.kw["cover_sha"]="0"*64
        with self.assertRaises(ValueError): checked_plan(**self.kw)
    def test_past_never_publishes(self):
        self.kw["when"]=datetime.now(timezone.utc)-timedelta(minutes=1)
        with self.assertRaises(ValueError): checked_plan(**self.kw)
    def test_missing_rights(self):
        self.kw["rights_confirmed"]=False
        with self.assertRaises(ValueError): checked_plan(**self.kw)
    def test_read_duplicate(self):
        c=Mock(); c.get_scheduled_posts.return_value=[{"id":"1","message":"Hugo Simberg"}]
        c.get_recent_posts.return_value=[]
        a=read_audit(c,("Simberg",)); self.assertEqual(a["scheduled_matches"][0]["id"],"1")
        self.assertEqual(len(c.mock_calls),2)
