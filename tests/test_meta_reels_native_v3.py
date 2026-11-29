import hashlib,sqlite3,tempfile,unittest
from pathlib import Path
from tools.meta_reels_native_write_v3 import NativeWrite
from tools.meta_reels_worker_v3 import Hold
from tools.meta_reels_gate_v3 import PAGE
from tools.meta_reels_native_read_v3 import NativeRead
from test_meta_reels_gate_v3 import fixtures,NOW

class Reply:
    status_code=200
    def __init__(self,j):self.j=j
    def json(self):return self.j
class Http:
    def __init__(self):self.calls=[];self.url="https://rupload.facebook.com/video-upload/123";self.fail=False
    def post(self,url,**kw):
        self.calls.append((url,kw.get("data") if isinstance(kw.get("data"),dict) else "file"))
        if self.fail:raise TimeoutError("do not expose")
        if isinstance(kw.get("data"),dict) and kw["data"].get("upload_phase")=="start":return Reply(dict(video_id="123",upload_url=self.url))
        return Reply({"success":True})

class NativeTransport(unittest.TestCase):
    def setUp(self):
        self.m,*_=fixtures();self.m["title"]="Test"
        self.http=Http();self.used=set()
    def permit(self,phase,vid,m):
        if phase in self.used:return False
        self.used.add(phase);return True
    def adapter(self,enabled=True):return NativeWrite("v27.0","fake",self.http,self.permit,enabled)
    def test_disabled(self):
        with self.assertRaises(Hold):self.adapter(False).start(self.m)
        self.assertEqual(self.http.calls,[])
    def test_wrong_upload_host(self):
        self.http.url="https://rupload.facebook.com.example.org/test"
        with self.assertRaises(Hold):self.adapter().start(self.m)
    def test_once_and_scheduled_only(self):
        a=self.adapter();self.assertEqual(a.start(self.m),"123")
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"file";f.write_bytes(b"test")
            self.m["export_sha256"]=self.m["cover_sha256"]=hashlib.sha256(b"test").hexdigest();self.m["export_bytes"]=4
            self.assertTrue(a.upload("123",f,self.m));self.assertTrue(a.cover("123",f,self.m))
        self.assertTrue(a.finish("123",self.m,NOW))
        self.assertEqual(self.http.calls[-1][1]["video_state"],"SCHEDULED")
        with self.assertRaises(Hold):a.finish("123",self.m,NOW)
        self.assertEqual(len(self.http.calls),4)
    def test_uncertain_finish_never_retried(self):
        a=self.adapter();self.http.fail=True
        with self.assertRaises(Hold):a.finish("123",self.m,NOW)
        with self.assertRaises(Hold):a.finish("123",self.m,NOW)
        self.assertEqual(len(self.http.calls),1)
    def test_ai_hold(self):
        self.m["ai_disclosure_required"]=True
        with self.assertRaises(Hold):self.adapter().start(self.m)
        self.assertEqual(self.http.calls,[])
    def test_alias_readback(self):
        a=NativeRead("v27.0","fake")
        inv={"published_posts":[{"id":"p","message":"James Tissot: Gli amanti"}],"scheduled_posts":[],"video_reels":[{"id":"v","title":"The Lovers — James Tissot"},{"id":"unknown"}]}
        x=a.reconcile({"artist":"James Tissot","title_aliases":["The Lovers","Gli amanti"]},inv)
        self.assertEqual(x["published_posts"]["matching_ids"],["p"])
        self.assertEqual(x["video_reels"]["unidentified_ids"],["unknown"])

class LedgerSchema(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.db.executescript(Path("integrations/meta-reels-v3/ledger-schema.sql").read_text())
        self.db.execute("INSERT INTO reels_jobs(page,work,fingerprint,slot) VALUES(?,?,?,?)",(PAGE,"one","a"*64,10000))
    def tearDown(self):self.db.close()
    def update(self,state,revision,video=None,post=None):
        return self.db.execute("UPDATE reels_jobs SET state=?,revision=?,video=coalesce(?,video),post=coalesce(?,post) WHERE page=? AND work=? AND revision=?",(state,revision,video,post,PAGE,"one",revision-1)).rowcount
    def test_intent_and_one_use(self):
        self.assertEqual(self.update("START_INTENT",1),1)
        self.assertEqual(self.db.execute("UPDATE reels_permits SET consumed=1 WHERE phase='START' AND consumed=0").rowcount,1)
        self.assertEqual(self.db.execute("UPDATE reels_permits SET consumed=1 WHERE phase='START' AND consumed=0").rowcount,0)
        self.assertEqual(self.update("SESSION_CREATED",2,"123"),1)
        self.assertEqual(self.update("UPLOAD_INTENT",3),1)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM reels_events").fetchone()[0],4)
    def test_collision(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO reels_jobs(page,work,fingerprint,slot) VALUES(?,?,?,?)",(PAGE,"two","b"*64,11000))
    def test_illegal_skip(self):
        with self.assertRaises(sqlite3.IntegrityError):self.update("FINISH_INTENT",1,"123")
    def test_stale_cas(self):
        self.update("START_INTENT",1)
        self.assertEqual(self.update("START_INTENT",1),0)
    def test_ack_requires_consumed_permit(self):
        self.update("START_INTENT",1)
        with self.assertRaises(sqlite3.IntegrityError):self.update("SESSION_CREATED",2,"123")
    def test_permit_cannot_be_forged(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO reels_permits(page,work,revision,phase) VALUES(?,?,?,?)",(PAGE,"one",0,"FINISH"))
    def test_history_cannot_be_deleted(self):
        self.update("START_INTENT",1)
        for table in ("reels_jobs","reels_events","reels_permits"):
            with self.subTest(table=table),self.assertRaises(sqlite3.IntegrityError):
                self.db.execute("DELETE FROM "+table)
if __name__=="__main__":unittest.main()
