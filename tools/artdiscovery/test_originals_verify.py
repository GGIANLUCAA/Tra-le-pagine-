import io
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from originals_verify import allowed, run, verify

def jpg(color="red"):
    f=io.BytesIO()
    Image.new("RGB",(32,24),color).save(f,"JPEG")
    return f.getvalue()

def row(n=1, **kwargs):
    return {"id":f"met:{n}","rights_evidence":"MET Open Access isPublicDomain=true",
            "original_url":f"https://images.metmuseum.org/test/{n}.jpg",**kwargs}

class OriginalVerificationTests(unittest.TestCase):
    def test_allowed_host(self):
        self.assertTrue(allowed(row()["original_url"]))
        for url in ["http://images.metmuseum.org/a.jpg","https://images.metmuseum.org.evil.test/a.jpg",
                    "https://images.metmuseum.org/a.jpg?x=1","https://images.metmuseum.org/a.png"]:
            self.assertFalse(allowed(url))

    def test_local_readback(self):
        data=jpg()
        with tempfile.TemporaryDirectory() as d:
            result=run({"items":[row(),row(2)]},Path(d),fetch=lambda url,cap:data)
            self.assertEqual(result["originals_verified"],2)
            self.assertEqual(result["distinct_originals"],1)
            self.assertEqual(result["cloud_written"],0)
            self.assertEqual(len(list(Path(d).glob("*.jpg"))),1)
            self.assertEqual(result["receipts"][0]["pixels"],[32,24])

    def test_rights_and_duplicates(self):
        with tempfile.TemporaryDirectory() as d:
            missing=dict(row(2),rights_evidence=None)
            result=run({"items":[row(),row(),missing]},Path(d),fetch=lambda url,cap:jpg())
            self.assertEqual(result["attempted"],1)

    def test_budget_and_corruption(self):
        with tempfile.TemporaryDirectory() as d:
            result=run({"items":[row()]},Path(d),budget=2,fetch=lambda url,cap:jpg())
            self.assertEqual(result["originals_verified"],0)
            self.assertFalse(list(Path(d).glob("*.jpg")))
        with self.assertRaises(Exception):
            verify(b"not an image")

    def test_receipt_keeps_rights_and_distinguishes_original(self):
        data=jpg()
        record=row(source_url="https://www.metmuseum.org/art/collection/search/1",title="Test",artist="Fixture")
        with tempfile.TemporaryDirectory() as d:
            result=run({"items":[record]},Path(d),fetch=lambda url,cap:data)
            receipt=result["receipts"][0]
            self.assertEqual(receipt["rights_evidence"],record["rights_evidence"])
            self.assertEqual(receipt["source_url"],record["source_url"])
            self.assertEqual(receipt["asset_kind"],"original")
            self.assertEqual(receipt["object_key"],"originals/sha256/"+verify(data)["sha256"]+".jpg")
            self.assertEqual(result["cloud_written"],0)

    def test_existing_corrupt_file(self):
        data=jpg()
        with tempfile.TemporaryDirectory() as d:
            (Path(d)/(verify(data)["sha256"]+".jpg")).write_bytes(b"corrupt")
            result=run({"items":[row()]},Path(d),fetch=lambda url,cap:data)
            self.assertEqual(result["originals_verified"],0)

if __name__=="__main__":
    unittest.main()
