import unittest
from unittest.mock import patch
from thematic_web_seeds import resolve

class ExactWebSeedTests(unittest.TestCase):
    def test_exact_painting_and_permission(self):
        obj={"id":123,"accession_number":"1977.37.1","title":"Scenes of Witchcraft: Morning",
             "type":"Painting","share_license_status":"CC0","images":{"web":{"url":"https://openaccess-cdn.clevelandart.org/1977.37.1/1977.37.1_web.jpg"}}}
        with patch("thematic_web_seeds.pilot.api",return_value={"data":obj}):
            row=resolve("cma","1977.37.1",obj["title"],("streghe_donne_misteriose",))
            self.assertTrue(row["download_allowed"])
            self.assertEqual(row["discovery_queries"][0]["genre"],"streghe_donne_misteriose")
            self.assertTrue(row["web_seed"])
        for bad in (dict(obj,type="Print"),dict(obj,accession_number="other"),
                    dict(obj,images={"web":{"url":"https://example.org/a.jpg"}})):
            with patch("thematic_web_seeds.pilot.api",return_value={"data":bad}):
                with self.assertRaises(ValueError):
                    resolve("cma","1977.37.1",obj["title"],())
        with patch("thematic_web_seeds.pilot.api",return_value={"data":dict(obj,share_license_status="copyright")}):
            self.assertFalse(resolve("cma","1977.37.1",obj["title"],())["download_allowed"])

    def test_met_requires_exact_id_medium_and_rights(self):
        obj={"objectID":436607,"title":"An Allegory","classification":"Paintings",
             "primaryImageSmall":"https://images.metmuseum.org/test.jpg","isPublicDomain":True}
        with patch("thematic_web_seeds.pilot.api",return_value=obj):
            row=resolve("met","436607","An Allegory",("alchimia_magia_esoterismo",))
            self.assertEqual(row["id"],"met:436607")
            self.assertTrue(row["download_allowed"])
        with patch("thematic_web_seeds.pilot.api",return_value=dict(obj,classification="Prints")):
            with self.assertRaises(ValueError):
                resolve("met","436607","An Allegory",())
