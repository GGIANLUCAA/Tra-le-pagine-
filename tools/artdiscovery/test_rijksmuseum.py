import json
import unittest
from unittest.mock import patch
import archive_v2 as a


class RijksmuseumTests(unittest.TestCase):
    def test_reference_only(self):
        doc={"orderedItems":[{"id":"https://id.rijksmuseum.nl/123"},{"id":"https://evil.example/999"}]}
        with patch.object(a.pilot,"api",return_value=doc), patch.object(a.pilot,"fetch",return_value=json.dumps({"_label":"Test painting"}).encode()), patch.object(a.time,"sleep"):
            rows=list(a.rijksmuseum("dream",1,2))
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["id"],"rijks:123")
        self.assertEqual(rows[0]["title"],"Test painting")
        self.assertFalse(rows[0]["download_allowed"])
        self.assertIsNone(rows[0]["rights_evidence"])

    def test_virtual_pages_without_overlap(self):
        doc={"orderedItems":[{"id":f"https://id.rijksmuseum.nl/{n}"} for n in range(1,101)],
             "next":{"id":"https://data.rijksmuseum.nl/search/collection?pageToken=abc"}}
        second={"orderedItems":[{"id":f"https://id.rijksmuseum.nl/{n}"} for n in range(101,121)]}
        with patch.object(a.pilot,"api",side_effect=[doc,second]) as api, patch.object(a.pilot,"fetch",return_value=b'{"_label":"Painting"}'), patch.object(a.time,"sleep"):
            rows=list(a.rijksmuseum("dream",34,3))
        self.assertEqual([x["id"] for x in rows],["rijks:100","rijks:101","rijks:102"])
        self.assertEqual(api.call_args_list[-1].args[1]["pageToken"],"abc")

    def test_bad_next_is_rejected(self):
        doc={"orderedItems":[],"next":{"id":"https://evil.example/search/collection?pageToken=abc"}}
        with patch.object(a.pilot,"api",return_value=doc), patch.object(a.time,"sleep"):
            with self.assertRaises(ValueError):
                list(a.rijksmuseum("dream",1,2))

    def test_detail_error_keeps_reference(self):
        doc={"orderedItems":[{"id":"https://id.rijksmuseum.nl/123"}]}
        with patch.object(a.pilot,"api",return_value=doc), patch.object(a.pilot,"fetch",side_effect=OSError("unavailable")), patch.object(a.time,"sleep"):
            rows=list(a.rijksmuseum("dream",1,1))
        self.assertEqual(len(rows),1)
        self.assertFalse(rows[0]["download_allowed"])
        self.assertEqual(rows[0]["title"],"Rijksmuseum object 123")


if __name__=="__main__":
    unittest.main()
