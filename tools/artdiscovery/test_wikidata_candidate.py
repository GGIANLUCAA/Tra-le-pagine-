import unittest
from unittest.mock import patch
from wikidata_candidate import discover

def claim(v,rank="normal"):
    return {"rank":rank,"mainsnak":{"snaktype":"value","datavalue":{"value":v}}}

class WikidataCandidateTests(unittest.TestCase):
    def test_exact_subject_and_safe_reference_only(self):
        hits={"query":{"search":[{"title":"Q1"},{"title":"Q2"},{"title":"Q3"},{"title":"Q1"},{"title":"../bad"}]}}
        def entity(sid, file):
            return {"labels":{"en":{"value":"Painting"}},"claims":{"P31":[claim({"id":"Q3305213"})],"P180":[claim({"id":sid})],"P18":[claim(file)]}}
        data={"entities":{"Q1":entity("Q146","Cat painting.jpg"),"Q2":entity("Q144","Dog.jpg"),"Q3":entity("Q146","../bad.jpg")}}
        with patch("wikidata_candidate.pilot.api",side_effect=[hits,data]) as api:
            rows=discover("cat",2,5)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["id"],"wikidata:Q1")
        self.assertEqual(rows[0]["commons_file"],"Cat painting.jpg")
        self.assertFalse(rows[0]["download_allowed"])
        self.assertIsNone(rows[0]["rights_evidence"])
        self.assertEqual(api.call_args_list[0].args[1]["sroffset"],5)
        self.assertEqual(api.call_args_list[1].args[1]["ids"],"Q1|Q2|Q3")
    def test_bounds_and_error(self):
        with self.assertRaises(ValueError):
            discover("cat",0)
        with self.assertRaises(ValueError):
            discover("cat",1,100)
        with patch("wikidata_candidate.pilot.api",return_value={"error":{"code":"maxlag"}}):
            with self.assertRaises(ValueError):
                discover("cat")
