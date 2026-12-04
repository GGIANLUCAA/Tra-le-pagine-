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
    def test_site_contains_only_approved_preview_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            rows = []
            for number in range(2):
                body = f"preview {number}".encode()
                digest = hashlib.sha256(body).hexdigest()
                path = root / (digest + ".jpg")
                path.write_bytes(body)
                rows.append(dict(id=str(number), preview_file=path.name, preview_sha256=digest,
                                 preview_bytes=len(body), rights_evidence="fixture", download_allowed=True,
                                 analysis_status="VISUAL_V2_UNCALIBRATED", aesthetic_raw=4, title=str(number)))
            reviews = {"0": dict(decision="approved", preview_sha256=rows[0]["preview_sha256"],
                                 reviewer="reviewer", rights_ref="fixture")}
            site = root / "site"
            self.assertEqual(g.build_site({"records": rows}, root, site, reviews), 1)
            self.assertTrue((site / "index.html").is_file())
            self.assertEqual([path.name for path in (site / "images").iterdir()], [rows[0]["preview_file"]])

    def test_nonfinite_score_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); data=b"preview"; sha=hashlib.sha256(data).hexdigest()
            (root/(sha+".jpg")).write_bytes(data)
            row={"analysis_status":"VISUAL_V2_UNCALIBRATED","download_allowed":True,
                 "rights_evidence":"PD","preview_file":sha+".jpg","preview_sha256":sha,"preview_bytes":len(data),"aesthetic_raw":float("inf")}
            self.assertEqual(list(g.entries({"records":[row]},root)),[])

    def test_discovery_separates_preview_access_and_reuse(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); data=b"preview"; sha=hashlib.sha256(data).hexdigest()
            name=sha+".jpg"; (root/name).write_bytes(data)
            row=dict(id="1",title="Discovery image",source_url="https://example.org/art",
                     analysis_status="VISUAL_V2_UNCALIBRATED",download_allowed=False,
                     rights_evidence=None,preview_file=name,preview_sha256=sha,
                     preview_bytes=len(data),aesthetic_raw=5,
                     discovery_preview_allowed=True,discovery_access_evidence="fixture")
            link=dict(id="2",title="Link only",source_url="https://example.org/other")
            unsafe=dict(id="3",title="Unsafe link",source_url="javascript:alert(1)")
            out=root/"gallery.html"
            report={"records":[row,link,unsafe]}
            self.assertEqual(g.render(report,root,out),0)
            self.assertEqual(g.render(report,root,out,discovery=True),1)
            page=out.read_text()
            self.assertIn("Riutilizzo da verificare",page)
            self.assertIn("https://example.org/other",page)
            self.assertNotIn("javascript:alert",page)
            self.assertEqual(g.render(report,root,out,approved_only=True,discovery=True),0)
            self.assertNotIn("https://example.org/other",out.read_text())
            self.assertEqual(g.build_site(report,root,root/"site",{}),0)
            self.assertEqual(list((root/"site"/"images").iterdir()),[])
            row["discovery_access_evidence"]=""
            self.assertEqual(g.render(report,root,out,discovery=True),0)

if __name__=="__main__": unittest.main()
