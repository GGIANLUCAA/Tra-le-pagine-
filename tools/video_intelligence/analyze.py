"""Read-only local video diagnostics. No network, publication or aesthetic PASS."""
import argparse
import hashlib
import json
import math
import statistics
import subprocess
from pathlib import Path

def command(*args):
    return subprocess.check_output(args, text=True, timeout=180)

def probe(path):
    data = json.loads(command("ffprobe", "-v", "error", "-show_format",
                              "-show_streams", "-of", "json", str(path)))
    video = next((s for s in data["streams"] if s["codec_type"] == "video"), None)
    if video is None:
        raise ValueError("No video stream")
    duration = float(data["format"]["duration"])
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("Invalid duration")
    return {"duration_seconds": duration, "width": video["width"],
            "height": video["height"], "codec": video["codec_name"],
            "audio_present": any(s["codec_type"] == "audio" for s in data["streams"])}

def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def scenes(path):
    from scenedetect import detect, ContentDetector
    pairs = detect(str(path), ContentDetector(threshold=32.0), start_in_scene=True, show_progress=False)
    if not pairs:
        raise ValueError("No scene intervals returned")
    spans = [{"start": round(a.get_seconds(), 3), "end": round(b.get_seconds(), 3)} for a,b in pairs]
    cuts = [s["start"] for s in spans[1:]]
    return {"intervals": spans, "cut_count": len(cuts), "cuts_first_7s": sum(t <= 7 for t in cuts),
            "median_shot_seconds": round(statistics.median(s["end"]-s["start"] for s in spans), 3)}

def frames(path, duration):
    import cv2
    import numpy as np
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise ValueError("Cannot decode video")
    rows = []
    previous = None
    try:
        # Fixed editorial inspection points, not a continuity/anatomy detector.
        times = sorted({t for t in [0,1,3,5,7,max(0,duration-1)] if t < duration})
        for t in times:
            cap.set(cv2.CAP_PROP_POS_MSEC, t*1000)
            ok, frame = cap.read()
            if not ok:
                rows.append({"requested_seconds": t, "status": "DECODE_FAILED"})
                previous = None
                continue
            gray = cv2.cvtColor(cv2.resize(frame,(160,160)),cv2.COLOR_BGR2GRAY)
            diff = None if previous is None else round(float(np.mean(cv2.absdiff(gray,previous))),3)
            rows.append({"requested_seconds": t,"status":"MEASURED",
                         "brightness":round(float(gray.mean()),3),
                         "edge_variance":round(float(cv2.Laplacian(gray,cv2.CV_64F).var()),3),
                         "difference_from_previous_sample":diff})
            previous=gray
    finally:
        cap.release()
    if not any(r["status"]=="MEASURED" for r in rows):
        raise ValueError("All frame samples failed")
    return {"samples":rows,"complete":all(r["status"]=="MEASURED" for r in rows),
            "note":"Sampled differences are not optical flow or aesthetic quality."}

def audio(path):
    import librosa
    import numpy as np
    signal, sr = librosa.load(str(path), sr=16000, mono=True)
    if signal.size == 0:
        raise ValueError("No decoded audio")
    rms=float(np.sqrt(np.mean(signal**2)))
    onsets=librosa.onset.onset_detect(y=signal,sr=sr,units="time")
    return {"rms_linear":round(rms,6),"peak_linear":round(float(np.max(np.abs(signal))),6),
            "onsets_seconds":[round(float(t),3) for t in onsets],
            "note":"Onsets are not guaranteed beats; music/voice rights not assessed."}

def transcript(path, model_dir):
    from faster_whisper import WhisperModel
    if not model_dir.is_dir():
        raise ValueError("Local model directory required; no downloads")
    model=WhisperModel(str(model_dir.resolve()),device="cpu",compute_type="int8",local_files_only=True)
    segments, info=model.transcribe(str(path),vad_filter=True)
    return {"language":info.language,"segments":[{"start":s.start,"end":s.end,"text":s.text} for s in segments]}

def stage(fn,*args):
    try:
        data=fn(*args)
        return {"status":"PARTIAL" if data.get("complete") is False else "MEASURED","data":data}
    except Exception as exc:
        return {"status":"UNAVAILABLE","error":type(exc).__name__+": "+str(exc)[:300]}

def analyze(path, model_dir=None, include_audio=False):
    path=Path(path).resolve(strict=True)
    if not path.is_file():
        raise ValueError("Regular local file required")
    meta=probe(path)
    report={"schema":"video-intelligence-v1","source_sha256":sha256(path),
            "metadata":meta,"scenes":stage(scenes,path),"frames":stage(frames,path,meta["duration_seconds"]),
            "audio":stage(audio,path) if include_audio and meta["audio_present"] else {"status":"NOT_REQUESTED" if meta["audio_present"] else "NO_AUDIO"},
            "transcript":stage(transcript,path,Path(model_dir)) if model_dir and meta["audio_present"] else {"status":"NOT_REQUESTED" if meta["audio_present"] else "NO_AUDIO"},
            "editorial_review":"REQUIRED","virality_prediction":"NOT_ASSESSED","publication_approved":False}
    return report

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video",type=Path)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--audio",action="store_true")
    parser.add_argument("--whisper-model",type=Path)
    parser.add_argument("--ocr",choices=("tesseract","paddle"))
    parser.add_argument("--ocr-language",default="eng")
    parser.add_argument("--paddle-det",type=Path)
    parser.add_argument("--paddle-rec",type=Path)
    parser.add_argument("--hand-model",type=Path)
    parser.add_argument("--vad",action="store_true")
    args=parser.parse_args()
    if args.out.resolve()==args.video.resolve():
        parser.error("Output must not overwrite input")
    report=analyze(args.video,args.whisper_model,args.audio)
    import advanced
    duration=report["metadata"]["duration_seconds"]
    report["ocr"]={"status":"NOT_REQUESTED"}
    report["hands"]={"status":"NOT_REQUESTED"}
    if args.ocr=="tesseract":
        report["ocr"]=stage(advanced.tesseract,args.video,duration,args.ocr_language)
    elif args.ocr=="paddle":
        if args.paddle_det and args.paddle_rec:
            report["ocr"]=stage(advanced.paddle,args.video,duration,args.paddle_det,args.paddle_rec)
        else:
            report["ocr"]={"status":"UNAVAILABLE","error":"Both local model directories required"}
    if args.hand_model:
        report["hands"]=stage(advanced.hands,args.video,duration,args.hand_model)
    if args.vad:
        from optional_tools import speech
        report["vad"]=stage(speech,args.video) if report["metadata"]["audio_present"] else {"status":"NO_AUDIO"}
    with args.out.open("x",encoding="utf-8") as f:
        json.dump(report,f,ensure_ascii=False,indent=2,allow_nan=False)
    print(args.out)
if __name__=="__main__":
    main()
