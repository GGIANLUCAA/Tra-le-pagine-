import csv
import tempfile
import unittest
from pathlib import Path
from nga_catalog import discover

class NgaCatalogTests(unittest.TestCase):
    def test_join_only_open_painting_and_safe_host(self):
        with tempfile.TemporaryDirectory() as d:
            obj=Path(d)/"objects.csv"
            img=Path(d)/"images.csv"
            with obj.open("w",newline="",encoding="utf-8") as f:
                w=csv.writer(f)
                w.writerow(["objectid","title","classification","attribution"])
                w.writerows([[1,"Woman with a Cat","Painting","A"],[2,"Boy","Photograph","B"],[3,"Old Woman","Painting","C"],[4,"Night","Painting","D"]])
            with img.open("w",newline="",encoding="utf-8") as f:
                w=csv.writer(f)
                w.writerow(["depictstmsobjectid","uuid","iiifURL","openaccess","viewtype","maxpixels"])
                u="12345678-1234-1234-1234-123456789abc"
                root="https://api.nga.gov/iiif/"+u
                w.writerows([[1,u,root,1,"primary",""],[1,u,root,1,"primary",0],[2,u,root,1,"primary",0],[3,u,root,0,"primary",0],[4,u,"https://evil.test/iiif/"+u,1,"primary",0]])
            result=discover(obj,img)
            self.assertEqual(result["matched_paintings"],3)
            self.assertEqual(result["selected"],1)
            self.assertEqual(result["records"][0]["tags"],["donne","animali"])
            self.assertIsNone(result["records"][0]["reported_maxpixels"])
            self.assertFalse(result["records"][0]["download_allowed"])
            self.assertEqual(result["downloads"],0)
            self.assertEqual(result["cloud_written"],0)
