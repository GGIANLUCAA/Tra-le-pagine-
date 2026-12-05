import unittest
from unittest.mock import patch
import cv2
import numpy as np
from tools import artvision_photo_extract_private_v1 as m

class IsolationTests(unittest.TestCase):
    def setUp(self):
        f=np.arange(64*64,dtype=np.uint8).reshape((64,64))
        ok,encoded=cv2.imencode(".jpg",f)
        assert ok
        self.jpg=encoded.tobytes()
        self.sha=m.digest(self.jpg)

    def test_bad_jpeg_isolated_between_good_ones(self):
        keys=[m.PREFIX+"details/video/test/frame-"+str(i)+".jpg" for i in range(3)]
        bad=b"not a jpeg"
        expected=[self.sha,m.digest(bad),self.sha]
        doc={"items":[{"key":k,"sha256":s} for k,s in zip(keys,expected)]}
        def fetch(bucket,path,**kw):
            self.assertEqual(kw["read_attempts"],1)
            self.assertEqual(kw["timeout"],15)
            return 200,bad if path==m.keypath(keys[1]) else self.jpg
        with patch.object(m,"list_prefix",side_effect=[[{"key":"fixture.json"}],[]]),patch.object(m,"get",return_value=m.json.dumps(doc).encode()),patch.object(m,"req",side_effect=fetch) as reader,patch.object(m.time,"sleep"):
            hashes,isolated,total=m.prior_hashes()
        self.assertEqual(total,3)
        self.assertEqual(len(hashes),2)
        self.assertEqual(len(isolated),1)
        self.assertEqual(isolated[0]["key"],keys[1])
        self.assertEqual(isolated[0]["attempts"],3)
        self.assertEqual(reader.call_count,5)

    def test_transient_failure_recovers_valid_photo(self):
        with patch.object(m,"req",side_effect=[(503,b""),(200,self.jpg)]) as reader,patch.object(m.time,"sleep"):
            self.assertIsInstance(m.verified_photo_hash("photo",self.sha),int)
        self.assertEqual(reader.call_count,2)

    def test_systemic_auth_is_not_quarantined(self):
        with patch.object(m,"req",return_value=(403,b"")) as reader:
            with self.assertRaisesRegex(RuntimeError,"archive read HTTP 403"):
                m.check_archived_photo(("photo",self.sha))
        self.assertEqual(reader.call_count,1)

    def test_wrong_sha_not_accepted(self):
        with patch.object(m,"req",return_value=(200,self.jpg)),patch.object(m.time,"sleep"):
            h,record=m.check_archived_photo(("photo","0"*64))
        self.assertIsNone(h)
        self.assertEqual(record["reason"],"checksum mismatch")

    def test_missing_object_is_local(self):
        with patch.object(m,"req",return_value=(404,b"")) as reader,patch.object(m.time,"sleep"):
            h,record=m.check_archived_photo(("photo",self.sha))
        self.assertIsNone(h)
        self.assertEqual(record["reason"],"object not found")
        self.assertEqual(reader.call_count,3)


class DiversityV4Tests(unittest.TestCase):
    def setUp(self):
        # Synthetic textured composition: deterministic and independent of R2.
        rng=np.random.default_rng(42)
        self.image=cv2.resize(rng.integers(10,245,(24,24,3),dtype=np.uint8),(96,96),interpolation=cv2.INTER_CUBIC)
        cv2.circle(self.image,(40,35),14,(210,40,30),-1)
        cv2.rectangle(self.image,(60,60),(85,85),(25,200,70),-1)
    def test_same_view(self):
        self.assertTrue(m.same_composition_v4(self.image,self.image))
    def test_modest_zoom_and_pan(self):
        crop=self.image[5:89,8:92]
        zoom=cv2.resize(crop,(96,96),interpolation=cv2.INTER_CUBIC)
        self.assertTrue(m.same_composition_v4(self.image,zoom))
        self.assertTrue(m.same_composition_v4(zoom,self.image))
    def test_distinct_details_retained(self):
        crop=self.image[10:58,10:58]
        detail=cv2.resize(crop,(96,96),interpolation=cv2.INTER_CUBIC)
        self.assertFalse(m.same_composition_v4(self.image,detail))
    def test_different_composition_same_palette_retained(self):
        other=np.flip(self.image,axis=1).copy()
        self.assertFalse(m.same_composition_v4(self.image,other))
    def test_flat_ambiguous_never_grouped(self):
        flat=np.full((96,96,3),80,dtype=np.uint8)
        self.assertFalse(m.same_composition_v4(flat,flat))
    def test_changed_color_not_suppressed(self):
        changed=255-self.image
        self.assertFalse(m.same_composition_v4(self.image,changed))

if __name__=="__main__":
    unittest.main()
