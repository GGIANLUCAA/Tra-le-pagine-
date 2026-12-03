"""Offline integration of the private cycle, with no network or cloud writes."""
import json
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
            self.assertEqual([x[0] for x in calls],["archive_v2.py","social.py","r2_archive.py"])
            self.assertNotIn("--apply",calls[-1][1])
            self.assertFalse((root/"review-queue.json.tmp").exists())
