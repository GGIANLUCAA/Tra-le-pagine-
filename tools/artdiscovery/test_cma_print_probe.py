import io
import unittest
from PIL import Image
from cma_print_probe import candidate, probe

def record(n=1, **overrides):
    a="1900."+str(n)
    return dict({"id":n,"type":"Painting","share_license_status":"CC0","accession_number":a,
        "title":"Test","images":{"print":{"url":f"https://openaccess-cdn.clevelandart.org/{a}/{a}_print.jpg"}}},**overrides)

class CmaPrintTests(unittest.TestCase):
    def test_strict_source(self):
        self.assertEqual(candidate(record())["asset_kind"],"museum_print_jpeg")
        for r in (record(type="Print"),record(share_license_status="Copyrighted"),
                  record(images={"print":{"url":"https://evil.test/image.jpg"}})):
            self.assertIsNone(candidate(r))
    def test_verified_not_original(self):
        b=io.BytesIO()
        Image.new("RGB",(32,24),"blue").save(b,"JPEG")
        result=probe(search=lambda *a:{"data":[record(),record()]},fetch=lambda *a:b.getvalue(),delay=lambda _:None)
        self.assertEqual(result["distinct"],1)
        self.assertEqual(result["original_tiff_verified"],0)
        self.assertEqual(result["cloud_written"],0)
    def test_local_retention_and_duplicate_integrity(self):
        import tempfile
        from pathlib import Path
        import hashlib
        b=io.BytesIO()
        Image.new("RGB",(32,24),"blue").save(b,"JPEG")
        raw=b.getvalue()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            kwargs=dict(search=lambda *a:{"data":[record(),record(2)]},
                        fetch=lambda *a:raw,delay=lambda _:None,directory=root)
            first=probe(**kwargs)
            self.assertEqual(first["distinct"],1)
            self.assertEqual(len(list(root.glob("*.jpg"))),1)
            good=first["receipts"][0]
            self.assertTrue(good["local_verified"])
            path=root/good["local_file"]
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),good["sha256"])
            second=probe(**kwargs)
            self.assertEqual(second["verified"],2)
            path.write_bytes(b"corrupted")
            third=probe(**kwargs)
            self.assertEqual(third["verified"],0)
            self.assertEqual(path.read_bytes(),b"corrupted")

    def test_rate_limit_stops(self):
        from urllib.error import HTTPError
        calls=[]
        def fetch(url,cap):
            calls.append(url)
            raise HTTPError(url,429,"rate",{},None)
        result=probe(search=lambda *a:{"data":[record(),record(2)]},fetch=fetch,delay=lambda _:None)
        self.assertEqual(len(calls),1)
        self.assertEqual(result["receipts"][0]["status"],"HOLD")
