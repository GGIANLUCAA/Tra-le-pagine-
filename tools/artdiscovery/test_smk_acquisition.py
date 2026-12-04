"""Regression: SMK uses the normal acquisition cycle, not a reference-only probe."""
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from PIL import Image
import archive_v2 as v
import expansion_candidates as candidates
import smk_asset_probe as smk

def source_record():
    return {"id":"123_object","object_number":"KMS 1","titles":[{"title":"Landscape"}],
        "public_domain":True,"rights":smk.RIGHTS,
        "image_thumbnail":"https://iip-thumb.smk.dk/iiif/jp2/test.jp2/full/!1024,/0/default.jpg"}

def jpeg():
    f=io.BytesIO()
    Image.new("RGB",(80,60),"teal").save(f,"JPEG")
    return f.getvalue()

class SMKAcquisitionTests(unittest.TestCase):
    def discover(self, item):
        with patch.object(candidates.pilot,"api",return_value={"items":[item]}):
            return list(candidates.smk("landscape",1,3))[0]

    def test_strict_gate_and_reference_probe(self):
        item=source_record()
        row=self.discover(item)
        self.assertTrue(row["download_allowed"])
        self.assertEqual(row["asset_kind"],"museum_thumbnail")
        self.assertEqual(row["rights_evidence"],"SMK public_domain=true; "+smk.RIGHTS)
        self.assertNotIn("original_url",row)
        for override in ({"rights":None},{"public_domain":False},
                         {"image_thumbnail":"https://example.org/a.jpg"}):
            self.assertFalse(self.discover(dict(item,**override))["download_allowed"])
        with patch.object(candidates.pilot,"api",return_value={"items":[item]}):
            ref=list(candidates.smk_reference("landscape",1,3))[0]
        self.assertFalse(ref["download_allowed"])
        self.assertIsNone(ref["rights_evidence"])

    def test_real_jpeg_fixture_normal_cycle_and_resume(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            cat=v.Catalog(root/"catalog.db")
            self.addCleanup(cat.close)
            row=self.discover(source_record())
            row.update(discovery_queries=[{"genre":"paesaggi","term":"landscape"}],
                       analysis_status="NOT_RUN",publication_status="HOLD")
            cat.ingest([row])
            vision=Mock()
            vision.analyze.return_value={"analysis_status":"VISUAL_V2_UNCALIBRATED","aesthetic_raw":5.0}
            with patch.object(smk,"fetch",return_value=jpeg()) as fetch, patch.object(v.pilot,"fetch") as generic,patch.object(v.time,"sleep"):
                stats=v.run_analysis(cat,vision,3,root/"previews")
                self.assertEqual(stats["new_visual"],1)
                self.assertEqual(stats["image_attempts"],1)
                self.assertTrue(v.valid_preview(cat.get(row["id"]),root/"previews"))
                self.assertEqual(cat.get(row["id"])["publication_status"],"HOLD")
                self.assertEqual(v.run_analysis(cat,vision,3,root/"previews")["image_attempts"],0)
                fetch.assert_called_once_with(row["image_url"],smk.CAP)
                generic.assert_not_called()
                vision.analyze.assert_called_once()

    def test_stored_permission_mismatch_never_fetches(self):
        with tempfile.TemporaryDirectory() as d:
            cat=v.Catalog(Path(d)/"catalog.db")
            self.addCleanup(cat.close)
            row=self.discover(source_record())
            row.update(reported_public_domain=False,analysis_status="NOT_RUN")
            cat.put(row)
            with patch.object(smk,"fetch") as fetch, patch.object(v.time,"sleep"):
                result=v.run_analysis(cat,None,1)
                fetch.assert_not_called()
                self.assertEqual(result["new_visual"],0)
                self.assertEqual(cat.get(row["id"])["analysis_status"],"ERROR")

if __name__=="__main__":
    unittest.main()
