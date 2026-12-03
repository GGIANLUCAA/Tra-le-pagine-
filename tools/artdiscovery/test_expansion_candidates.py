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
        self.assertNotIn("finna", archive_v2.SOURCES)
