import json,tempfile,unittest
from pathlib import Path
from tools.meta_reels_periodic_v3 import validate_entry,read_queue,approved_entry,choose
from tools.meta_reels_worker_v3 import Hold

class Ledger:
    def __init__(self,states=None):self.states=states or {}
    def load(self,work):
        return {"state":self.states[work]} if work in self.states else None

def entry(work="work-a",slot=100000):
    return dict(work_id=work,bundle_run_id="123",manifest_sha256="a"*64,scheduled_at=slot,authorization_ref="owner-dispatch:321")

class PeriodicTests(unittest.TestCase):
    def test_exact_approval(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"q.json"
            e=entry();p.write_text(json.dumps(dict(schema=1,enabled=True,entries=[e])))
            m=dict(work_id=e["work_id"],scheduled_at=e["scheduled_at"])
            self.assertEqual(approved_entry(m,"a"*64,"123",p),e)
            for sha,run in (("b"*64,"123"),("a"*64,"124")):
                with self.assertRaises(Hold):approved_entry(m,sha,run,p)
    def test_paused(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"q.json";e=entry()
            p.write_text(json.dumps(dict(schema=1,enabled=False,entries=[e])))
            with self.assertRaises(Hold):approved_entry(e,"a"*64,"123",p)
    def test_duplicate_queue(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"q.json";p.write_text(json.dumps(dict(schema=1,enabled=True,entries=[entry(),entry()])))
            with self.assertRaises(Hold):read_queue(p)
    def test_bad_approval_ref(self):
        with self.assertRaises(Hold):validate_entry(dict(entry(),authorization_ref="self-asserted"))
    def test_one_eligible(self):
        a,b=entry("work-a",100000),entry("work-b",95000)
        self.assertEqual(choose([a,b],Ledger(),90000),(b,[]))
    def test_no_repeat_on_unknown_intent(self):
        with self.assertRaises(Hold):choose([entry()],Ledger({"work-a":"START_INTENT"}),90000)
    def test_expired_slot(self):
        self.assertEqual(choose([entry()],Ledger(),99999),(None,["work-a"]))
    def test_reconcile_first(self):
        a,b=entry("work-a",100000),entry("work-b",95000)
        self.assertEqual(choose([a,b],Ledger({"work-a":"FINISH_INTENT"}),90000),(a,[]))
    def test_skip_review_pending(self):
        self.assertEqual(choose([entry()],Ledger({"work-a":"POST_REVIEW_PENDING"}),100001),(None,[]))
if __name__=="__main__":unittest.main()
