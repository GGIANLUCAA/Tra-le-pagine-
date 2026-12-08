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

    def test_local_import_does_not_repeat_first_300(self):
        from nga_catalog import catalog_rows
        with tempfile.TemporaryDirectory() as d:
            obj=Path(d)/"objects.csv"
            img=Path(d)/"images.csv"
            with obj.open("w",newline="",encoding="utf-8") as f:
                w=csv.writer(f)
                w.writerow(["objectid","title","classification","attribution"])
                w.writerows([[i,"Woman "+str(i),"Painting","Artist"] for i in range(1,306)])
            with img.open("w",newline="",encoding="utf-8") as f:
                w=csv.writer(f)
                w.writerow(["depictstmsobjectid","uuid","iiifURL","openaccess","viewtype","maxpixels"])
                for i in range(1,306):
                    u="12345678-1234-1234-1234-"+str(i).zfill(12)
                    w.writerow([i,u,"https://api.nga.gov/iiif/"+u,1,"primary",""])
            sample=discover(obj,img,limit=60)
            self.assertEqual(sample["selected"],60)
            records=list(catalog_rows(obj,img))
            self.assertEqual(len(records),305)
            self.assertEqual(len({r["id"] for r in records}),305)
            self.assertTrue(all(r["download_allowed"] for r in records))

    def test_title_theme_hints_remain_separate_from_visual_decisions(self):
        from nga_catalog import title_tags, THEMATIC_TERMS
        self.assertEqual(len(THEMATIC_TERMS),25)
        _, tags = title_tags("Old Woman with a Cat")
        self.assertIn("donne_anziane",tags)
        self.assertIn("gatti_animali_misteriosi",tags)
        self.assertNotIn("donne_piedi_scalzi",tags)
        self.assertNotIn("giovani_donne_fanciulle",tags)
        _, tags = title_tags("Circe and Her Lovers in a Landscape")
        self.assertIn("figure_mitologiche",tags)
        self.assertIn("baci_amori_abbracci",tags)
        self.assertIn("streghe_donne_misteriose",tags)
        self.assertEqual(title_tags("An Allegorical Portrait")[1],[])

    def test_artist_filter_admits_untagged_title_but_keeps_rights_gates(self):
        from nga_catalog import catalog_rows
        with tempfile.TemporaryDirectory() as d:
            obj=Path(d)/"objects.csv"
            img=Path(d)/"images.csv"
            with obj.open("w",newline="",encoding="utf-8") as f:
                w=csv.writer(f)
                w.writerow(["objectid","title","classification","attribution"])
                w.writerows([[1,"The Arrival","Painting","Target Artist"],[2,"Boy","Painting","Other Artist"],[3,"The Return","Painting","Target Artist"],[4,"Untitled","Photograph","Target Artist"]])
            with img.open("w",newline="",encoding="utf-8") as f:
                w=csv.writer(f)
                w.writerow(["depictstmsobjectid","uuid","iiifURL","openaccess","viewtype","maxpixels"])
                for i in range(1,5):
                    u="12345678-1234-1234-1234-"+str(i).zfill(12)
                    w.writerow([i,u,"https://api.nga.gov/iiif/"+u,int(i!=3),"primary",""])
            self.assertEqual([r["id"] for r in catalog_rows(obj,img)],["nga:2"])
            chosen=list(catalog_rows(obj,img,artist_filter=lambda name:name=="Target Artist"))
            self.assertEqual([r["id"] for r in chosen],["nga:1"])
            self.assertTrue(chosen[0]["download_allowed"])
            self.assertEqual(chosen[0]["thematic_candidates"],[])
            self.assertEqual(chosen[0]["discovery_queries"],[])
