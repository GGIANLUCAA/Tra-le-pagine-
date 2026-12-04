"""Regression for direct Commons collection pagination and restart safety."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import archive_v2 as archive


def page(pid, cursor=None):
    doc = {"query": {"pages": [{"pageid": pid, "title": f"File:Example {pid}.jpg",
        "imageinfo": [{"mime": "image/jpeg", "url": f"https://upload.wikimedia.org/example{pid}.jpg",
        "descriptionurl": f"https://commons.wikimedia.org/wiki/File:Example_{pid}.jpg",
        "extmetadata": {"LicenseShortName": {"value": "Public domain"},
                        "Copyrighted": {"value": "False"}}}]}]}}
    if cursor:
        doc["continue"] = cursor
    return doc


class CollectionTests(unittest.TestCase):
    def test_resume_and_completion(self):
        token = {"continue": "gcmcontinue||", "gcmcontinue": "next"}
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "catalog.db"
            cat = archive.Catalog(db)
            with patch.object(archive.pilot, "api", return_value=page(1, token)) as api:
                archive.collect_elderly_women_page(cat)
                self.assertEqual(api.call_args.args[1]["gcmtype"], "file")
            cat.close()
            cat = archive.Catalog(db)
            with patch.object(archive.pilot, "api", return_value=page(2)) as api:
                archive.collect_elderly_women_page(cat)
                self.assertEqual(api.call_args.args[1]["gcmcontinue"], "next")
                archive.collect_elderly_women_page(cat)
                self.assertEqual(api.call_count, 1)
            rows = cat.all()
            self.assertEqual(len(rows), 2)
            self.assertTrue(all(r["download_allowed"] for r in rows))
            self.assertTrue(all(r["discovery_queries"][0]["genre"] == "donne_anziane" for r in rows))
            cat.close()

    def test_independent_collection_cursors_and_shared_asset(self):
        token = {"continue": "gcmcontinue||", "gcmcontinue": "next"}
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "catalog.db"
            cat = archive.Catalog(db)
            with patch.object(archive.pilot, "api", return_value=page(1, token)):
                archive.collect_commons_collection_page(cat, "donne_anziane")
            with patch.object(archive.pilot, "api", return_value=page(1)) as api:
                archive.collect_commons_collection_page(cat, "baci_amori_abbracci")
                params = api.call_args.args[1]
                self.assertEqual(params["gcmtitle"], "Category:Kisses in paintings")
                self.assertNotIn("gcmcontinue", params)
            cat.close()
            cat = archive.Catalog(db)
            with patch.object(archive.pilot, "api", return_value=page(2)) as api:
                archive.collect_commons_collection_page(cat, "donne_anziane")
                self.assertEqual(api.call_args.args[1]["gcmcontinue"], "next")
                archive.collect_commons_collection_page(cat, "baci_amori_abbracci")
                self.assertEqual(api.call_count, 1)
            rows = cat.all()
            self.assertEqual(len(rows), 2)
            shared = cat.get("commons:1")
            self.assertEqual({q["genre"] for q in shared["discovery_queries"]},
                             {"donne_anziane", "baci_amori_abbracci"})
            cat.close()

    def test_bad_cursor_preserves_checkpoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            cat = archive.Catalog(Path(tmp) / "catalog.db")
            with patch.object(archive.pilot, "api", return_value=page(1, {"unexpected": "x"})):
                with self.assertRaises(ValueError):
                    archive.collect_elderly_women_page(cat)
            self.assertEqual(cat.all(), [])
            cat.close()


if __name__ == "__main__":
    unittest.main()
