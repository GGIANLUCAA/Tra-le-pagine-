import json
import unittest
from unittest.mock import patch
import pilot
import archive_v2

class PaintingOnlyTests(unittest.TestCase):
    def test_aic_type_filter(self):
        rows=[{"id":i,"image_id":"example","artwork_type_title":kind}
              for i,kind in ((1,"Painting"),(2,"Print"),(3,None))]
        with patch.object(pilot,"api",return_value={"data":rows}):
            self.assertEqual([x["id"] for x in pilot.chicago("witch",1,3,paintings_only=True)],["aic:1"])
            self.assertEqual(len(list(pilot.chicago("witch",1,3))),3)
    def test_cma_type_filter(self):
        rows=[{"id":i,"accession_number":str(i),"type":kind,"images":{"web":{"url":"https://example.invalid/a.jpg"}}}
              for i,kind in ((1,"Painting"),(2,"Print"),(3,None))]
        with patch.object(pilot,"api",return_value={"data":rows}) as api:
            self.assertEqual([x["id"] for x in pilot.cleveland("witch",1,3,paintings_only=True)],["cma:1"])
            self.assertEqual(api.call_args.args[1]["type"],"Painting")
    def test_met_classification_filter(self):
        rows=[{"objectID":i,"classification":kind,"primaryImageSmall":"https://images.metmuseum.org/a.jpg"}
              for i,kind in ((1,"Paintings"),(2,"Prints"),(3,None))]
        with patch.object(pilot,"api",return_value={"objectIDs":[1,2,3]}), \
             patch.object(pilot,"fetch",side_effect=[json.dumps(x).encode() for x in rows]), \
             patch.object(archive_v2.time,"sleep"):
            self.assertEqual([x["id"] for x in archive_v2.met("witch",1,3,paintings_only=True)],["met:1"])
