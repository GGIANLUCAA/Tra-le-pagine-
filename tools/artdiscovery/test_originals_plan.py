import unittest
from originals_plan import plan


def record(n, **changes):
    row = dict(id=f"met:{n}", source="MET", download_allowed=True,
               rights_evidence="MET Open Access isPublicDomain=true",
               source_url=f"https://www.metmuseum.org/art/collection/search/{n}",
               original_url=f"https://images.metmuseum.org/example/{n}.jpg",
               analysis_status="VISUAL_V2_UNCALIBRATED", aesthetic_raw=float(n))
    row.update(changes)
    return row


class OriginalsPlanTests(unittest.TestCase):
    def test_limit_and_rank(self):
        result = plan({"records": [record(n) for n in range(1, 106)]}, 100)
        self.assertEqual((result["eligible"], result["selected"]), (105, 100))
        self.assertEqual(result["items"][0]["id"], "met:105")

    def test_rights_and_source(self):
        rows = [record(1), record(2, download_allowed=False),
                record(3, rights_evidence="unknown"), record(4, source="OTHER"),
                record(5, download_allowed=1)]
        self.assertEqual(plan({"records": rows}, 100)["selected"], 1)

    def test_unsafe_urls(self):
        urls = ["http://images.metmuseum.org/a.jpg", "https://evil.example/a.jpg",
                "https://images.metmuseum.org.evil.example/a.jpg",
                "https://images.metmuseum.org@evil.example/a.jpg",
                "https://images.metmuseum.org/a.jpg?x=1",
                "https://images.metmuseum.org/a.jpg#part",
                "https://images.metmuseum.org/a.png"]
        self.assertEqual(plan({"records": [record(i, original_url=u) for i, u in enumerate(urls)]}, 100)["selected"], 0)

    def test_dedup(self):
        first = record(1)
        rows = [first, dict(first), record(2, original_url=first["original_url"]),
                record(3, analysis_status="POSSIBLE_DUPLICATE")]
        self.assertEqual(plan({"records": rows}, 100)["selected"], 1)

    def test_plan_is_not_verification(self):
        result = plan({"records": [record(1)]}, 100)
        self.assertEqual(result["status"], "PLAN_ONLY")
        self.assertEqual(result["originals_verified"], 0)
        self.assertIsNone(result["items"][0]["original_sha256"])

    def test_unanalyzed_and_invalid_scores(self):
        rows = [record(1), record(2, aesthetic_raw=float("nan")),
                record(3, aesthetic_raw=True), record(4, analysis_status="ERROR")]
        result = plan({"records": rows}, 100)
        self.assertEqual(result["visually_analyzed"], 1)
        self.assertEqual(result["items"][0]["id"], "met:1")

    def test_empty(self):
        self.assertEqual(plan({"records": []}, 100)["selected"], 0)


if __name__ == "__main__":
    unittest.main()
