"""Offline integration of the private cycle, with no network or cloud writes."""
import json
import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import run_cycle


class CycleIntegrationTests(unittest.TestCase):
    def test_private_queue_and_dry_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            calls=[]
            def fake_run(script,*args):
                calls.append((script,args))
                if script=="archive_v2.py":
                    (root/"report.json").write_text(json.dumps({"records":[]}))
                    (root/"previews").mkdir()
            with patch.object(run_cycle,"run",side_effect=fake_run), patch("sys.argv",["run_cycle","--state-dir",tmp]):
                run_cycle.main()
            queue=json.loads((root/"review-queue.json").read_text())
            self.assertEqual(queue["count"],0)
            self.assertFalse(queue["upload_authorized"])
            self.assertTrue((root/"gallery.html").is_file())
            self.assertTrue((root/"review.html").is_file())
            calibration=json.loads((root/"calibration.json").read_text())
            self.assertEqual(calibration["status"],"UNCALIBRATED")
            self.assertFalse(calibration["automatic_weight_changes"])
            self.assertFalse(calibration["social_prediction"])
            self.assertEqual(calibration["genres"],{})
            self.assertFalse((root/"calibration.json.tmp").exists())
            self.assertEqual([x[0] for x in calls],["archive_v2.py","social.py","r2_archive.py"])
            self.assertNotIn("--apply",calls[-1][1])
            self.assertFalse((root/"review-queue.json.tmp").exists())

    def test_nonempty_private_queue(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            calls=[]
            rows=[]
            def fake_run(script,*args):
                calls.append((script,args))
                if script=="archive_v2.py":
                    previews=root/"previews"
                    previews.mkdir()
                    for n in range(35):
                        image=Image.new("RGB",(32,32),(n*7,20,40))
                        path=previews/("0"*64+".jpg")
                        image.save(path,"JPEG")
                        data=path.read_bytes()
                        sha=hashlib.sha256(data).hexdigest()
                        path.rename(previews/(sha+".jpg"))
                        rows.append(dict(id=str(n),preview_file=sha+".jpg",preview_sha256=sha,
                            preview_bytes=len(data),aesthetic_raw=n,download_allowed=True,
                            rights_evidence="synthetic test",analysis_status="VISUAL_V2_UNCALIBRATED",
                            discovery_queries=[{"genre":"surreale"}],mood_tags=["surreale"]))
                    (root/"report.json").write_text(json.dumps({"records":rows}))
            with patch.object(run_cycle,"run",side_effect=fake_run), patch("sys.argv",["run_cycle","--state-dir",tmp]):
                run_cycle.main()
            queue=json.loads((root/"review-queue.json").read_text())
            self.assertEqual(queue["count"],30)
            calibration=json.loads((root/"calibration.json").read_text())
            self.assertEqual(calibration["genres"]["surreale"]["status"],"INSUFFICIENT_EVIDENCE")
            self.assertIsNone(calibration["genres"]["surreale"]["raw_agreement"])
            self.assertIsNone(calibration["genres"]["surreale"]["blended_agreement"])
            self.assertEqual((root/"review.html").read_text().count("<article data-id="),30)
            self.assertEqual(len({r["preview_sha256"] for r in queue["items"]}),30)
            self.assertTrue(all(set(r)=={"id","preview_sha256","preview_file","decision"} for r in queue["items"]))
            self.assertFalse(queue["upload_authorized"])
            self.assertNotIn("--apply",calls[-1][1])

    def test_discovery_visibility(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            site=root/"site"
            def fake_run(script,*args):
                if script!="archive_v2.py":
                    return
                previews=root/"previews"
                previews.mkdir()
                p=previews/"sample.jpg"
                Image.new("RGB",(32,32),"blue").save(p,"JPEG")
                data=p.read_bytes()
                sha=hashlib.sha256(data).hexdigest()
                p.rename(previews/(sha+".jpg"))
                rows=[dict(id="private",title="Review only",source_url="https://example.org/private",
                           preview_file=sha+".jpg",preview_sha256=sha,preview_bytes=len(data),
                           aesthetic_raw=4,download_allowed=False,rights_evidence=None,
                           discovery_preview_allowed=True,discovery_access_evidence="fixture",
                           analysis_status="VISUAL_V2_UNCALIBRATED"),
                      dict(id="ref",title="Source only",source_url="https://example.org/reference")]
                (root/"report.json").write_text(json.dumps({"records":rows}))
            with patch.object(run_cycle,"run",side_effect=fake_run), patch("sys.argv",["run_cycle","--state-dir",tmp,"--site-build",str(site)]):
                run_cycle.main()
            page=(root/"gallery.html").read_text()
            self.assertEqual(page.count("<article data-tags="),1)
            self.assertIn("Riutilizzo da verificare",page)
            self.assertIn("https://example.org/reference",page)
            self.assertEqual(list((site/"images").iterdir()),[])
            self.assertNotIn("Review only",(site/"index.html").read_text())
