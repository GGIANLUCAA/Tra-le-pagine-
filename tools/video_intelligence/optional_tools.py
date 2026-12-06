"""Small optional wrappers around upstream tools. No deletion, no upload."""
import argparse
import json
import subprocess
import tempfile
from pathlib import Path

def duplicates(directory, distance=5):
    from imagededup.methods import PHash
    directory=Path(directory).resolve(strict=True)
    if not directory.is_dir():
        raise ValueError("Directory required")
    if not 0 <= distance <= 12:
        raise ValueError("distance must be 0..12")
    phasher=PHash()
    encodings=phasher.encode_images(image_dir=str(directory))
    if not encodings:
        raise ValueError("No readable images")
    candidates=phasher.find_duplicates(encoding_map=encodings,max_distance_threshold=distance,scores=True)
    return {"backend":"imagededup/PHash","images_encoded":len(encodings),
            "candidate_matches":candidates,"distance":distance,"delete":False,
            "note":"Candidates only; different works and crops can collide. Preserve originals."}

def speech(path):
    from silero_vad import load_silero_vad, get_speech_timestamps
    import wave
    import numpy as np
    import torch
    with tempfile.TemporaryDirectory() as d:
        wav=Path(d)/"mono.wav"
        subprocess.run(["ffmpeg","-v","error","-nostdin","-i",str(path),"-vn",
                        "-ac","1","-ar","16000","-c:a","pcm_s16le",str(wav)],
                        check=True,timeout=180)
        model=load_silero_vad(onnx=True)
        # FFmpeg already normalized PCM: avoid torchaudio/torchcodec version coupling.
        with wave.open(str(wav),"rb") as f:
            if (f.getnchannels(),f.getsampwidth(),f.getframerate())!=(1,2,16000):
                raise ValueError("Unexpected PCM format")
            samples=torch.from_numpy(np.frombuffer(f.readframes(f.getnframes()),dtype="<i2").astype(np.float32)/32768.0)
        if samples.numel()==0:
            raise ValueError("Empty audio")
        segments=get_speech_timestamps(samples,model,sampling_rate=16000,return_seconds=True)
        duration=len(samples)/16000
        spoken=sum(s["end"]-s["start"] for s in segments)
        return {"backend":"silero-vad","duration_seconds":duration,
                "speech_seconds":round(spoken,3),"speech_fraction":round(spoken/duration,4) if duration else None,
                "segments":segments,"note":"Speech detector, not speaker identity or naturalness. Music can affect results."}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tool",choices=("duplicates","speech"))
    parser.add_argument("source",type=Path)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    source=args.source.resolve(strict=True)
    data=duplicates(source) if args.tool=="duplicates" else speech(source)
    with args.out.open("x",encoding="utf-8") as f:
        json.dump(data,f,ensure_ascii=False,indent=2,allow_nan=False)
    print(args.out)
if __name__=="__main__":
    main()
