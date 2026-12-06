import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
import advanced

class TestAdvanced(unittest.TestCase):
    def test_missing_models(self):
        with tempfile.TemporaryDirectory() as d:
            missing=Path(d)/"missing"
            with self.assertRaises(ValueError):
                advanced.hands(missing,4,missing)
            with self.assertRaises(ValueError):
                advanced.paddle(missing,4,missing,missing)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("tesseract"),"Local executables required")
    def test_real_ocr(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"title.mp4"
            subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i",
                "color=c=white:s=640x480:r=10:d=2","-vf",
                "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text=ART VISION:fontsize=64:fontcolor=black:x=60:y=170",
                "-c:v","libx264","-pix_fmt","yuv420p",str(path)],check=True,timeout=60)
            report=advanced.tesseract(path,2)
            self.assertTrue(report["complete"])
            words=[w["text"] for r in report["samples"] for w in r["words"]]
            self.assertIn("ART",words)
            self.assertIn("VISION",words)
            print("OCR fixture words:",words)
