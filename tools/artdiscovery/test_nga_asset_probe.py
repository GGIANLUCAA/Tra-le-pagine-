import io
import unittest
from PIL import Image
from nga_asset_probe import permitted, probe

def record(**kwargs):
    r={"id":"nga:12147","source":"NGA","title":"Test","source_url":"https://www.nga.gov/artworks/12147",
       "image_url":"https://api.nga.gov/iiif/01237f76-ea86-476f-8533-fde7672eb369/full/!1600,1600/0/default.jpg",
       "reported_openaccess":1,"reported_maxpixels":None,"asset_kind":"iiif_derivative_candidate"}
    r.update(kwargs)
    return r

class NgaAssetTests(unittest.TestCase):
    def test_strict_provenance(self):
        self.assertTrue(permitted(record()))
        for r in [record(reported_openaccess=0),record(reported_openaccess=True),record(reported_maxpixels=500),
                  record(image_url="https://evil.test/image.jpg"),record(source_url="https://www.nga.gov/artworks/9")]:
            self.assertFalse(permitted(r))
    def test_verified_jpeg_and_dedup(self):
        buf=io.BytesIO()
        Image.new("RGB",(32,24),"blue").save(buf,"JPEG")
        result=probe([record(),record()],fetch=lambda *a:buf.getvalue(),delay=lambda _:None)
        self.assertEqual(result["distinct"],1)
        self.assertEqual(result["originals_verified"],0)
        self.assertEqual(result["cloud_written"],0)
    def test_rate_limit(self):
        from urllib.error import HTTPError
        def fetch(url,cap):
            raise HTTPError(url,429,"rate",{},None)
        result=probe([record()],fetch=fetch,delay=lambda _:None)
        self.assertEqual(result["receipts"][0]["status"],"HOLD")

    def test_diverse_sample_excludes_prior_works(self):
        from nga_asset_probe import diverse_sample
        def row(n,tags):
            return record(id="nga:"+str(n),source_url="https://www.nga.gov/artworks/"+str(n),
                          thematic_candidates=tags)
        rows=[row(1,["women"]),row(2,["women"]),row(3,["women"]),row(4,["myth"]),row(5,["myth","animals"])]
        selected=diverse_sample(rows,limit=3,exclude=["nga:1"])
        self.assertEqual(len(selected),3)
        self.assertEqual(len({r["id"] for r in selected}),3)
        self.assertNotIn("nga:1",[r["id"] for r in selected])
        self.assertEqual(selected[0]["id"],"nga:5")
    def test_custom_batch_budget(self):
        buf=io.BytesIO()
        Image.new("RGB",(32,24),"blue").save(buf,"JPEG")
        rows=[record(id="nga:"+str(i),source_url="https://www.nga.gov/artworks/"+str(i)) for i in range(1,6)]
        result=probe(rows,fetch=lambda *a:buf.getvalue(),delay=lambda _:None,max_items=4)
        self.assertEqual(result["attempted"],4)
        self.assertEqual(result["verified"],4)
        self.assertEqual(result["distinct"],1)
        with self.assertRaises(ValueError):
            probe(rows,max_items=25)
