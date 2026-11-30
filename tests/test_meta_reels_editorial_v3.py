import unittest
from tools.meta_reels_editorial_v3 import check,DIMENSIONS
from tools.meta_reels_worker_v3 import digest
B={"schema":1,"source_runs":{"reels":123},"limitations":["historical only"]}
def fixture(stage="release"):
    m=dict(work_id="test-work-identity",format="critico",version="v1",export_sha256="a"*64,cover_sha256="b"*64,caption="Test caption")
    p=dict(m,schema=1,stage=stage,benchmark_digest=digest(B),benchmark_claim="HISTORICAL_HYPOTHESIS_ONLY",caption_digest=digest(m["caption"]),asset_class="final",review_outcome="KEEP",review_ref="Synthetic test receipt only")
    for k in ("audience","promise","payoff","subject_choice","benchmark_application","benchmark_limit"):p[k]="Specific synthetic example for testing"
    p["alternatives"]=[dict(work="Alternative synthetic work",why_not="Specific comparison of subject")]
    p["dimensions"]={k:dict(choice="Specific synthetic editorial choice",reason="Specific synthetic reason for choice",observation="Synthetic observed detail for test",status="verified" if stage=="release" else "planned") for k in DIMENSIONS}
    for k in ("full_video_reviewed","audio_listened","mobile_cover_reviewed","source_fidelity_reviewed"):p[k]=True
    return p,m
class EditorialTests(unittest.TestCase):
    def test_plan(self):
        p,m=fixture("plan")
        self.assertEqual(check(p,B)["decision"],"REVIEW_DOCUMENTED")
    def test_release(self):
        p,m=fixture()
        r=check(p,B,m,{"duration":80})
        self.assertEqual(r["decision"],"REVIEW_DOCUMENTED")
        self.assertFalse(r["automatic_approval"])
    def test_trial_rejected(self):
        p,m=fixture();p["asset_class"]="trial"
        self.assertIn("NOT_FINAL_ASSET",check(p,B,m,{"duration":80})["errors"])
    def test_missing_listening(self):
        p,m=fixture();p["audio_listened"]=False
        self.assertIn("MISSING_AUDIO_LISTENED",check(p,B,m,{"duration":80})["errors"])
    def test_caption_changed(self):
        p,m=fixture();m["caption"]="Other"
        self.assertIn("BIND_CAPTION",check(p,B,m,{"duration":80})["errors"])
    def test_benchmark_version_changed(self):
        p,m=fixture()
        self.assertIn("BENCHMARK_VERSION",check(p,dict(B,new=True),m,{"duration":80})["errors"])
    def test_no_voice_critico(self):
        p,m=fixture();p["dimensions"]["voice"]["status"]="not_applicable"
        self.assertIn("INVALID_NA_VOICE",check(p,B,m,{"duration":80})["errors"])
    def test_duration_not_rigid(self):
        p,m=fixture();r=check(p,B,m,{"duration":130})
        self.assertEqual(r["decision"],"REVIEW_DOCUMENTED")
        self.assertIn("HISTORICAL_DURATION_HYPOTHESIS_REVIEW",r["warnings"])
    def test_planned_is_not_reviewed(self):
        p,m=fixture();p["dimensions"]["opening"]["status"]="planned"
        self.assertIn("UNVERIFIED_OPENING",check(p,B,m,{"duration":80})["errors"])
    def test_no_guaranteed_virality(self):
        p,m=fixture();p["benchmark_claim"]="GUARANTEED"
        self.assertIn("BENCHMARK_OVERCLAIM",check(p,B,m,{"duration":80})["errors"])
if __name__=="__main__":unittest.main()
