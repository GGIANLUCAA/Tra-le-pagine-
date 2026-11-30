import unittest
from benchmark_context_v1 import compare_feature


def records(pages=("a", "b")):
    return [
        {"post_id": f"{page}-{label}-{i}", "page_id": page, "platform": "facebook",
         "format": "critico_standard", "source_ref": f"fixture:{page}:{label}:{i}",
         "period_id": "test-week", "window_hours": 72, "fixed_window_verified": True,
         "promotion": "unknown", "features": {"visual_reveal": label},
         "views": 200 if label else 100, "shares": 2 if label else 1, "reach": 100}
        for page in pages for label in (True, False) for i in range(5)
    ]


class StrategyTests(unittest.TestCase):
    def test_replication(self):
        r = compare_feature(records(), "visual_reveal")
        self.assertEqual(r["status"], "REPLICATED_ASSOCIATION")
        self.assertEqual(r["signals"][0]["pages"], 2)
        self.assertEqual(r["signals"][0]["promotion"], "unknown")
        self.assertFalse(r["causal"])

    def test_single_page(self):
        self.assertEqual(compare_feature(records(("a",)), "visual_reveal")["status"], "EXPLORATORY_ONLY")

    def test_small_group(self):
        self.assertEqual(compare_feature(records()[:4], "visual_reveal")["status"], "INSUFFICIENT_DATA")

    def test_missing_is_not_zero(self):
        rows = records()
        for row in rows:
            row.pop("views")
        r = compare_feature(rows, "visual_reveal")
        self.assertEqual(r["excluded"]["metric_unavailable"], 20)
        self.assertEqual(r["status"], "INSUFFICIENT_DATA")

    def test_missing_feature_is_not_false(self):
        rows = records()
        for row in rows:
            row["features"] = {}
        self.assertEqual(compare_feature(rows, "visual_reveal")["excluded"]["feature_not_observed"], 20)

    def test_mixed_age(self):
        rows = records()
        for row in rows:
            if row["features"]["visual_reveal"]:
                row["window_hours"] = 24
        self.assertEqual(compare_feature(rows, "visual_reveal")["status"], "INSUFFICIENT_DATA")

    def test_unverified_window(self):
        rows = records()
        for row in rows:
            row["fixed_window_verified"] = False
        self.assertEqual(compare_feature(rows, "visual_reveal")["excluded"]["unmatched_window"], 20)

    def test_mixed_promotion(self):
        rows = records()
        for row in rows:
            if row["features"]["visual_reveal"]:
                row["promotion"] = "paid"
        self.assertEqual(compare_feature(rows, "visual_reveal")["status"], "INSUFFICIENT_DATA")

    def test_duplicate(self):
        rows = records()
        with self.assertRaises(ValueError):
            compare_feature(rows + [rows[0]], "visual_reveal")

    def test_conflicting_pages(self):
        rows = records()
        for row in rows:
            if row["page_id"] == "b":
                row["views"] = 300 if not row["features"]["visual_reveal"] else 100
        self.assertEqual(compare_feature(rows, "visual_reveal")["status"], "EXPLORATORY_ONLY")

    def test_zero_denominator(self):
        rows = records()
        for row in rows:
            row["reach"] = 0
        self.assertEqual(compare_feature(rows, "visual_reveal", "shares_per_reach")["excluded"]["metric_unavailable"], 20)

    def test_normalized_metric(self):
        r = compare_feature(records(), "visual_reveal", "shares_per_reach")
        self.assertEqual(r["comparisons"][0]["ratio"], 2.0)

    def test_format_not_pooled(self):
        rows = records()
        for row in rows:
            if row["page_id"] == "b":
                row["format"] = "cinema_standard"
        self.assertEqual(compare_feature(rows, "visual_reveal")["status"], "EXPLORATORY_ONLY")


if __name__ == "__main__":
    unittest.main()
