import hashlib
import tempfile
import unittest
from pathlib import Path
from tools.meta_reels_worker_v3 import Ledger, Worker, Hold
from test_meta_reels_gate_v3 import fixtures, NOW

class Fake:
    def __init__(self,m,scan,s,lists):
        self.m,self.scan,self.s,self.l=m,scan,s,lists
        self.calls=[];self.fail=None;self.visible=False
    def preflight(self,m,vid):return {k:m[k] for k in ('calendar_complete','ledger_complete','lock_acquired','occupied_slots','matching_public_or_scheduled_count','unreconciled_session_count')}
    def start(self):
        self.calls.append("start")
        if self.fail=="start":raise TimeoutError()
        return self.s["id"]
    def upload(self,vid,path):
        self.calls.append("upload")
        if self.fail=="upload":raise TimeoutError()
        return True
    def upload_readback(self,vid):return dict(id=vid,sha256=self.m["export_sha256"],bytes=self.m["export_bytes"],complete=True)
    def cover(self,vid,path):
        self.calls.append("cover")
        if self.fail=="cover":raise TimeoutError()
        return True
    def cover_readback(self,vid,path):return True
    def finish_evidence(self,vid,m):return self.scan,self.s,self.l
    def finish(self,vid,m):
        self.calls.append("finish")
        if self.fail=="finish":raise TimeoutError()
        return True
    def calendar(self,vid,m):
        return [dict(work_id=m["work_id"],video_id=vid,post_id="post1",scheduled_at=m["scheduled_at"])],True
    def published(self,vid,post,m):
        if not self.visible:return None
        row=dict(post_id=post,video_id=vid,caption=m["caption"],title=m["title"],privacy="EVERYONE",hidden=False,expired=False,matching_public_posts=1,served_lufs=-14.23,served_true_peak=-1.03,served_lra=16.8)
        for k in ("native_published","processing_complete","publishing_complete","copyright_no_match","cover_visual_match","served_full_decode","served_audio_present"):row[k]=True
        return row

class TestWorker(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=Path(self.tmp.name)
        self.video=self.path/"video.mp4";self.video.write_bytes(b"synthetic-video")
        self.cover=self.path/"cover.jpg";self.cover.write_bytes(b"synthetic-cover")
        self.m,self.scan,self.s,self.l=fixtures()
        self.m.update(title="The Lovers",export_sha256=hashlib.sha256(self.video.read_bytes()).hexdigest(),cover_sha256=hashlib.sha256(self.cover.read_bytes()).hexdigest(),export_bytes=self.video.stat().st_size,master_lufs=-17,master_lra=8.1)
        self.scan["sha256"]=self.m["export_sha256"]
        self.s.update(uploaded_sha256=self.m["export_sha256"],cover_sha256=self.m["cover_sha256"])
        self.s["status"]["uploading_phase"]["bytes_transferred"]=self.m["export_bytes"]
        self.fake=Fake(self.m,self.scan,self.s,self.l)
        self.open()
    def open(self):
        self.ledger=Ledger(self.path/"private.db")
        self.worker=Worker(self.ledger,self.fake,lambda:NOW)
    def tearDown(self):
        self.ledger.close();self.tmp.cleanup()
    def step(self):return self.worker.step(self.m,self.video,self.cover)
    def steps(self,n):
        for _ in range(n):self.step()
    def restart(self):
        self.ledger.close();self.open()
    def test_full_path(self):
        for expected in ("SESSION_CREATED","UPLOAD_ACK","UPLOAD_VERIFIED","COVER_ACK","COVER_VERIFIED","FINISH_ACK","SCHEDULE_CONFIRMED"):
            self.assertEqual(self.step()["state"],expected)
        self.fake.visible=True
        row=self.step()
        self.assertEqual(row["state"],"POST_REVIEW_PENDING")
        self.assertIn("POST_AUDIO_LEVEL_REVIEW",row["detail"]["warnings"])
        self.assertEqual(self.fake.calls,["start","upload","cover","finish"])
    def test_start_uncertain_never_repeated(self):
        self.fake.fail="start"
        with self.assertRaises(TimeoutError):self.step()
        self.restart();self.assertEqual(self.step()["state"],"START_INTENT")
        self.assertEqual(self.fake.calls,["start"])
    def test_upload_uncertain_reconciles(self):
        self.step();self.fake.fail="upload"
        with self.assertRaises(TimeoutError):self.step()
        self.restart();self.assertEqual(self.step()["state"],"UPLOAD_VERIFIED")
        self.assertEqual(self.fake.calls,["start","upload"])
    def test_cover_uncertain_reconciles(self):
        self.steps(3);self.fake.fail="cover"
        with self.assertRaises(TimeoutError):self.step()
        self.restart();self.assertEqual(self.step()["state"],"COVER_VERIFIED")
        self.assertEqual(self.fake.calls,["start","upload","cover"])
    def test_finish_uncertain_reconciles(self):
        self.steps(5);self.fake.fail="finish"
        with self.assertRaises(TimeoutError):self.step()
        self.restart();self.assertEqual(self.step()["state"],"SCHEDULE_CONFIRMED")
        self.assertEqual(self.fake.calls.count("finish"),1)
    def test_changed_caption(self):
        self.step();self.m["caption"]+=" changed"
        with self.assertRaises(Hold):self.step()
        self.assertEqual(self.fake.calls,["start"])
    def test_changed_media(self):
        self.video.write_bytes(b"other")
        with self.assertRaises(Hold):self.step()
        self.assertEqual(self.fake.calls,[])
    def test_no_authorization(self):
        self.m["owner_authorized"]=False
        with self.assertRaises(Hold):self.step()
        self.assertEqual(self.fake.calls,[])
    def test_duplicate_after_upload(self):
        self.steps(5);self.l["published_posts"]["matching_ids"]=["existing"]
        with self.assertRaises(Hold):self.step()
        self.assertNotIn("finish",self.fake.calls)
    def test_stale_transition(self):
        self.step()
        with self.assertRaises(Hold):self.ledger.advance(self.m["work_id"],"NEW","START_INTENT")
    def test_missing_readback_stops(self):
        self.steps(2);self.fake.upload_readback=lambda vid:None
        with self.assertRaises(Hold):self.step()
        self.assertEqual(self.fake.calls,["start","upload"])
    def test_local_slot_collision(self):
        self.step()
        m2=dict(self.m,work_id="OTHER_WORK")
        with self.assertRaisesRegex(Hold,"LOCAL_SLOT_RESERVED"):
            self.worker.step(m2,self.video,self.cover)
        self.assertEqual(self.fake.calls,["start"])
    def test_fresh_evidence_required(self):
        self.fake.preflight=lambda m,vid:{}
        with self.assertRaisesRegex(Hold,"FRESH_EVIDENCE_INCOMPLETE"):self.step()
        self.assertEqual(self.fake.calls,[])
    def test_adapter_cannot_rewrite_authorization(self):
        self.m["rights_worldwide_commercial_verified"]=False
        old=self.fake.preflight
        self.fake.preflight=lambda m,vid:dict(old(m,vid),rights_worldwide_commercial_verified=True)
        with self.assertRaises(Hold):self.step()
        self.assertEqual(self.fake.calls,[])
if __name__=="__main__":unittest.main()
