"""Optional offline image analysis. No remote model acquisition by this module."""
import csv
import io
import subprocess
from pathlib import Path

def samples(path, duration):
    import cv2
    cap=cv2.VideoCapture(str(path))
    try:
        for t in sorted({t for t in (0,1,3,5,7,max(0,duration-1)) if t<duration}):
            cap.set(cv2.CAP_PROP_POS_MSEC,t*1000)
            ok,frame=cap.read()
            yield t,frame if ok else None
    finally:
        cap.release()

def collect(path,duration,infer):
    rows=[]
    for t,frame in samples(path,duration):
        rows.append({"seconds":t,"status":"DECODE_FAILED"} if frame is None else
                    {"seconds":t,"status":"MEASURED",**infer(frame)})
    if not any(r["status"]=="MEASURED" for r in rows):
        raise ValueError("No decodable samples")
    return {"samples":rows,"complete":all(r["status"]=="MEASURED" for r in rows)}

def tesseract(path,duration,language="eng"):
    import cv2
    def infer(frame):
        ok,png=cv2.imencode(".png",frame)
        if not ok:
            raise ValueError("PNG encoding failed")
        output=subprocess.run(["tesseract","stdin","stdout","-l",language,"--psm","11","tsv"],
                              input=png.tobytes(),capture_output=True,check=True,timeout=30)
        words=[]
        h,w=frame.shape[:2]
        for row in csv.DictReader(io.StringIO(output.stdout.decode("utf-8")),delimiter="\t"):
            text=(row.get("text") or "").strip()
            if text and float(row["conf"])>=0:
                x,y,bw,bh=(int(row[k]) for k in ("left","top","width","height"))
                words.append({"text":text,"confidence":float(row["conf"])/100,
                    "box_normalized":[x/w,y/h,(x+bw)/w,(y+bh)/h],"height_fraction":bh/h})
        return {"words":words}
    return {"backend":"tesseract",**collect(path,duration,infer),
            "note":"OCR confidence and relative size are diagnostic, not proof of readability."}

def paddle(path,duration,det_model,rec_model):
    det_model,rec_model=Path(det_model),Path(rec_model)
    if not det_model.is_dir() or not rec_model.is_dir():
        raise ValueError("Both local PaddleOCR model directories required")
    from paddleocr import PaddleOCR
    ocr=PaddleOCR(text_detection_model_dir=str(det_model.resolve()),
                  text_recognition_model_dir=str(rec_model.resolve()),device="cpu",
                  use_doc_orientation_classify=False,use_doc_unwarping=False,
                  use_textline_orientation=False)
    def infer(frame):
        words=[]
        h,w=frame.shape[:2]
        for r in ocr.predict(frame):
            for text,score,box in zip(r["rec_texts"],r["rec_scores"],r["rec_boxes"]):
                x,y,x2,y2=map(float,box)
                words.append({"text":str(text),"confidence":float(score),
                              "box_normalized":[x/w,y/h,x2/w,y2/h],"height_fraction":(y2-y)/h})
        return {"words":words}
    return {"backend":"paddleocr",**collect(path,duration,infer),
            "note":"Use only preinstalled models in a network-disabled environment; no readability certification."}

def hands(path,duration,model):
    model=Path(model)
    if not model.is_file():
        raise ValueError("Local MediaPipe hand_landmarker.task required")
    import cv2
    import mediapipe as mp
    from mediapipe.tasks import python
    from mediapipe.tasks.python import vision
    options=vision.HandLandmarkerOptions(base_options=python.BaseOptions(model_asset_path=str(model.resolve())),
                    running_mode=vision.RunningMode.IMAGE,num_hands=4)
    with vision.HandLandmarker.create_from_options(options) as detector:
        def infer(frame):
            image=mp.Image(image_format=mp.ImageFormat.SRGB,data=cv2.cvtColor(frame,cv2.COLOR_BGR2RGB))
            result=detector.detect(image)
            return {"hands_detected":len(result.hand_landmarks),
                    "landmark_counts":[len(hand) for hand in result.hand_landmarks]}
        return {"backend":"mediapipe",**collect(path,duration,infer),
                "note":"Detection counts are not finger counts; no anatomy or continuity certification. Painted hands may not be detected."}
