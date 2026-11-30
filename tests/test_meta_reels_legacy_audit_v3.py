import unittest
from tools.meta_reels_legacy_audit_v3 import audit
from tools.meta_reels_gate_v3 import PAGE
from tools.meta_reels_worker_v3 import Hold

class Reader:
    def inventory(self):
        return {"published_posts":[{"id":"p1"},{"id":"p2"}],"scheduled_posts":[],"video_reels":[{"id":"1"},{"id":"2"}]}
    def get(self,pid,fields):
        return {"permalink_url":"https://www.facebook.com/reel/"+pid[-1]+"/","is_published":True}
    def published_identity(self,vid,pid):
        return {"owner_page":PAGE,"native_published":True,"caption":"Musica: esempio. #Arte #Opera #VisioneVideo","title":"Opera","caption_video_agrees":True,"copyright_no_match":True,"privacy":"EVERYONE","hidden":False,"expired":False}
def good():
    return dict(duration=30,width=720,height=1280,full_decode=True,audio_present=True,lufs=-15,peak=-2,lra=4,opening_quiet_seconds=0,longest_quiet_seconds=0)
class TestLegacyAudit(unittest.TestCase):
    def test_complete_read_only(self):
        report=audit(Reader(),lambda _:good())
        self.assertEqual(len(report["rows"]),2)
        self.assertEqual(report["writes"],0)
        self.assertEqual(report["rows"][0]["state"],"TECHNICAL_NO_FLAGS")
        self.assertFalse(report["rows"][0]["rights_verified"])
    def test_absence_does_not_stop_next_reel(self):
        def inspect(vid):
            if vid=="1":raise Hold("AUDIO_STREAM_MISSING")
            return good()
        r=audit(Reader(),inspect)
        self.assertIn("AUDIO_STREAM_MISSING",r["rows"][0]["findings"])
        self.assertEqual(r["rows"][1]["state"],"TECHNICAL_NO_FLAGS")
    def test_detect_quiet_peak_and_silence(self):
        a=dict(good(),lufs=-24,peak=-1,opening_quiet_seconds=2,longest_quiet_seconds=5)
        r=audit(Reader(),lambda _:a)
        for flag in ("AUDIO_TOO_QUIET","AUDIO_PEAK_REVIEW","OPENING_QUIET_REVIEW","LONG_QUIET_REVIEW"):
            self.assertIn(flag,r["rows"][0]["findings"])
    def test_lookup_failure_keeps_coverage(self):
        reader=Reader()
        original=reader.get
        def get(pid,fields):
            if pid=="p1":raise RuntimeError("unavailable")
            return original(pid,fields)
        reader.get=get
        report=audit(reader,lambda _:good())
        self.assertEqual(report["unresolved_post_ids"],["p1"])
        self.assertEqual(report["reel_edge_ids_not_matched"],["1"])
        self.assertEqual(len(report["rows"]),1)
        self.assertEqual(report["rows"][0]["video_id"],"2")
    def test_watch_permalink(self):
        reader=Reader()
        reader.get=lambda pid,fields:dict(permalink_url="https://www.facebook.com/watch/?v="+pid[-1],is_published=True)
        report=audit(reader,lambda _:good())
        self.assertEqual(len(report["rows"]),2)
        self.assertEqual(report["unresolved_post_ids"],[])
        self.assertEqual(report["reel_edge_ids_not_matched"],[])
if __name__=="__main__":unittest.main()
