import hashlib,tempfile,unittest
from pathlib import Path
from tools.meta_reels_coordinator_v3 import CoordinatorAdapter,step
from tools.meta_reels_d1_ledger_v3 import D1Ledger
from tools.meta_reels_native_read_v3 import NativeRead
from tools.meta_reels_worker_v3 import Hold,digest
from tools.meta_reels_gate_v3 import PAGE
from test_meta_reels_d1_ledger_v3 import LocalClient
from test_meta_reels_gate_v3 import fixtures,NOW

class Reply:
    status_code=200
    def __init__(self,j):self.j=j
    def json(self):return self.j

class FakeNative(NativeRead):
    def __init__(self,m,scan,session):
        self.version="v27.0";self.m=m;self.scan=scan;self.session=session
        self.calls=[];self.scheduled=[];self.visible=False;self.fail_finish=False
        self.cover_set=False
    def inventory(self):
        return {"published_posts":[],"scheduled_posts":self.scheduled,"video_reels":[]}
    def edge(self,edge,fields):return self.inventory()[edge]
    def get(self,path,fields):
        if path==self.scan["id"]:
            return dict(id=path,from_ignored=True,**{"from":{"id":PAGE}},published=False,status={"copyright_check_status":{"status":"complete","matches_found":False}})
        if path==self.session["id"]:
            return dict(id=path,**{"from":{"id":PAGE}},published=True,status=self.session["status"])
        raise AssertionError("unexpected path")
    def post(self,url,**kw):
        data=kw.get("data")
        if isinstance(data,dict) and data.get("upload_phase")=="start":
            self.calls.append("start")
            return Reply({"video_id":self.session["id"],"upload_url":"https://rupload.facebook.com/video-upload/123"})
        if url.startswith("https://rupload.facebook.com"):
            self.calls.append("upload");return Reply({"success":True})
        if url.endswith("/thumbnails"):
            self.calls.append("cover");self.cover_set=True;return Reply({"success":True})
        if isinstance(data,dict) and data.get("upload_phase")=="finish":
            self.calls.append("finish")
            self.scheduled=[dict(id="post1",message=self.m["caption"],scheduled_publish_time=self.m["scheduled_at"],attachments={"data":[{"target":{"id":self.session["id"]}}]})]
            if self.fail_finish:raise TimeoutError()
            return Reply({"success":True})
        raise AssertionError("unexpected write")
    def published_identity(self,vid,pid):
        if not self.visible:return {"native_published":False}
        return dict(video_id=vid,post_id=pid,owner_page=PAGE,native_published=True,processing_complete=True,publishing_complete=True,copyright_no_match=True,caption_video_agrees=True,caption=self.m["caption"],title=self.m["title"],privacy="EVERYONE",hidden=False,expired=False)

class TestCoordinator(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        d=Path(self.tmp.name);self.video=d/"v.mp4";self.cover=d/"c.jpg"
        self.video.write_bytes(b"synthetic-video");self.cover.write_bytes(b"synthetic-cover")
        self.m,self.scan,self.session,_=fixtures()
        self.m.update(title="The Lovers",artist="James Tissot",title_aliases=["The Lovers"],export_sha256=hashlib.sha256(self.video.read_bytes()).hexdigest(),cover_sha256=hashlib.sha256(self.cover.read_bytes()).hexdigest(),export_bytes=self.video.stat().st_size,master_lufs=-17,master_lra=8.1)
        self.scan["sha256"]=self.m["export_sha256"]
        self.m["private_scan_digest"]=digest(self.scan)
        self.session["status"]["uploading_phase"]["bytes_transferred"]=self.m["export_bytes"]
        self.reader=FakeNative(self.m,self.scan,self.session)
        self.client=LocalClient();self.ledger=D1Ledger(self.client)
        self.adapter=CoordinatorAdapter(self.ledger,self.reader,self.reader,"fake",self.m,self.scan,lambda vid,path:self.reader.cover_set,self.qa,lambda:NOW,enabled=True)
    def tearDown(self):self.client.db.close();self.tmp.cleanup()
    def qa(self,vid,post,m):
        return dict(cover_visual_match=True,served_full_decode=True,served_audio_present=True,matching_public_posts=1,served_lufs=-14.23,served_true_peak=-1.03,served_lra=16.8)
    def one(self):return step(self.ledger,self.adapter,lambda:NOW,self.m,self.video,self.cover)
    def test_complete_composed_path(self):
        for state in ("SESSION_CREATED","UPLOAD_ACK","UPLOAD_VERIFIED","COVER_ACK","COVER_VERIFIED","FINISH_ACK","SCHEDULE_CONFIRMED"):
            self.assertEqual(self.one()["state"],state)
        self.assertFalse(self.ledger.owns_page(self.adapter.work,self.adapter.fp))
        self.reader.visible=True
        row=self.one()
        self.assertEqual(row["state"],"POST_REVIEW_PENDING")
        self.assertIn("POST_AUDIO_LEVEL_REVIEW",row["detail"]["warnings"])
        self.assertEqual(self.reader.calls,["start","upload","cover","finish"])
    def test_uncertain_finish_readback(self):
        for _ in range(5):self.one()
        self.reader.fail_finish=True
        with self.assertRaises(Hold):self.one()
        self.assertEqual(self.one()["state"],"SCHEDULE_CONFIRMED")
        self.assertEqual(self.reader.calls.count("finish"),1)
    def test_unknown_inventory_holds(self):
        self.reader.inventory=lambda:{"published_posts":[{"id":"unknown","message":"unidentified"}],"scheduled_posts":[],"video_reels":[]}
        with self.assertRaisesRegex(Hold,"NATIVE_HISTORY_INCOMPLETE"):self.one()
        self.assertEqual(self.reader.calls,[])
    def test_wrong_scan_digest(self):
        with self.assertRaisesRegex(Hold,"PRIVATE_SCAN_DIGEST_MISMATCH"):
            CoordinatorAdapter(self.ledger,self.reader,self.reader,"fake",self.m,dict(self.scan,sha256="b"*64),lambda *_:True,self.qa,lambda:NOW)
if __name__=="__main__":unittest.main()
