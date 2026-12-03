import io
import unittest
from urllib.error import HTTPError
from PIL import Image
from smk_asset_probe import eligible, probe, RIGHTS

def row(n=1):
    return dict(id=f"{n}_object",public_domain=True,rights=RIGHTS,
                image_thumbnail=f"https://iip-thumb.smk.dk/iiif/jp2/test{n}.jp2/full/!1024,/0/default.jpg")

def jpeg():
    f=io.BytesIO()
    Image.new("RGB",(32,24),"blue").save(f,"JPEG")
    return f.getvalue()

class SMKAssetTests(unittest.TestCase):
    def test_strict_rights(self):
        for r in [dict(row(),public_domain=False),dict(row(),public_domain=1),
                  dict(row(),rights=None),dict(row(),rights=RIGHTS+"other")]:
            self.assertIsNone(eligible(r))
        self.assertEqual(eligible(row()),row()["image_thumbnail"])

    def test_host_path_and_query(self):
        for url in ["https://iip-thumb.smk.dk.evil.example/a.jpg",
                    "https://iip-thumb.smk.dk/iiif/jp2/a.jp2/full/!1024,/0/default.jpg?x=1",
                    "https://api.smk.dk/api/v1/download/test",
                    "http://iip-thumb.smk.dk/iiif/jp2/a.jp2/full/!1024,/0/default.jpg"]:
            self.assertIsNone(eligible(dict(row(),image_thumbnail=url)))
        self.assertIsNotNone(eligible(dict(row(),image_thumbnail="https://api.smk.dk/api/v1/thumbnail/0607f3ca-f8b9-4ecc-9fd0-af0607241cc7.jpg")))

    def test_bounded_probe_and_hashes(self):
        result=probe([dict(row(),public_domain=False),row(),row(),row(2),row(3)],
                     download=lambda *_:jpeg())
        self.assertEqual(result["attempted"],2)
        self.assertEqual(result["verified"],2)
        self.assertEqual(result["distinct"],1)
        self.assertEqual(result["originals_verified"],0)
        self.assertEqual(result["cloud_written"],0)
        self.assertEqual(result["receipts"][0]["pixels"],[32,24])

    def test_rate_limit_stops(self):
        calls=[]
        def download(url,cap):
            calls.append(url)
            raise HTTPError(url,429,"rate limited",None,None)
        self.assertEqual(probe([row(),row(2)],download=download)["verified"],0)
        self.assertEqual(len(calls),1)

    def test_invalid_jpeg(self):
        self.assertEqual(probe([row()],download=lambda *_:b"not jpeg")["verified"],0)

if __name__=="__main__":
    unittest.main()
