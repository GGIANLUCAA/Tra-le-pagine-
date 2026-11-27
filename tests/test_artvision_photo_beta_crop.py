"""Synthetic offline checks; no real art, network, publication or credentials."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from tools.artvision_photo_beta_crop import run

class PhotoBetaTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        source = self.root / "source.png"
        Image.new("RGB", (1600, 1200), (45, 80, 120)).save(source)
        self.data = {
            "work_id": "synthetic-test",
            "source": {"path": "source.png", "sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                       "url": "https://example.invalid/test", "evidence": "synthetic fixture only",
                       "unprofiled_srgb_confirmed": True,
                       "rights": dict.fromkeys(("reproduction", "crop", "commercial", "target_platforms"), True)},
            "crops": [{"box": [0, 0, 1600, 1200], "kind": "full", "editorial_reason": "fixture"},
                      {"box": [200, 100, 1000, 900], "kind": "detail", "editorial_reason": "fixture"}]}
    def execute(self):
        path = self.root / "input.json"
        path.write_text(json.dumps(self.data), encoding="utf-8")
        return run(path, self.root / "out")
    def test_valid_outputs_still_pending(self):
        report = self.execute()
        self.assertFalse(report["publish_allowed"])
        self.assertEqual(report["status"], "PENDING_VISUAL_AND_RIGHTS_REVIEW")
        self.assertEqual([x["size"] for x in report["images"]], [[1600, 1200], [800, 800]])
        for row in report["images"]:
            data = (self.root / "out" / row["file"]).read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(), row["sha256"])
    def test_rights_hold(self):
        self.data["source"]["rights"]["crop"] = False
        with self.assertRaisesRegex(ValueError, "HOLD_RIGHTS"):
            self.execute()
        self.assertFalse((self.root / "out").exists())
    def test_duplicate(self):
        self.data["crops"].append(self.data["crops"][1])
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            self.execute()
    def test_outside_source(self):
        self.data["crops"][1]["box"] = [0, 0, 1601, 1200]
        with self.assertRaisesRegex(ValueError, "outside"):
            self.execute()
    def test_full_edges(self):
        self.data["crops"][0]["box"] = [0, 0, 1000, 1000]
        with self.assertRaisesRegex(ValueError, "preserve all edges"):
            self.execute()
    def test_checksum(self):
        self.data["source"]["sha256"] = "incorrect"
        with self.assertRaisesRegex(ValueError, "checksum"):
            self.execute()
    def test_no_upscale(self):
        self.data["crops"][1]["box"] = [0, 0, 200, 200]
        with self.assertRaisesRegex(ValueError, "minimum native pixels"):
            self.execute()

if __name__ == "__main__":
    unittest.main()
