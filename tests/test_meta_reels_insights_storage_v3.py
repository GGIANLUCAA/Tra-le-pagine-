"""Offline tests of storage-first private Insights snapshots."""
import json,unittest,io
from pathlib import Path
from contextlib import redirect_stdout
from unittest.mock import Mock
from tools.meta_reels_insights_v3 import read_snapshot,store_snapshot,run_cycle,metric,POST_METRICS

REPORT={"schema":1,"source":"Meta native read-only","observed_at":"2026-12-02T00:00:00Z","posts":[{"title":"PRIVATE_SENTINEL","metrics":{"x":{"status":"unavailable","reason":"PRIVATE_ERROR"}}}]}
ENV={"REELS_D1_API_TOKEN":"mock","GITHUB_RUN_ID":"123"}
def payload(report=REPORT):return json.dumps(report,ensure_ascii=False,separators=(",",":"),allow_nan=False)
class FakeDB:
    def __init__(self):self.row=None;self.inserts=0;self.reads=0;self.uncertain=False;self.lose=False
    def query(self,sql,params):
        if sql.startswith("SELECT"):
            self.reads+=1;return [self.row] if self.row is not None else []
        if not sql.startswith("INSERT"):raise AssertionError("Unexpected SQL")
        self.inserts+=1
        if not self.lose and self.row is None:self.row={"observed_at":params[2],"report_json":params[3]}
        if self.uncertain:raise TimeoutError("PRIVATE_PROVIDER_ERROR")
        return [{"run_id":params[1]}]

class Tests(unittest.TestCase):
    def test_native_post_totals_request_lifetime(self):
        for name in POST_METRICS:
            get=Mock(return_value={"data":[{"name":name,"period":"lifetime","values":[{"value":12}]}]})
            self.assertEqual(metric("v27.0","mock","post","insights",name,get),{"status":"observed","value":12,"period":"lifetime"})
            get.assert_called_once_with("v27.0","post/insights","mock",{"metric":name,"period":"lifetime"})
        self.assertIn("post_media_view",POST_METRICS)
        self.assertIn("post_total_media_view_unique",POST_METRICS)
    def test_post_period_unknown_is_not_observed(self):
        name="post_media_view"
        for period in (None,"day","week"):
            get=Mock(return_value={"data":[{"name":name,"period":period,"values":[{"value":12}]}]})
            self.assertEqual(metric("v27.0","mock","post","insights",name,get)["status"],"period_not_verified")
    def test_missing_is_distinct_from_observed_zero(self):
        name="post_media_view"
        for value in (None,False,{},-1):
            get=Mock(return_value={"data":[{"name":name,"period":"lifetime","values":[{"value":value}]}]})
            self.assertEqual(metric("v27.0","mock","post","insights",name,get)["status"],"non_scalar_or_missing")
        get=Mock(return_value={"data":[{"name":name,"period":"lifetime","values":[{"value":0}]}]})
        self.assertEqual(metric("v27.0","mock","post","insights",name,get)["status"],"observed")
    def test_video_insights_request_unchanged(self):
        name="fb_reels_total_plays"
        get=Mock(return_value={"data":[{"name":name,"period":"lifetime","values":[{"value":4}]}]})
        self.assertEqual(metric("v27.0","mock","video","video_insights",name,get)["value"],4)
        get.assert_called_once_with("v27.0","video/video_insights","mock",{"metric":name})
    def test_missing_token_stops_before_external_calls(self):
        db,collect,learn=Mock(),Mock(),Mock()
        self.assertEqual(run_cycle({},db,collect,learn),1)
        db.assert_not_called();collect.assert_not_called();learn.assert_not_called()
    def test_storage_unavailable_stops_before_meta(self):
        db=Mock();db.query.side_effect=RuntimeError("not ready")
        collect=Mock()
        with self.assertRaises(RuntimeError):run_cycle(ENV,lambda:db,collect,Mock())
        collect.assert_not_called()
    def test_snapshot_and_replay_no_new_meta(self):
        db=FakeDB();collect=Mock(return_value=REPORT);learn=Mock(return_value={"decision":"HOLD_INSUFFICIENT_EVIDENCE"})
        log=io.StringIO()
        with redirect_stdout(log):
            self.assertEqual(run_cycle(ENV,lambda:db,collect,learn),0)
            self.assertEqual(run_cycle(ENV,lambda:db,collect,learn),0)
        collect.assert_called_once();self.assertEqual(db.inserts,1)
        self.assertIn("PRIVATE_INSIGHTS_REUSED",log.getvalue())
        self.assertNotIn("PRIVATE_SENTINEL",log.getvalue());self.assertNotIn("PRIVATE_ERROR",log.getvalue())
    def test_uncertain_write_reconciles(self):
        db=FakeDB();db.uncertain=True
        store_snapshot(db,"p","1",REPORT)
        self.assertEqual(db.inserts,1);self.assertEqual(read_snapshot(db,"p","1")[1],REPORT)
    def test_uncertain_missing_write_stops(self):
        db=FakeDB();db.uncertain=True;db.lose=True
        with self.assertRaisesRegex(RuntimeError,"WRITE_UNCONFIRMED"):store_snapshot(db,"p","1",REPORT)
        self.assertEqual(db.inserts,1)
    def test_wrong_payload_not_confirmed(self):
        db=FakeDB();db.row={"observed_at":REPORT["observed_at"],"report_json":payload(dict(REPORT,posts=[]))}
        with self.assertRaisesRegex(RuntimeError,"READBACK_HOLD"):store_snapshot(db,"p","1",REPORT)
        self.assertEqual(db.inserts,1)
    def test_identity_validation(self):
        db=FakeDB();db.row={"observed_at":"wrong","report_json":payload()}
        with self.assertRaisesRegex(RuntimeError,"PAYLOAD_HOLD"):read_snapshot(db,"p","1")
    def test_size_cap_before_insert(self):
        db=FakeDB()
        with self.assertRaisesRegex(RuntimeError,"SIZE_HOLD"):store_snapshot(db,"p","1",dict(REPORT,posts=["x"*200001]))
        self.assertEqual(db.inserts,0)
    def test_unsafe_learning_result_rejected(self):
        db=FakeDB()
        with self.assertRaisesRegex(RuntimeError,"DECISION_HOLD"):run_cycle(ENV,lambda:db,lambda:REPORT,lambda *_:{"decision":"PRIVATE_SENTINEL"})
    def test_install_only_skip_preserves_daily_schedule(self):
        workflow=Path(".github/workflows/meta-reels-v3-insights.yml").read_text()
        self.assertIn("cron: '37 5 * * *'",workflow)
        self.assertIn("github.event_name != 'push' || !contains(github.event.head_commit.message, '[insights-guard-install-only]')",workflow)
    def test_invalid_run_id(self):
        db=Mock()
        with self.assertRaisesRegex(RuntimeError,"RUN_ID_HOLD"):run_cycle(dict(ENV,GITHUB_RUN_ID=""),db,Mock(),Mock())
        db.assert_not_called()
if __name__=="__main__":unittest.main()
