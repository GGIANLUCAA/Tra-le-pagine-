import unittest
from benchmark_context_v1 import context, FLAGS


def cache():
    return {"schema": "artvision-benchmark-cache-v1", "snapshot_date": "2026-11-27", "source": {},
            "policy": dict.fromkeys(FLAGS, False), "observations": [
                {"id": "a", "type": "descriptive", "formats": ["critico_standard"],
                 "finding": "Long reels observed", "hypothesis": "Test duration", "limits": ["No causal proof"], "runs": ["1"]}]}


class TestBenchmark(unittest.TestCase):
    def test_scoped(self):
        self.assertEqual(len(context(cache(), "critico_standard")["hints"]), 1)
        self.assertEqual(context(cache(), "cinema_standard")["hints"], [])

    def test_no_authority(self):
        r = context(cache(), "critico_standard")
        self.assertTrue(r["advisory_only"])
        for k in ("rules_changed", "publication_authorized", "qa_executed"):
            self.assertFalse(r[k])
        self.assertEqual(r["network_calls"], 0)

    def test_flags_fail_closed(self):
        for flag in FLAGS:
            for value in (True, None, 0):
                d = cache(); d["policy"][flag] = value
                with self.assertRaises(ValueError):
                    context(d, "critico_standard")

    def test_limits_required(self):
        d = cache(); d["observations"][0]["limits"] = []
        with self.assertRaises(ValueError):
            context(d, "critico_standard")

    def test_duplicate_rejected(self):
        d = cache(); d["observations"] *= 2
        with self.assertRaises(ValueError):
            context(d, "critico_standard")

    def test_unknown_format(self):
        with self.assertRaises(ValueError):
            context(cache(), "other")


if __name__ == "__main__":
    unittest.main()
