import tempfile, unittest
from pathlib import Path
import cv2, numpy as np
from image_studio import shortlist, digest, phash

class TestExtraction(unittest.TestCase):
    def test_hash_duplicate(self):
        im=np.random.default_rng(42).integers(0,256,(480,640,3),dtype=np.uint8)
        self.assertEqual(phash(im),phash(im.copy()))
    def test_wrong_sha(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'fake';p.write_bytes(b'wrong')
            with self.assertRaisesRegex(ValueError,'SOURCE_SHA_MISMATCH'): shortlist(p,Path(d)/'out','test','0'*64)
    def test_extract(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'fixture.avi'; writer=cv2.VideoWriter(str(p),cv2.VideoWriter_fourcc(*'MJPG'),5,(640,480));self.assertTrue(writer.isOpened())
            for i in range(15):
                im=np.zeros((480,640,3),dtype=np.uint8) if i<5 else np.random.default_rng(i//5).integers(0,256,(480,640,3),dtype=np.uint8)
                writer.write(im)
            writer.release();out=Path(d)/'out';r=shortlist(p,out,'synthetic',digest(p))
            self.assertEqual(r['sampled'],3);self.assertEqual(len(r['candidates']),2);self.assertEqual(r['approved'],0);self.assertFalse(r['publish_enabled'])
            for c in r['candidates']:
                self.assertEqual(digest(out/c['file']),c['sha256']);self.assertGreaterEqual(c['frame'],5)
            with self.assertRaises(FileExistsError): shortlist(p,out,'synthetic',digest(p))

if __name__=='__main__': unittest.main()
