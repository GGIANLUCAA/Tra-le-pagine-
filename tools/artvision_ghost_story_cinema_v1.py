"""Single original artwork Cinema, private review. No paid providers."""
import hashlib,json,math,subprocess,wave,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import cv2
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/"tools"))
from artvision_five_new_cinema_v361 import cma,get
from tools.meta_reels_editorial_v3 import check
from tools.meta_reels_worker_v3 import digest
from tools.meta_reels_live_quality_v3 import analyze_media
OUT=ROOT/"output/ghost-story-cinema-v1"
W,H,FPS=720,1280,24
D=32
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(args):return subprocess.run(args,check=True,capture_output=True,timeout=240)
def score(path):
    # Original instrumental motif: no third-party recording, sample or loop.
    sr=44100;t=np.arange(sr*D)/sr;a=np.zeros_like(t);b=np.zeros_like(t)
    def note(midi,start,dur,gain,pan):
        n=min(int(dur*sr),len(t)-int(start*sr));x=np.arange(n)/sr
        f=440*2**((midi-69)/12);env=np.minimum(x/.018,1)*np.exp(-x/1.65)*np.minimum((dur-x)/.3,1)
        sig=(np.sin(2*np.pi*f*x)+.23*np.sin(2*np.pi*f*2*x)+.09*np.sin(2*np.pi*f*3.003*x))*env*gain
        i=int(start*sr);a[i:i+n]+=sig*math.sqrt((1-pan)/2);b[i:i+n]+=sig*math.sqrt((1+pan)/2)
    chords=[(50,57,65,69),(46,53,62,65),(48,55,63,67),(45,52,60,64),(50,57,65,69),(46,53,62,65),(45,52,61,64),(50,57,62,69)]
    for i,ch in enumerate(chords):
        for j,n in enumerate(ch):note(n,4*i+j*.42,3.8-j*.3,.085 if j<2 else .045,(-.35 if j%2 else .35))
    for k,(st,n) in enumerate([(1,74),(3,72),(5,69),(7,65),(9,67),(11,70),(13,69),(15,64),(17,74),(19,77),(21,74),(23,70),(25,73),(27,69),(29,74)]):note(n,st,2.7,.095, .1)
    for lag,gain in [(0.23,.14),(.43,.08)]:
        n=int(sr*lag);a[n:]+=b[:-n]*gain;b[n:]+=a[:-n]*gain
    fade=np.minimum(t/.45,1)*np.minimum((D-t)/2.8,1)
    stereo=np.stack((a*fade,b*fade),axis=1)
    stereo*=.8/max(np.max(np.abs(stereo)),.01)
    with wave.open(str(path),"wb") as w:w.setparams((2,2,sr,0,"NONE","not compressed"));w.writeframes((stereo*32767).astype("<i2").tobytes())
