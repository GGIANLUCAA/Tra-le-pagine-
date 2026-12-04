import unittest
from unittest.mock import patch
import international_candidates as candidates

class InternationalCandidateTests(unittest.TestCase):
    def test_japan_search_validated_metadata_only(self):
        fixture={"list":[{"id":"museum-123","common":{"title":"浮世絵","titleEn":"Woodblock print","contentsRightsType":"CC0"}},
                         {"id":"../unsafe","common":{"title":"Invalid"}}]}
        with patch.object(candidates.pilot,"api",return_value=fixture) as api:
            rows=list(candidates.japan_search("浮世絵",2,3))
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["id"],"jps:museum-123")
        self.assertEqual(rows[0]["title"],"Woodblock print")
        self.assertFalse(rows[0]["download_allowed"])
        self.assertIsNone(rows[0]["rights_evidence"])
        self.assertEqual(api.call_args.args[1]["from"],3)

    def test_invalid_search_response(self):
        with patch.object(candidates.pilot,"api",return_value={}):
            with self.assertRaises(ValueError):
                list(candidates.japan_search("浮世絵",1,3))

    def test_registered_source_and_holds(self):
        import archive_v2
        self.assertIs(archive_v2.SOURCES["japan_search"],candidates.japan_search)
        self.assertNotIn("gallica",archive_v2.SOURCES)
        self.assertNotIn("finna",archive_v2.SOURCES)

    def test_gallica_rejects_xml_entities(self):
        with patch.object(candidates.pilot,"fetch",return_value=b'<!DOCTYPE x [<!ENTITY z "bad">]><x/>'):
            with self.assertRaises(ValueError):
                list(candidates.gallica("estampe",1,3))
