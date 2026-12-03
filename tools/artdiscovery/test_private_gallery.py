import hashlib
import tempfile
import unittest
from pathlib import Path
import private_gallery as g

class GalleryTests(unittest.TestCase):
    def test_only_verified_and_escaped(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); data=b"preview"; sha=hashlib.sha256(data).hexdigest()
            name=sha+".jpg"; (root/name).write_bytes(data)
            row={"id":"1","analysis_status":"VISUAL_V2_UNCALIBRATED","download_allowed":True,
                 "rights_evidence":"PD","preview_file":name,"preview_sha256":sha,"preview_bytes":len(data),
                 "aesthetic_raw":5.2,"title":"<script>alert(1)</script>","source_url":"javascript:alert(1)",
                 "subject_tags":["donne"],"source":"MET"}
            out=root/"gallery.html"
            self.assertEqual(g.render({"records":[row,dict(row,id="2",download_allowed=False),dict(row,id="3",preview_sha256="0"*64)]},root,out),1)
            html=out.read_text()
            self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;",html)
            self.assertNotIn('href="javascript:',html)
            self.assertIn('data-tags="donne"',html)
    def test_nonfinite_score_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); data=b"preview"; sha=hashlib.sha256(data).hexdigest()
            (root/(sha+".jpg")).write_bytes(data)
            row={"analysis_status":"VISUAL_V2_UNCALIBRATED","download_allowed":True,
                 "rights_evidence":"PD","preview_file":sha+".jpg","preview_sha256":sha,"preview_bytes":len(data),"aesthetic_raw":float("inf")}
            self.assertEqual(list(g.entries({"records":[row]},root)),[])

if __name__=="__main__": unittest.main()
