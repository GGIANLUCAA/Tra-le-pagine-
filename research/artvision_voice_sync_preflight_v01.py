#!/usr/bin/env python3
"""Read-only timing and sampled waveform preflight for existing Critico focus capture.
Never approves voice quality, identifies speakers, or verifies visual semantics.
"""
import argparse, hashlib, json, math, subprocess, tempfile, wave
from pathlib import Path
import numpy as np
RATE=8000

def digest(p):
    h=hashlib.sha256()
    with Path(p).open("rb") as f:
        for chunk in iter(lambda:f.read(1048576),b""):h.update(chunk)
    return h.hexdigest()
def run(cmd):
    return subprocess.check_output(cmd,stderr=subprocess.PIPE,timeout=120)
def decode(p):
    b=run(["ffmpeg","-v","error","-nostdin","-i",str(p),"-map","0:a:0","-ac","1","-ar",str(RATE),"-f","f32le","-"])
    return np.frombuffer(b,dtype="<f4").astype(np.float64)
def match(ref,actual,t,offset):
    n=2*RATE; start=round(t*RATE)
    x=ref[start:start+n].copy()
    if len(x)!=n:return {"source_s":t,"status":"INSUFFICIENT_SIGNAL"}
    x-=x.mean(); energy=np.linalg.norm(x)
    if energy<.005*np.sqrt(n):return {"source_s":t,"status":"INSUFFICIENT_SIGNAL"}
    lo=max(0,round((t+offset-1)*RATE));hi=min(len(actual),round((t+offset+1)*RATE)+n)
    y=actual[lo:hi]
    if len(y)<n:return {"source_s":t,"status":"NO_MIX_WINDOW"}
    size=1<<(len(y)+n-2).bit_length()
    corr=np.fft.irfft(np.fft.rfft(y,size)*np.conj(np.fft.rfft(x,size)),size)[:len(y)-n+1]
    s=np.r_[0,np.cumsum(y)];sq=np.r_[0,np.cumsum(y*y)]
    var=np.maximum(sq[n:]-sq[:-n]-(s[n:]-s[:-n])**2/n,1e-12)
    scores=corr/(energy*np.sqrt(var));i=int(np.argmax(scores));score=float(scores[i]);lag=(lo+i-start)/RATE
    return {"source_s":round(t,3),"measured_offset_s":round(lag,4),"offset_error_s":round(lag-offset,4),"correlation":round(score,4),"status":"MATCH_NEAR_EXPECTED" if score>=.6 and abs(lag-offset)<=.15 else "REVIEW_ALIGNMENT"}
def inspect(video,wav,expected_video_sha,expected_wav_sha,declared_duration,offset):
    try:
        if digest(video)!=expected_video_sha or digest(wav)!=expected_wav_sha:raise ValueError("Asset hash mismatch")
        info=json.loads(run(["ffprobe","-v","error","-show_entries","stream=codec_type,start_time,duration:format=duration","-of","json",str(video)]))
        streams=info["streams"];v=next(s for s in streams if s["codec_type"]=="video");a=next(s for s in streams if s["codec_type"]=="audio")
        vd=float(v["duration"]);ad=float(a["duration"]);vs=float(v["start_time"]);ast=float(a["start_time"])
        with wave.open(str(wav),"rb") as f:wd=f.getnframes()/f.getframerate()
        if not all(math.isfinite(x) for x in (vd,ad,vs,ast,wd,declared_duration,offset)) or min(vd,ad,wd,declared_duration)<=0 or offset<0 or max(vd,ad,wd)>600:raise ValueError("Invalid or unbounded timing")
        alerts=[]
        if abs(vd-declared_duration)>.15:alerts.append("DECLARED_VIDEO_DURATION_MISMATCH")
        if abs(vs)>.05 or abs(ast)>.05:alerts.append("NONZERO_STREAM_START_REVIEW")
        if min(vs+vd,ast+ad)<offset+wd-.15:alerts.append("VOICE_EXCEEDS_STREAM_END")
        ref=decode(wav);mix=decode(video)
        if not len(ref) or not len(mix) or not np.isfinite(ref).all() or not np.isfinite(mix).all():raise ValueError("Invalid decoded audio")
        samples=[match(ref,mix,max(0,min(wd-2,wd*frac)),offset-ast) for frac in (.03,.25,.5,.75,.96)]
        if any(s["status"]!="MATCH_NEAR_EXPECTED" for s in samples):alerts.append("VOICE_ALIGNMENT_REVIEW")
        return {"video_sha256":expected_video_sha,"wav_sha256":expected_wav_sha,"declared_duration_s":declared_duration,"video_duration_s":vd,"audio_duration_s":ad,"voice_duration_s":wd,"expected_voice_offset_s":offset,"samples":samples,"alerts":alerts,"status":"MEASURED_REVIEW_REQUIRED","semantic_compliance_verified":False,"artistic_approval":False,"publication_authorized":False,"scope":"Sampled waveform similarity, not full listening, ASR accuracy, visual subject or rights review. Offsets relative to decoded audio start."}
    except (OSError,ValueError,KeyError,StopIteration,TypeError,wave.Error,subprocess.SubprocessError) as e:
        return {"status":"BLOCKED_MEASUREMENT","error":type(e).__name__+": "+str(e)[:160],"semantic_compliance_verified":False,"artistic_approval":False,"publication_authorized":False}