def main():
    from scripts.artvision_new_work_guard_v3 import require
    require(ROOT,"walter-macewen-the-ghost-story","The Ghost Story","Walter MacEwen")
    OUT.mkdir(parents=True,exist_ok=False)
    m=cma("1923.416")
    assert m["title"].casefold()=="the ghost story" and "macewen" in m["artist"].casefold() and "CC0" in m["rights"]
    original=OUT/"ORIGINAL.jpg";original.write_bytes(get(m["image_url"]))
    im=Image.open(original).convert("RGB");assert min(im.size)>=1000
    m.update(sha256=sha(original),size=im.size)
    (OUT/"SOURCE.json").write_text(json.dumps(m,indent=2))
    benchmark=json.loads((ROOT/"research/visionevideo-apify-historical-evidence-20261127.json").read_text())
    choices={"opening":("Start on the child and storyteller's extended hand","Immediate visual question before any opening title"),"subject":("Show the actual domestic ghost story without invented ghosts","The museum describes a group listening to a frightening tale"),"progression":("Child, storyteller, listeners, then the whole composition","Resolve the mystery through visible gestures"),"camera":("Gentle reframing of the genuine painting only","Preserve original proportions and painted figures"),"rhythm":("Short first detail, then longer suspenseful camera movements","Rhythm follows the attention of the painted audience"),"voice":("No narrator in this Cinema version","Music and painting carry the story"),"music":("Original minor-key instrumental motif with soft resolution","Avoid the quarantined recording catalog"),"text":("Minimal Italian opening question and final artwork identification","Readable mobile typography without fabricated story"),"subtitles":("No spoken words, no spoken subtitles required","Cinema has no narration"),"cover":("Child and storyteller detail with readable title","The central visual relationship provides a specific hook"),"caption":("Identify actual painting and museum with a question","Factual concise description rather than generic promotional copy"),"hashtags":("Five relevant artwork and art-history hashtags","Specific topic labeling, not a promise of reach"),"ending":("Full original composition with title and artist","Return to the authentic whole painting and resolve curiosity")}
    plan=dict(schema=1,stage="plan",format="cinema",work_id="walter-macewen-the-ghost-story",version="v1",benchmark_digest=digest(benchmark),benchmark_claim="HISTORICAL_HYPOTHESIS_ONLY",audience="People interested in mysteries, human reactions and historic painting",promise="Discover why the child and women are listening so intently",payoff="Reveal the whole room and identify the original ghost story painting",subject_choice="Unusual domestic suspense, recognizable emotions and a verified open access source",alternatives=[dict(work="The Sea of Ice by Caspar David Friedrich",why_not="Already has historic video claims; less suitable for this exact human-reaction experiment")],benchmark_application="Prioritize a distinctive opening and compare reactions rather than relying on a popular track",benchmark_limit="Historical cumulative plays cannot guarantee performance or determine this film duration",dimensions={k:dict(choice=a,reason=b,status="not_applicable" if k in ("voice","subtitles") else "planned") for k,(a,b) in choices.items()},asset_class="planned")
    verdict=check(plan,benchmark);assert verdict["decision"]=="REVIEW_DOCUMENTED",verdict
    (OUT/"EDITORIAL_PLAN.json").write_text(json.dumps(plan,indent=2))
    rgb=np.array(im);ih,iw=rgb.shape[:2];src=cv2.cvtColor(rgb,cv2.COLOR_RGB2BGR)
    # Coordinates are normalized to the whole artwork. Last shot contains the entire work.
    shots=[(4,(.55,.47,.70),(.55,.48,.60)),(6,(.43,.46,.78),(.48,.48,.72)),(6,(.70,.47,.72),(.76,.49,.79)),(6,(.29,.50,.84),(.41,.49,1.10)),(5,(.52,.47,1.10),(.50,.50,2.92)),(5,(.50,.50,2.92),(.50,.50,2.92))]
    assert sum(x[0] for x in shots)==D
    font="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    bold="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    def label(frame,lines,y):
        img=Image.fromarray(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB));draw=ImageDraw.Draw(img)
        for txt,size,isbold in lines:
            f=ImageFont.truetype(bold if isbold else font,size);box=draw.textbbox((0,0),txt,font=f);x=(W-(box[2]-box[0]))//2
            draw.text((x,y),txt,font=f,fill=(245,235,219),stroke_width=2,stroke_fill=(25,22,20));y+=size+12
        return cv2.cvtColor(np.array(img),cv2.COLOR_RGB2BGR)
    silent=OUT/"silent.mp4"
    proc=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-preset","veryfast","-crf","18","-pix_fmt","yuv420p",str(silent)],stdin=subprocess.PIPE)
    n=0
    for dur,a,b in shots:
        for i in range(dur*FPS):
            u=i/max(1,dur*FPS-1);u=u*u*(3-2*u);cx,cy,z=[x+(y-x)*u for x,y in zip(a,b)]
            scale=H/(ih*z)
            frame=cv2.warpAffine(src,np.array([[scale,0,W/2-iw*cx*scale],[0,scale,H/2-ih*cy*scale]],np.float32),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=(22,19,17))
            t=n/FPS
            if t<3.2:frame=label(frame,[("CHE COSA HA SENTITO?",36,True)],1020)
            if t>=27:frame=label(frame,[("THE GHOST STORY",44,True),("Walter MacEwen · 1887",30,False)],930)
            if n==0:cv2.imwrite(str(OUT/"COVER_720.jpg"),label(frame,[("THE GHOST STORY",42,True),("Walter MacEwen",26,False)],875))
            proc.stdin.write(frame.tobytes());n+=1
    proc.stdin.close();assert proc.wait()==0
    wav=OUT/"ORIGINAL_SCORE.wav";score(wav)
    video=OUT/"THE_GHOST_STORY_CINEMA_V1.mp4"
    run(["ffmpeg","-v","error","-y","-i",str(silent),"-i",str(wav),"-af","loudnorm=I=-16:TP=-1.8:LRA=8","-map","0:v","-map","1:a","-c:v","copy","-c:a","aac","-b:a","192k","-movflags","+faststart","-t",str(D),str(video)])
    silent.unlink()
    qa=analyze_media(video)
    assert qa["full_decode"] and qa["audio_present"] and abs(qa["duration"]-D)<.2 and qa["peak"]<=-1.0,qa
    cover=Image.open(OUT/"COVER_720.jpg").resize((1080,1920),Image.Resampling.LANCZOS);cover.save(OUT/"COVER.jpg",quality=95)
    caption="Che cosa può spaventare una stanza piena di persone senza mostrare nemmeno un fantasma? Nel 1887 Walter MacEwen dipinge una donna che racconta una storia inquietante, mentre una bambina stringe la sua bambola. The Ghost Story — Cleveland Museum of Art, 1923.416 (Open Access). Regia ArtVision, musica strumentale originale. #VisioneVideo #WalterMacEwen #TheGhostStory #StoriaDellArte #Pittura"
    (OUT/"FACEBOOK.txt").write_text(caption)
    (OUT/"QA.json").write_text(json.dumps(dict(technical=qa,sha256=sha(video),cover_sha256=sha(OUT/"COVER.jpg"),music_sha256=sha(wav),status="TECH_PASS_ARTISTIC_LISTENING_AND_PLATFORM_CLEARANCE_PENDING",published=False,score="Original procedural composition and recording, no third-party samples"),indent=2))
    print("GHOST_STORY_RENDER_OK",json.dumps(dict(qa=qa,sha256=sha(video),bytes=video.stat().st_size)),flush=True)
if __name__=="__main__":main()
