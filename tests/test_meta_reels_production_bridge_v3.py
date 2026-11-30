import json,tempfile,unittest
from pathlib import Path
from tools.meta_reels_worker_v3 import digest
from src.artvision_social_preflight_v3 import require,BENCHMARK
from test_meta_reels_editorial_v3 import fixture
class ProductionBridgeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name);self.projectfile=self.root/"project.json"
        e=json.loads(Path(BENCHMARK).read_text());b=self.root/BENCHMARK;b.parent.mkdir(parents=True);b.write_text(json.dumps(e))
        self.project={"format":"artvision_critico","topic":"Synthetic artwork for test","work_id":"test-work-identity","viral_first_plan":"plan.json"}
        self.plan,_=fixture("plan")
        self.plan.update(benchmark_digest=digest(e),asset_class="planned",project_topic=self.project["topic"],project_digest=digest({k:v for k,v in self.project.items() if k!="viral_first_plan"}))
        self.write()
    def write(self):
        self.projectfile.write_text(json.dumps(self.project))
        (self.root/"plan.json").write_text(json.dumps(self.plan))
    def tearDown(self):self.tmp.cleanup()
    def test_exact_project(self):
        r=require(self.project,self.projectfile,self.root)
        self.assertEqual(r["decision"],"PLAN_DOCUMENTED")
        self.assertFalse(r["automatic_approval"])
    def test_no_plan(self):
        del self.project["viral_first_plan"]
        with self.assertRaisesRegex(ValueError,"PLAN_REQUIRED"):require(self.project,self.projectfile,self.root)
    def test_changed_project(self):
        self.project["assets"]=[]
        with self.assertRaisesRegex(ValueError,"PROJECT_CHANGED"):require(self.project,self.projectfile,self.root)
    def test_wrong_work(self):
        self.plan["work_id"]="different-work";self.write()
        with self.assertRaisesRegex(ValueError,"WORK_MISMATCH"):require(self.project,self.projectfile,self.root)
    def test_wrong_format(self):
        self.plan["format"]="cinema";self.write()
        with self.assertRaisesRegex(ValueError,"FORMAT_MISMATCH"):require(self.project,self.projectfile,self.root)
    def test_non_artvision_unaffected(self):
        self.assertIsNone(require({"format":"libri"},self.projectfile,self.root))
    def test_unverified_plan_not_autoapproved(self):
        self.plan["asset_class"]="final";self.write()
        with self.assertRaisesRegex(ValueError,"PLAN_NOT_RELEASE"):require(self.project,self.projectfile,self.root)
if __name__=="__main__":unittest.main()