def self_test():
    rows=[]
    with tempfile.TemporaryDirectory() as d:
        d=Path(d);rng=np.random.default_rng(42)
        # Unique synthetic signal, not generated speech or licensed music.
        signal=rng.uniform(-.45,.45,RATE*8)
        def write(p,x):
            with wave.open(str(p),"wb") as f:
                f.setnchannels(1);f.setsampwidth(2);f.setframerate(RATE);f.writeframes((x*32767).astype("<i2").tobytes())
        ref=d/"ref.wav";write(ref,signal)
        def build(name,shift,length,replace=False):
            wav=d/(name+".wav");out=d/(name+".mp4")
            s=np.zeros(round(length*RATE));a=round(shift*RATE);n=max(0,min(len(signal),len(s)-a))
            if n:s[a:a+n]=(rng.uniform(-.45,.45,n) if replace else signal[:n])
            write(wav,s)
            subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i","color=c=gray:s=90x160:r=8","-i",str(wav),"-t",str(length),"-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac","-b:a","48k","-threads","1",str(out)],check=True,timeout=45)
            return out
        good=build("good",1,10);shifted=build("shifted",1.5,10);short=build("short",1,6);wrong=build("wrong",1,10,True)
        fixtures=[("matching",good,10,1,set()),("declared_duration_wrong",good,12,1,{"DECLARED_VIDEO_DURATION_MISMATCH"}),("voice_shifted",shifted,10,1,{"VOICE_ALIGNMENT_REVIEW"}),("voice_truncated",short,6,1,{"VOICE_EXCEEDS_STREAM_END","VOICE_ALIGNMENT_REVIEW"}),("wrong_signal",wrong,10,1,{"VOICE_ALIGNMENT_REVIEW"})]
        for name,p,declared,off,expected in fixtures:
            r=inspect(p,ref,digest(p),digest(ref),declared,off)
            assert r["status"]=="MEASURED_REVIEW_REQUIRED" and set(r["alerts"])==expected,(name,r)
            assert r["publication_authorized"] is False
            rows.append({"fixture":name,"alerts":r["alerts"],"sample_count":len(r["samples"])})
        bad=inspect(good,ref,"0"*64,digest(ref),10,1)
        assert bad["status"]=="BLOCKED_MEASUREMENT",bad
        rows.append({"fixture":"wrong_hash","status":bad["status"]})
    return {"passed":len(rows),"total":6,"fixtures":rows,"test_only":True,"publication_authorized":False}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--self-test",action="store_true");p.add_argument("--video",type=Path);p.add_argument("--wav",type=Path);p.add_argument("--video-sha");p.add_argument("--wav-sha");p.add_argument("--duration",type=float);p.add_argument("--offset",type=float);p.add_argument("--output",type=Path)
    a=p.parse_args()
    if a.self_test:r=self_test()
    else:
        if any(x is None for x in (a.video,a.wav,a.video_sha,a.wav_sha,a.duration,a.offset)):p.error("Exact assets, hashes, declared duration and offset required")
        r=inspect(a.video,a.wav,a.video_sha,a.wav_sha,a.duration,a.offset)
    if a.output:a.output.write_text(json.dumps(r,indent=2)+"\n")
    print(("VOICE_SYNC_TESTS " if a.self_test else "VOICE_SYNC_PROBE ")+json.dumps(r),flush=True)
    return 2 if r.get("status")=="BLOCKED_MEASUREMENT" else 0
if __name__=="__main__":raise SystemExit(main())
