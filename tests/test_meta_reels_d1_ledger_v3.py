import importlib.util
import sqlite3
import unittest
from pathlib import Path
from tools.meta_reels_d1_ledger_v3 import D1Ledger
from tools.meta_reels_worker_v3 import Hold

spec=importlib.util.spec_from_file_location("d1client","integrations/meta-reels-v3/d1-client.py")
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)

class LocalClient(module.D1Client):
    def __init__(self):
        self.db=sqlite3.connect(":memory:")
        self.db.row_factory=sqlite3.Row
        self.db.executescript(Path("integrations/meta-reels-v3/ledger-schema.sql").read_text())
    def query(self,sql,params=()):
        return [dict(row) for row in self.db.execute(sql,params).fetchall()]

class TestD1Ledger(unittest.TestCase):
    def setUp(self):
        self.client=LocalClient()
        self.a=D1Ledger(self.client,page="__UNITTEST__")
        self.fp="a"*64;self.work="test-work"
    def tearDown(self):self.client.db.close()
    def test_persistent_interface(self):
        row=self.a.register(self.work,self.fp,10000)
        self.assertEqual(row["state"],"NEW")
        self.a.advance(self.work,"NEW","START_INTENT")
        self.assertTrue(self.a.consume_intent(self.work,self.fp,"START",None))
        b=D1Ledger(self.client,page="__UNITTEST__")
        self.assertFalse(b.consume_intent(self.work,self.fp,"START",None))
        self.assertEqual(b.advance(self.work,"START_INTENT","SESSION_CREATED",video="123")["video"],"123")
        self.assertEqual(b.register(self.work,self.fp,10000)["revision"],2)
    def test_wrong_fingerprint_and_id(self):
        self.a.register(self.work,self.fp,10000)
        self.a.advance(self.work,"NEW","START_INTENT")
        self.assertFalse(self.a.consume_intent(self.work,"b"*64,"START",None))
        self.assertFalse(self.a.consume_intent(self.work,self.fp,"START","999"))
        self.assertTrue(self.a.consume_intent(self.work,self.fp,"START",None))
    def test_changed_manifest_rejected(self):
        self.a.register(self.work,self.fp,10000)
        with self.assertRaises(Hold):self.a.register(self.work,"b"*64,10000)
        with self.assertRaises(Hold):self.a.register(self.work,self.fp,10001)
    def test_stale_transition(self):
        self.a.register(self.work,self.fp,10000)
        self.a.advance(self.work,"NEW","START_INTENT")
        with self.assertRaises(Hold):self.a.advance(self.work,"NEW","START_INTENT")
    def test_no_lost_detail(self):
        self.a.register(self.work,self.fp,10000)
        with self.assertRaisesRegex(Hold,"PRIVATE_DETAIL_STORE_REQUIRED"):
            self.a.advance(self.work,"NEW","START_INTENT",detail={"qa":"pending"})
        self.assertEqual(self.a.load(self.work)["state"],"NEW")
    def test_slot_collision(self):
        self.a.register(self.work,self.fp,10000)
        with self.assertRaises(sqlite3.IntegrityError):self.a.register("other",self.fp,12000)
if __name__=="__main__":unittest.main()
