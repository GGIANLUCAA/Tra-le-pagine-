import copy
import unittest
from viral_first_gate_v1 import AREAS, new_plan, validate, check


def fixture():
    cache = {"schema": "artvision-benchmark-cache-v1", "snapshot_date": "2026-11-27",
             "source": {"title": "Synthetic test only"},
             "policy": dict.fromkeys(("automatic_requests", "automatic_rule_promotion",
                                      "publication_authority", "rights_override"), False),
             "observations": [{"id": "T-1", "type": "descriptive", "formats": ["cinema_standard"],
                               "runs": ["test"], "limits": ["synthetic"],
                               "finding": "example", "hypothesis": "example"}]}
    p = new_plan()
    p.update(benchmark_format="cinema_standard", snapshot_date="2026-11-27",
             selected_topic="A", audience="Art-curious adults", viewer_promise="Discover a detail",
             payoff="Reveal the detail", candidates=[{"topic": "A", "reason": "reveal", "selected": True},
                                                     {"topic": "B", "reason": "weaker reveal", "selected": False}],
             measurement={"metric": "shares per reach", "comparison": "same age", "window": "72h"})
    for a in AREAS:
        p["decisions"][a] = {"choice": "specific choice", "reason": "specific reason",
                             "evidence_ids": ["T-1"] if a == "subject" else [],
                             "test": "test one variable" if a != "subject" else ""}
    return {"format": "artvision_cinema", "topic": "A", "viral_first": p}, cache


class ViralFirstTests(unittest.TestCase):
    def setUp(self):
        self.p, self.c = fixture()

    def test_complete(self):
        self.assertEqual(validate(self.p, self.c), [])

    def test_missing_dossier(self):
        del self.p["viral_first"]
        self.assertIn("VIRAL_FIRST_DOSSIER_REQUIRED", validate(self.p, self.c))

    def test_unknown_evidence(self):
        self.p["viral_first"]["decisions"]["subject"]["evidence_ids"] = ["fake"]
        self.assertIn("VIRAL_FIRST_UNKNOWN_EVIDENCE:subject", validate(self.p, self.c))

    def test_no_test_or_evidence(self):
        self.p["viral_first"]["decisions"]["first_frame"]["test"] = ""
        self.assertIn("VIRAL_FIRST_UNGROUNDED:first_frame", validate(self.p, self.c))

    def test_stale_snapshot(self):
        self.p["viral_first"]["snapshot_date"] = "2020-01-01"
        self.assertIn("VIRAL_FIRST_SNAPSHOT_MISMATCH", validate(self.p, self.c))

    def test_invalid_cache(self):
        self.c["observations"] = {}
        self.assertIn("VIRAL_FIRST_BENCHMARK_INVALID", validate(self.p, self.c))

    def test_only_one_candidate(self):
        self.p["viral_first"]["candidates"].pop()
        self.assertIn("VIRAL_FIRST_COMPARE_CANDIDATES", validate(self.p, self.c))

    def test_duplicate_candidate(self):
        self.p["viral_first"]["candidates"][1]["topic"] = " a "
        self.assertIn("VIRAL_FIRST_CANDIDATE_DUPLICATE", validate(self.p, self.c))

    def test_wrong_format(self):
        self.p["format"] = "artvision_critico"
        self.assertIn("VIRAL_FIRST_FORMAT_MISMATCH", validate(self.p, self.c))

    def test_wrong_variant(self):
        self.p["artvision_4x1_variant"] = "cinema_museum"
        self.assertIn("VIRAL_FIRST_VARIANT_MISMATCH", validate(self.p, self.c))

    def test_missing_cache(self):
        self.assertIn("VIRAL_FIRST_CACHE_UNAVAILABLE", check(self.p, "/nonexistent/benchmark.json"))

    def test_all_areas_required(self):
        for a in AREAS:
            p = copy.deepcopy(self.p)
            del p["viral_first"]["decisions"][a]
            self.assertIn("VIRAL_FIRST_DECISION_REQUIRED:" + a, validate(p, self.c))

    def test_selection_mismatch(self):
        self.p["viral_first"]["candidates"][1]["selected"] = True
        self.assertIn("VIRAL_FIRST_SELECTION_MISMATCH", validate(self.p, self.c))

    def test_no_benchmark(self):
        self.p["viral_first"]["decisions"]["subject"].update(evidence_ids=[], test="test")
        self.assertIn("VIRAL_FIRST_NO_BENCHMARK_LINK", validate(self.p, self.c))


if __name__ == "__main__":
    unittest.main()
