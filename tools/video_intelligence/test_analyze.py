import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import analyze

class TestVideoIntelligence(unittest.TestCase):
    def test_explicit_error(self):
        def fail():
            raise RuntimeError("test")
        self.assertEqual(analyze.stage(fail)["status"],"UNAVAILABLE")

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
    def test_real_synthetic_mp4(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"fixture.mp4"
            subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","color=c=red:s=160x240:r=25:d=2",
                "-f","lavfi","-i","color=c=blue:s=160x240:r=25:d=2",
                "-filter_complex","[0:v][1:v]concat=n=2:v=1:a=0[v]","-map","[v]",
                "-c:v","libx264","-pix_fmt","yuv420p",str(path)],check=True,timeout=60)
            before=analyze.sha256(path)
            report=analyze.analyze(path)
            self.assertAlmostEqual(report["metadata"]["duration_seconds"],4,places=1)
            self.assertEqual(report["source_sha256"],before)
            self.assertEqual(analyze.sha256(path),before)
            self.assertFalse(report["publication_approved"])
            self.assertEqual(report["audio"]["status"],"NO_AUDIO")
            if report["scenes"]["status"]=="MEASURED":
                self.assertEqual(report["scenes"]["data"]["cut_count"],1)
            if report["frames"]["status"]=="MEASURED":
                self.assertGreaterEqual(len(report["frames"]["data"]["samples"]),3)
            self.assertEqual(report["editorial_review"],"REQUIRED")

if __name__=="__main__":
    unittest.main()
