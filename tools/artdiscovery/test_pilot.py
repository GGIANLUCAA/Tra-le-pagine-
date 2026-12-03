import unittest
from unittest.mock import patch
import pilot

class PilotTest(unittest.TestCase):
    def test_multi_tag_dedup(self):
        def fake(term,page,limit):
            yield {"id":"one","download_allowed":False}
        with patch.object(pilot.time,"sleep"):
            records,errors=pilot.collect(["donne","bambini"],1,1,[fake])
        self.assertEqual(len(records),1)
        self.assertEqual({q["genre"] for q in records[0]["discovery_queries"]},{"donne","bambini"})
        self.assertEqual(records[0]["publication_status"],"HOLD")
        self.assertFalse(errors)

    def test_source_error_isolated(self):
        def bad(*args):
            raise OSError("source unavailable")
        def good(*args):
            yield {"id":"ok","download_allowed":True}
        with patch.object(pilot.time,"sleep"):
            records,errors=pilot.collect(["donne"],1,1,[bad,good])
        self.assertEqual(len(records),1)
        self.assertEqual(len(errors),2)

    def test_chicago_rights_unknown(self):
        with patch.object(pilot,"api",return_value={"data":[{"id":1,"image_id":"abc","is_public_domain":False}]}):
            r=list(pilot.chicago("woman",1,1))[0]
        self.assertFalse(r["download_allowed"])
        self.assertIsNone(r["rights_evidence"])

    def test_cleveland_cc0(self):
        with patch.object(pilot,"api",return_value={"data":[{"id":1,"accession_number":"1.2","images":{"web":{"url":"https://example.org/a.jpg"}},"share_license_status":"CC0"}]}):
            r=list(pilot.cleveland("woman",1,1))[0]
        self.assertTrue(r["download_allowed"])

    def test_duplicate(self):
        self.assertEqual(pilot.duplicate(0b11,1.0,[("original",0b10,1.01)]),"original")
        self.assertIsNone(pilot.duplicate(0b11,2.0,[("original",0b10,1.01)]))

if __name__=="__main__":
    unittest.main()
