"""Technical fixtures only, not a production or editorial approval."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path
import optional_tools

def cmd(*args):
    subprocess.run(args,check=True,timeout=90)

def run(tool,root):
    if tool=="imagededup":
        from PIL import Image,ImageDraw
        image=Image.new("RGB",(256,256),"white")
        ImageDraw.Draw(image).ellipse((20,30,170,210),fill="black")
        image.save(root/"a.png")
        image.save(root/"copy.png")
        other=Image.new("RGB",(256,256),"black")
        ImageDraw.Draw(other).rectangle((130,0,255,90),fill="white")
        other.save(root/"other.png")
        report=optional_tools.duplicates(root)
        assert any(row[0]=="copy.png" for row in report["candidate_matches"]["a.png"]),report
        return report
    if tool=="silero":
        wav=root/"speech.wav"
        cmd("espeak-ng","-v","en","-w",str(wav),"This is a test of speech detection. A second sentence follows.")
        report=optional_tools.speech(wav)
        assert report["speech_seconds"]>0,report
        return report
    if tool=="mediapipe":
        import advanced
        video=root/"hand.mp4"
        cmd("ffmpeg","-v","error","-loop","1","-i","/tmp/hand_fixture.jpg","-vf",
            "scale=640:-2","-t","2","-c:v","libx264","-pix_fmt","yuv420p",str(video))
        report=advanced.hands(video,2,Path("/tmp/hand_landmarker.task"))
        assert any(r.get("hands_detected",0)>0 for r in report["samples"]),report
        return report
    if tool=="paddleocr":
        from paddleocr import PaddleOCR
        import cv2
        import numpy as np
        image=np.full((480,640,3),255,dtype=np.uint8)
        cv2.putText(image,"ART VISION",(65,250),cv2.FONT_HERSHEY_SIMPLEX,2,(0,0,0),4)
        # Explicit upstream public model acquisition on a disposable CPU runner only.
        ocr=PaddleOCR(text_detection_model_name="PP-OCRv5_mobile_det",
                      text_recognition_model_name="PP-OCRv5_mobile_rec",device="cpu",
                      use_doc_orientation_classify=False,use_doc_unwarping=False,use_textline_orientation=False)
        text=[str(t) for r in ocr.predict(image) for t in r["rec_texts"]]
        assert "ART" in " ".join(text).upper() and "VISION" in " ".join(text).upper(),text
        return {"backend":"paddleocr","text":text,"fixture":"synthetic title"}
    raise ValueError(tool)

if __name__=="__main__":
    tool,out=sys.argv[1:]
    with tempfile.TemporaryDirectory() as d:
        report=run(tool,Path(d))
    report={"tool":tool,"technical_fixture_only":True,"result":report}
    Path(out).write_text(json.dumps(report,indent=2,allow_nan=False),encoding="utf-8")
    print(json.dumps(report,indent=2))
