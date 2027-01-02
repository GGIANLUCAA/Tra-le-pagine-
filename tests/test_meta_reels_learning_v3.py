import unittest,json
from tools.meta_reels_learning_v3 import evaluate,observations,evaluate_private

def obs(vid,age=24,plays=200,watched=14000,followers=2,d=25,period="lifetime"):
    return {"video_id":vid,"age_hours":age,"duration_seconds":d,"metrics":{
        k:{"status":"observed","period":period,"value":v} for k,v in (
            ("fb_reels_total_plays",plays),("post_video_avg_time_watched",watched),("post_video_followers",followers))}}
def snap(posts):
    return {"schema":1,"source":"Meta native read-only","observed_at":"2026-11-30T00:00:00Z","posts":posts}
def labels(posts):
    return {p["video_id"]:{"format":"cinema","evidence_ref":"verified-production-receipt"} for p in posts}
class LearningTests(unittest.TestCase):
    def test_private_history_bounded_pages_preserve_earlier_observations(self):
        p=[obs(str(i)) for i in range(5)]
        payload={"report_json":json.dumps(snap(p))}
        empty={"report_json":json.dumps(snap([]))}
        class DB:
            def __init__(self):self.offsets=[]
            def query(self,sql,params):
                assert "LIMIT 20 OFFSET ?" in sql and params[0]=="page"
                self.offsets.append(params[1])
                return [empty]*20 if params[1]<40 else [payload]
        db=DB()
        self.assertEqual(evaluate_private(db,"page",labels(p))["comparable_observations"],5)
        self.assertEqual(db.offsets,[0,20,40])
    def test_private_history_stops_on_short_page(self):
        class DB:
            def __init__(self):self.calls=0
            def query(self,sql,params):self.calls+=1;return []
        db=DB();self.assertEqual(evaluate_private(db,"page",{})["decision"],"HOLD_INSUFFICIENT_EVIDENCE")
        self.assertEqual(db.calls,1)
    def test_matched_cohort(self):
        p=[obs(str(i)) for i in range(5)]
        r=evaluate([snap(p)],labels(p))
        self.assertEqual(r["decision"],"HYPOTHESES_ONLY")
        self.assertAlmostEqual(r["cohorts"][0]["median_watch_duration_ratio"],.56)
        self.assertFalse(r["automatic_rule_changes"])
    def test_no_double_count(self):
        p=[obs("1")]
        r=evaluate([snap(p)]*10,labels(p))
        self.assertEqual(r["comparable_observations"],1)
        self.assertEqual(r["decision"],"HOLD_INSUFFICIENT_EVIDENCE")
    def test_missing_and_low_count(self):
        p=[obs("1",plays=0),obs("2",watched=None),obs("3",plays=99),obs("4",period="day")]
        self.assertEqual(observations([snap(p)],labels(p)),[])
    def test_unknown_format(self):
        self.assertEqual(observations([snap([obs("1")])],{}),[])
    def test_age_difference(self):
        p=[obs(str(i),age=18+i*3) for i in range(5)]
        self.assertEqual(evaluate([snap(p)],labels(p))["decision"],"HOLD_INSUFFICIENT_EVIDENCE")
    def test_no_mixed_format(self):
        p=[obs(str(i)) for i in range(5)]
        l=labels(p);l["4"]["format"]="critico"
        self.assertEqual(evaluate([snap(p)],l)["decision"],"HOLD_INSUFFICIENT_EVIDENCE")
    def test_repeat_watch_not_clamped(self):
        p=[obs("1",watched=50000)]
        self.assertEqual(observations([snap(p)],labels(p))[0]["watch_duration_ratio"],2)
    def test_missing_follower_not_zero(self):
        p=[obs(str(i),followers=None) for i in range(5)]
        self.assertIsNone(evaluate([snap(p)],labels(p))["cohorts"][0]["median_followers_per_1000_plays"])
    def test_flash_separate_from_standard_short_cinema(self):
        p=[obs(str(i),d=15) for i in range(10)]
        l=labels(p)
        for i in range(5):l[str(i)]["experiment"]="cinema_flash_v1"
        r=evaluate([snap(p)],l)
        self.assertEqual(len(r["cohorts"]),2)
        self.assertEqual(sorted(x["n"] for x in r["cohorts"]),[5,5])
        self.assertEqual(sum(x.get("experiment")=="cinema_flash_v1" for x in r["cohorts"]),1)
        self.assertFalse(r["automatic_rule_changes"])
    def test_flash_requires_explicit_valid_label(self):
        p=[obs("0",d=15),obs("1",d=25),obs("2",d=15),obs("3",d=15)]
        l=labels(p)
        l["1"]["experiment"]="cinema_flash_v1"
        l["2"].update(format="critico",experiment="cinema_flash_v1")
        l["3"]["experiment"]="unknown"
        rows=observations([snap(p)],l)
        self.assertEqual([x["video_id"] for x in rows],["0"])
        self.assertNotIn("experiment",rows[0])
    def test_flash_small_sample_does_not_pool(self):
        p=[obs(str(i),d=15) for i in range(5)]
        l=labels(p)
        l["0"]["experiment"]="cinema_flash_v1"
        self.assertEqual(evaluate([snap(p)],l)["decision"],"HOLD_INSUFFICIENT_EVIDENCE")
if __name__=="__main__":unittest.main()
