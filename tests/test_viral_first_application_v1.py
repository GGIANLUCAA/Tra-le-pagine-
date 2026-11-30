import unittest
from viral_first_application_v1 import SCOPE, brief_context, extend_plan, validate_application


def fixture():
    cache = {"schema": "artvision-benchmark-cache-v1", "snapshot_date": "2026-11-27",
             "source": {"title": "Synthetic fixture"},
             "policy": dict.fromkeys(("automatic_requests", "automatic_rule_promotion",
                                      "publication_authority", "rights_override"), False),
             "observations": [
                 {"id": i, "type": "descriptive", "formats": fmts, "runs": ["fixture"],
                  "limits": ["not causal"], "finding": "example", "hypothesis": "example"}
                 for i, fmts in (("EP-001", ["critico_standard", "cinema_standard"]),
                                 ("EP-011", ["critico_standard", "cinema_standard"]),
                                 ("EP-015", ["critico_standard"]))]}
    p = extend_plan({"benchmark_format": "critico_standard",
                     "decisions": {a: {"choice": "", "evidence_ids": [], "test": "test one variable"}
                                   for a in SCOPE}, "measurement": {}})
    p["reason_to_share"] = "recognizable emotional stake"
    p["opening_alternatives"] = [
        {"first_frame": "detail", "reason": "recognizable", "selected": True},
        {"first_frame": "whole artwork", "reason": "context", "selected": False}]
    p["decisions"]["first_frame"]["choice"] = "detail"
    p["decisions"]["subject"].update(evidence_ids=["EP-001"], evidence_limit="single page")
    p["measurement"]["variable"] = "opening framing"
    return {"viral_first": p}, cache


class ApplicationTests(unittest.TestCase):
    def setUp(self):
        self.p, self.c = fixture()

    def test_complete(self):
        self.assertEqual(validate_application(self.p, self.c), [])

    def test_wrong_area(self):
        self.p["viral_first"]["decisions"]["cover"].update(evidence_ids=["EP-001"], evidence_limit="limited")
        self.assertIn("APPLICATION_EVIDENCE_OUT_OF_SCOPE:cover", validate_application(self.p, self.c))

    def test_limit_required(self):
        self.p["viral_first"]["decisions"]["subject"]["evidence_limit"] = ""
        self.assertIn("APPLICATION_LIMIT_REQUIRED:subject", validate_application(self.p, self.c))

    def test_opening_mismatch(self):
        self.p["viral_first"]["decisions"]["first_frame"]["choice"] = "other"
        self.assertIn("APPLICATION_OPENING_DECISION_MISMATCH", validate_application(self.p, self.c))

    def test_opening_duplicate(self):
        self.p["viral_first"]["opening_alternatives"][1]["first_frame"] = " Detail "
        self.assertIn("APPLICATION_OPENING_DUPLICATE", validate_application(self.p, self.c))

    def test_gap_requires_experiment(self):
        self.p["viral_first"]["decisions"]["distribution"]["test"] = ""
        self.assertIn("APPLICATION_HYPOTHESIS_TEST_REQUIRED:distribution", validate_application(self.p, self.c))

    def test_share_reason(self):
        self.p["viral_first"]["reason_to_share"] = ""
        self.assertIn("APPLICATION_SHARE_REASON_REQUIRED", validate_application(self.p, self.c))

    def test_subject_grounding(self):
        self.p["viral_first"]["decisions"]["subject"]["evidence_ids"] = []
        self.assertIn("APPLICATION_SUBJECT_EVIDENCE_REQUIRED", validate_application(self.p, self.c))

    def test_format_filter_and_gaps(self):
        r = brief_context(self.c, "cinema_standard")
        self.assertEqual(r["areas"]["direction_camera"]["status"], "EVIDENCE_GAP")
        self.assertEqual(r["areas"]["ending"]["observations"], [])
        self.assertFalse(r["publication_authorized"])

    def test_test_variable(self):
        self.p["viral_first"]["measurement"]["variable"] = ""
        self.assertIn("APPLICATION_TEST_VARIABLE_REQUIRED", validate_application(self.p, self.c))


if __name__ == "__main__":
    unittest.main()
