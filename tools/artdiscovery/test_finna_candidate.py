import unittest
from finna_candidate import finna


class FinnaCandidateTests(unittest.TestCase):
    def test_reference_only_and_encoded_identifier(self):
        def api(url, params):
            self.assertEqual(url,"https://api.finna.fi/v1/search")
            self.assertEqual(params["page"],2)
            self.assertEqual(params["limit"],3)
            return {"status":"OK","records":[{"id":"museum:1/2","title":"Painting"}]}
        rows=list(finna("dream",2,3,api))
        self.assertEqual(rows[0]["id"],"finna:museum:1/2")
        self.assertEqual(rows[0]["source_url"],"https://www.finna.fi/Record/museum%3A1%2F2")
        self.assertFalse(rows[0]["download_allowed"])
        self.assertIsNone(rows[0]["rights_evidence"])

    def test_duplicates_invalid_and_limit(self):
        data={"status":"OK","records":[{"id":"a","title":"One"},{"id":"a","title":"Same"},
                                      {"id":"b","title":""},{"id":"c","title":"Two"},
                                      {"id":"d","title":"Three"}]}
        rows=list(finna("art",1,2,lambda *_:data))
        self.assertEqual([x["id"] for x in rows],["finna:a","finna:c"])

    def test_bad_response(self):
        for data in ({},{"status":"ERROR","records":[]},{"status":"OK","records":None}):
            with self.assertRaises(ValueError):
                list(finna("art",1,2,lambda *_:data))

    def test_bounds(self):
        for page,limit in [(0,2),(101,2),(1,0),(1,21),(True,2)]:
            with self.assertRaises(ValueError):
                list(finna("art",page,limit,lambda *_:self.fail("network call")))


if __name__=="__main__":
    unittest.main()
