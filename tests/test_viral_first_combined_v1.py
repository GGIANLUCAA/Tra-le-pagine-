import copy
import json
from pathlib import Path
import tempfile
import unittest

from viral_first_gate_v1 import check, new_plan
from test_viral_first_application_v1 import fixture


class CombinedTests(unittest.TestCase):
    def setUp(self):
        p, cache = fixture()
        self.plan = new_plan()
        self.plan.update(p["viral_first"])
        self.plan.update(schema="viral-first-plan-v1", snapshot_date="2026-11-27",
                         selected_topic="A", audience="Adults", viewer_promise="Hidden detail",
                         payoff="Reveal", candidates=[dict(topic="A", reason="Visible", selected=True),
                                                      dict(topic="B", reason="Weaker", selected=False)])
        for row in self.plan["decisions"].values():
            row["choice"] = row["choice"] or "specific choice"
            row["reason"] = "specific reason"
        self.plan["measurement"].update(metric="shares per reach", comparison="same age", window="72h")
        self.project = {"format": "artvision_critico", "topic": "A", "viral_first": self.plan}
        for row in cache["observations"]:
            row["formats"] = ["critico_standard", "critico_museum", "cinema_standard", "cinema_museum"]
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.cache = Path(self.temp.name) / "cache.json"
        self.cache.write_text(json.dumps(cache), encoding="utf-8")

    def test_all_four_variants(self):
        for kind in ("critico", "cinema"):
            for mode in ("standard", "museum"):
                with self.subTest(kind=kind, mode=mode):
                    project = copy.deepcopy(self.project)
                    variant = kind + "_" + mode
                    project.update(format="artvision_" + kind, artvision_4x1_variant=variant)
                    project["viral_first"]["benchmark_format"] = variant
                    self.assertEqual(check(project, self.cache), [])

    def test_wrong_scope(self):
        self.plan["decisions"]["cover"].update(evidence_ids=["EP-001"], evidence_limit="single page")
        self.assertIn("APPLICATION_EVIDENCE_OUT_OF_SCOPE:cover", check(self.project, self.cache))

    def test_invalid_project(self):
        self.assertEqual(check([], self.cache), ["VIRAL_FIRST_PROJECT_INVALID"])

    def test_invalid_kind(self):
        self.project["format"] = ["artvision_critico"]
        self.assertEqual(check(self.project, self.cache), ["VIRAL_FIRST_FORMAT_MISMATCH"])

    def test_invalid_benchmark_format(self):
        self.plan["benchmark_format"] = []
        self.assertEqual(check(self.project, self.cache), ["VIRAL_FIRST_FORMAT_MISMATCH"])

    def test_variant_mismatch(self):
        self.project["artvision_4x1_variant"] = "critico_museum"
        self.assertIn("VIRAL_FIRST_VARIANT_MISMATCH", check(self.project, self.cache))


if __name__ == "__main__":
    unittest.main()
