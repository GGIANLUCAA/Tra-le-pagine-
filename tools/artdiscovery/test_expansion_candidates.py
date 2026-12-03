import unittest
from unittest.mock import patch
import expansion_candidates as candidates


class CandidateTests(unittest.TestCase):
    def test_wellcome_reference_only(self):
        with patch.object(candidates.pilot, "api", return_value={"results": [
            {"id": "abcdefgh", "title": "Painting"},
            {"id": "../bad", "title": "Invalid"},
            {"id": "12345678", "title": " "}
        ]}):
            rows = list(candidates.wellcome("painting", 1, 10))
        self.assertEqual(len(rows), 1)
        self.assertFalse(rows[0]["download_allowed"])
        self.assertIsNone(rows[0]["rights_evidence"])

    def test_princeton_reference_only(self):
        with patch.object(candidates.pilot, "api", return_value={"hits": {"hits": [
            {"_source": {"objectid": 123, "displaytitle": "Painting"}},
            {"_source": {"objectid": "bad", "displaytitle": "Invalid"}}
        ]}}):
            rows = list(candidates.princeton("painting", 1, 10))
        self.assertEqual(len(rows), 1)
        self.assertFalse(rows[0]["download_allowed"])
        self.assertIsNone(rows[0]["rights_evidence"])

    def test_invalid_responses(self):
        with patch.object(candidates.pilot, "api", return_value={}):
            with self.assertRaises(ValueError):
                list(candidates.wellcome("painting", 1, 10))
            with self.assertRaises(ValueError):
                list(candidates.princeton("painting", 1, 10))

    def test_princeton_timeout(self):
        with patch.object(candidates.pilot, "api", return_value={
            "timed_out": True, "hits": {"hits": []}
        }):
            with self.assertRaises(ValueError):
                list(candidates.princeton("painting", 1, 10))

    def test_validated_connectors_are_registered(self):
        import archive_v2
        self.assertIs(archive_v2.SOURCES["wellcome"], candidates.wellcome)
        self.assertIs(archive_v2.SOURCES["princeton"], candidates.princeton)
        self.assertIs(archive_v2.SOURCES["internet_archive"], candidates.internet_archive)
        self.assertIs(archive_v2.SOURCES["smk"], candidates.smk)
        self.assertNotIn("finna", archive_v2.SOURCES)

    def test_internet_archive_metadata_only(self):
        fixture={"response":{"docs":[{"identifier":"historic-art.1","title":"Print"},
                                      {"identifier":"../bad","title":"Bad"},
                                      {"identifier":"valid","title":""}]}}
        with patch.object(candidates.pilot,"api",return_value=fixture) as api:
            rows=list(candidates.internet_archive("painting",2,3))
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["id"],"ia:historic-art.1")
        self.assertFalse(rows[0]["download_allowed"])
        self.assertIsNone(rows[0]["rights_evidence"])
        self.assertEqual(api.call_args.args[1]["page"],2)

    def test_internet_archive_invalid_response(self):
        with patch.object(candidates.pilot,"api",return_value={}):
            with self.assertRaises(ValueError):
                list(candidates.internet_archive("painting",1,3))

    def test_smk_english_translation_and_reference_only(self):
        fixture={"items":[{"id":"123_object","object_number":"KMS 1","titles":[
            {"title":"Landskab","language":"da-DK"},
            {"translation":"Landscape","language":"en-US"}],
            "public_domain":True,"production":[{"creator":"Artist"}]},
            {"id":"../bad","object_number":"bad","titles":[]}]}
        with patch.object(candidates.pilot,"api",return_value=fixture) as api:
            rows=list(candidates.smk("landscape",2,3))
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["title"],"Landscape")
        self.assertEqual(rows[0]["artist"],"Artist")
        self.assertFalse(rows[0]["download_allowed"])
        self.assertIsNone(rows[0]["rights_evidence"])
        self.assertEqual(api.call_args.args[1]["offset"],3)

    def test_smk_invalid_response(self):
        with patch.object(candidates.pilot,"api",return_value={}):
            with self.assertRaises(ValueError):
                list(candidates.smk("painting",1,3))
