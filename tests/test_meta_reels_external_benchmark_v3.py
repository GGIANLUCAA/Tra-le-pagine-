import json,unittest
from pathlib import Path
from tools.meta_reels_external_benchmark_v3 import summarize
class ExternalBenchmarkTests(unittest.TestCase):
    def setUp(self):
        self.e=json.loads(Path("research/visionevideo-apify-historical-evidence-20261127.json").read_text())
    def test_exact_recovered_counts(self):
        r=summarize(self.e)
        self.assertEqual(r["n_reels"],158)
        self.assertEqual(r["same_audio_label_pairs"],5)
        self.assertEqual(sum(b["million_count"] for b in r["duration_bands"]),21)
        self.assertFalse(r["automatic_rule_changes"])
    def test_duration_bands(self):
        r=summarize(self.e)
        self.assertEqual([x["n"] for x in r["duration_bands"]],[1,58,73,24,2])
        self.assertEqual(r["duration_bands"][2]["median_plays"],185000)
        self.assertFalse(r["duration_bands"][4]["adequate_descriptive_sample"])
    def test_duplicates(self):
        self.e["reels"].append(self.e["reels"][0])
        with self.assertRaisesRegex(ValueError,"DUPLICATE_REELS"):summarize(self.e)
    def test_provenance(self):
        del self.e["source_runs"]
        with self.assertRaisesRegex(ValueError,"UNTRACEABLE_EVIDENCE"):summarize(self.e)
if __name__=="__main__":unittest.main()
