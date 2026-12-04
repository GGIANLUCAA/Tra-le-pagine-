"""The active discovery taxonomy is loaded by the actual pilot search path."""
import json
from pathlib import Path
import unittest
import pilot

class ThematicTaxonomyTest(unittest.TestCase):
    def test_config_drives_extractor_categories(self):
        path = Path(__file__).parent / "collections" / "thematic-categories.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(data["schema_version"], 1)
        ids = [row["id"] for row in data["categories"]]
        self.assertEqual(len(ids), 25)
        self.assertEqual(len(set(ids)), 25)
        for row in data["categories"]:
            self.assertEqual(pilot.GENRES[row["id"]], row["keywords"])
            self.assertTrue(row["label"])
            self.assertTrue(row["macro_area"])
            self.assertGreaterEqual(len(row["keywords"]), 2)

if __name__ == "__main__":
    unittest.main()
