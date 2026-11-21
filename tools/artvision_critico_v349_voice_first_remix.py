#!/usr/bin/env python3
"""ArtVision V349 voice-first audio-only correction. No new TTS and no new art render.
Use ONLY once a genuine separately hashed owner ElevenLabs voice and licensed score
already exist; write a distinct output, leaving all earlier masters immutable.
"""
import argparse,hashlib,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--video',type=Path,required=True)
p.add_argument('--voice',type=Path,required=True)
p.add_argument('--music',type=Path,required=True)
p.add_argument('--output',type=Path,required=True)
p.add_argument('--duration',type=float,required=True)
p.add_argument('--gain',type=float,default=.26)
args=p.parse_args()
assert 0<args.gain<=.27 and args.duration>10
assert args.output!=args.video
assert all(q.is_file() for q in (args.video,args.voice,args.music))
args.output.parent.mkdir(parents=True,exist_ok=True)
def run(cmd):
 r=subprocess.run(cmd,capture_output=True,text=True,timeout=1200)
 if r.returncode:raise RuntimeError(r.stderr[-2500:])
 return r.stdout
audio=args.output.with_suffix('.temp_audio.m4a')
d=args.duration
af=f"[0:a]adelay=300|300,loudnorm=I=-16:TP=-1.5:LRA=8[v];[1:a]atrim=duration={d},asetpts=PTS-STARTPTS,volume={args.gain},afade=t=in:st=0:d=1.0,afade=t=out:st={max(0,d-3.2)}:d=3.2[m];[m][v]amix=inputs=2:duration=first:dropout_transition=0,alimiter=limit=.94[a]"
try:
 run(['ffmpeg','-hide_banner','-v','error','-y','-i',str(args.voice),'-stream_loop','-1','-i',str(args.music),'-filter_complex',af,'-map','[a]','-c:a','aac','-b:a','160k','-t',str(d),str(audio)])
 run(['ffmpeg','-hide_banner','-v','error','-y','-i',str(args.video),'-i',str(audio),'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','copy','-movflags','+faststart',str(args.output)])
 run(['ffmpeg','-v','error','-xerror','-i',str(args.output),'-f','null','-'])
 prob=json.loads(run(['ffprobe','-v','error','-show_entries','format=duration,size:stream=codec_name,width,height','-of','json',str(args.output)]))
 assert abs(float(prob['format']['duration'])-d)<.3
 assert any(s.get('codec_name')=='aac' for s in prob['streams'])
 assert any(s.get('codec_name') in ('h264','hevc') for s in prob['streams'])
 report={'status':'TECH_QA_PASS','output':str(args.output),'bytes':args.output.stat().st_size,
 'sha256':hashlib.sha256(args.output.read_bytes()).hexdigest(),
 'voice_sha256':hashlib.sha256(args.voice.read_bytes()).hexdigest(),
 'music_sha256':hashlib.sha256(args.music.read_bytes()).hexdigest(),
 'music_gain':args.gain,'voice_target_lufs':-16,'no_tts_posts':True,
 'full_decode_pass':True,'owner_review_pending':True,'published':False}
 print(json.dumps(report,ensure_ascii=False))
finally:
 audio.unlink(missing_ok=True)
