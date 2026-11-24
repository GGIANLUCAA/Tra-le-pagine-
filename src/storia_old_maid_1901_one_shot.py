#!/usr/bin/env python3
"""La Storia Rivive / CINEMA (isolated): one genuine film, real DDColor and one
FREE photographic I2I. Never claim Vidu or artistic approval automatically."""
from __future__ import annotations
import hashlib, json, math, os, subprocess, sys, time, wave, zipfile
from pathlib import Path
from urllib.request import Request, urlopen

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
import storia_rivive_real_ai_v60 as dd

OUT=ROOT/"output"/"storia_old_maid_1901_one_shot"
OUT.mkdir(parents=True,exist_ok=True)
SRC=OUT/"OLD_MAID_1901_ORIGINAL.webm"
FILE_URL="https://commons.wikimedia.org/wiki/Special:Redirect/file/The_Old_Maid_Having_Her_Picture_Taken_%281901%29.webm"
SRC_PAGE="https://commons.wikimedia.org/wiki/File:The_Old_Maid_Having_Her_Picture_Taken_(1901).webm"
FILM_PAGE="https://hdl.loc.gov/loc.mbrsmi/ntscrm.02498397"
UA="LaStoriaRiviveCinema/1.0 (https://github.com/GGIANLUCAA/Tra-le-pagine-; archival video research)"
FPS=24
W,H=720,1280
SLOW=1.0
ANCHOR_S=5.0
REVEAL_START=5.0
REVEAL_END=5.04

def hsh(path):
    d=hashlib.sha256()
    with open(path,"rb") as f:
        for c in iter(lambda:f.read(1024*1024),b""):
            d.update(c)
    return d.hexdigest()

def write(name,d):
    (OUT/name).write_text(json.dumps(d,indent=2,ensure_ascii=False)+"\n",encoding="utf8")

def run(cmd,timeout=240):
    p=subprocess.run(cmd,capture_output=True,text=True,timeout=timeout)
    if p.returncode:
        raise RuntimeError("COMMAND_FAILED "+str(cmd[:6])+" "+p.stderr[-650:])
    return p.stdout

def download():
    req=Request(FILE_URL,headers={"User-Agent":UA,"Accept":"video/webm,application/octet-stream,*/*"})
    with urlopen(req,timeout=60) as response,SRC.open("wb") as target:
        while True:
            chunk=response.read(1<<20)
            if not chunk:break
            target.write(chunk)
            if target.tell()>160_000_000:raise RuntimeError("SOURCE_TOO_LARGE")
    assert 120_000_000 < SRC.stat().st_size < 150_000_000,"SOURCE_SIZE_MISMATCH"
    return SRC

def draw_title(bgr,second,title=True):
    if not title:return bgr
    pil=Image.fromarray(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB))
    d=ImageDraw.Draw(pil)
    try:
        ft=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",25)
        sourceft=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",16)
    except OSError:ft=ImageFont.load_default();sourceft=ft
    # Short, international film title without opaque blocks or people occlusion.
    label="THE OLD MAID  ·  1901"
    d.text((31,58),label,font=ft,fill=(233,220,194),
           stroke_width=2,stroke_fill=(8,10,13))
    if second<2.4:
        d.text((32,H-60),"EDWIN S. PORTER  ·  ORIGINAL FILM",font=sourceft,
               fill=(235,230,222),stroke_width=2,stroke_fill=(9,10,12))
    return cv2.cvtColor(np.asarray(pil),cv2.COLOR_RGB2BGR)

def frames_of_original():
    cap=cv2.VideoCapture(str(SRC))
    sfps=float(cap.get(cv2.CAP_PROP_FPS))
    n=int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    assert 12<=sfps<=61 and 70<=n/sfps<=85
    detector=cv2.CascadeClassifier(cv2.data.haarcascades+"haarcascade_frontalface_default.xml")
    candidates=[]
    for t in range(9,59,3):
        cap.set(cv2.CAP_PROP_POS_FRAMES,round(t*sfps))
        ok,f=cap.read()
        if not ok:continue
        g=cv2.cvtColor(f,cv2.COLOR_BGR2GRAY)
        faces=detector.detectMultiScale(g,1.1,5,minSize=(48,48))
        if not len(faces):continue
        for x,y,w,h in faces:
            candidates.append((int(w*h),t,int(x+w//2),int(y+h//2),int(w),int(h)))
    assert candidates,"NO_DETECTABLE_LARGE_FACE"
    score,t,cx,cy,fw,fh=max(candidates)
    assert min(fw,fh)>=80,"FACE_DETAIL_TOO_LOW"
    start=max(0,round((t-5)*sfps))
    cap.set(cv2.CAP_PROP_POS_FRAMES,start)
    raw=[]
    for _ in range(round(16*sfps)):
        ok,f=cap.read()
        if not ok:break
        raw.append(f)
    cap.release()
    assert len(raw)>=15*sfps
    h,w=raw[0].shape[:2]
    cw=round(h*9/16)
    x=max(0,min(w-cw,cx-cw//2))
    images=[]
    for i in range(16*FPS):
        idx=min(len(raw)-1,round(i*sfps/FPS))
        f=raw[idx][:,x:x+cw]
        f=cv2.cvtColor(cv2.cvtColor(f,cv2.COLOR_BGR2GRAY),cv2.COLOR_GRAY2BGR)
        images.append(cv2.resize(f,(W,H),interpolation=cv2.INTER_CUBIC))
    ai_idx=min(len(raw)-1,round(5*sfps))
    write("SOURCE_AND_RIGHTS.json",{"film":"The Old Maid Having Her Picture Taken","year":1901,"author":"Edwin S. Porter","author_death_year":1941,"source_page":SRC_PAGE,"source_archive":FILM_PAGE,"source_sha256":hsh(SRC),"original_sha1":hashlib.sha1(SRC.read_bytes()).hexdigest(),"license":"Commons Public Domain Mark; PD-US-expired; author died 1941; verify Italian coauthor and scan terms; territorial and restoration review pending","source_fps":sfps,"source_frame_index":start+ai_idx,"source_time_s":(start+ai_idx)/sfps,"crop":[x,0,cw,h],"source_native_dimensions":[w,h],"face_bbox_size":[fw,fh],"published":False})
    board=Image.new("RGB",(6*240,450),(13,16,19))
    d=ImageDraw.Draw(board)
    for k,t in enumerate([0,3,4.8,5,5.2,10]):
        frame=images[round(t*FPS)]
        board.paste(Image.fromarray(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)).resize((240,426)),(k*240,24))
        d.text((k*240+6,5),f"ORIGINAL {t:.1f}s",fill="white")
    board.save(OUT/"ORIGINAL_CONTACT.jpg",quality=92)
    return images,16.0

def brightness(frame):
    return cv2.cvtColor(frame,cv2.COLOR_BGR2LAB)[:,:,0]

def colorize(frame,small_ab):
    lab=cv2.cvtColor(frame.astype("float32")/255,cv2.COLOR_BGR2LAB)
    ab=cv2.resize(small_ab,(W,H),interpolation=cv2.INTER_LINEAR)
    lab[:,:,1:]=np.clip(ab*.72,-28,28)
    rgb=cv2.cvtColor(lab.astype("float32"),cv2.COLOR_LAB2BGR)
    return np.clip(rgb*255,0,255).astype("uint8")

def corr(a,b):
    def norm(v):
        x=cv2.cvtColor(cv2.resize(v,(96,160)),cv2.COLOR_BGR2GRAY)
        return cv2.GaussianBlur(x,(5,5),0).astype("float32").ravel()
    return float(np.corrcoef(norm(a),norm(b))[0,1])

def photo_finegrain(base,orig):
    cv2.imwrite(str(OUT/"DDCOLOR_AI_COLOR_BASE.png"),base)
    cv2.imwrite(str(OUT/"ORIGINAL_ANCHOR_1901.png"),orig)
    trial={"provider":"finegrain/finegrain-image-enhancer","paid_credits":0,
           "generated_photo":False,"photo_approved_artistic":False}
    try:
        from gradio_client import Client,handle_file
        prompt=("Faithfully restore this exact 1901 American archival film frame as a natural color photograph. Keep composition, people, their positions, faces, expression, clothing, hands and background exactly aligned with the input. Natural skin texture, plausible period colors, subtle optical detail, no added objects.")
        negative=("changed framing, different person, added people, extra fingers, plastic skin, illustrated, painted, invented objects, modern clothing, distorted eyes")
        c=Client("finegrain/finegrain-image-enhancer",verbose=False)
        result=c.predict(handle_file(str(OUT/"DDCOLOR_AI_COLOR_BASE.png")),prompt,negative,
                         1901,2,1.14,.97,6,112,144,.45,18,"DDIM",api_name="/process")
        p=result[1] if isinstance(result,(tuple,list)) and len(result)>1 else result
        if isinstance(p,dict):p=p.get("path")
        photo=cv2.imread(str(p))
        if photo is None:raise RuntimeError("FREE_I2I_NO_REAL_OUTPUT")
        photo=cv2.resize(photo,(W,H),interpolation=cv2.INTER_CUBIC)
        sc=corr(orig,photo)
        sc_base=corr(base,photo)
        hsv=cv2.cvtColor(photo,cv2.COLOR_BGR2HSV)[:,:,1]
        sat=float(hsv.mean())
        colored=float(np.mean(hsv>=18))
        diff=float(np.mean(cv2.absdiff(base,photo)))
        trial.update({"source_structure_correlation":sc,"base_structure_correlation":sc_base,
                      "mean_saturation":sat,"colored_fraction":colored,
                      "difference_from_base":diff,"generated_photo":True})
        if sc<.92 or sc_base<.94 or sat<15 or colored<.25 or diff<2:
            trial["status"]="PHOTO_TECHNICALLY_REJECTED"
            raise RuntimeError("REAL_PHOTO_FAILED_GEOMETRY_OR_COLOR_GATE")
        cv2.imwrite(str(OUT/"REAL_PHOTOGRAPHIC_I2I_1901.png"),photo)
        trial["status"]="REAL_FREE_I2I_READY_FOR_VISUAL_QA"
        write("PHOTO_QA.json",trial)
        return photo
    except Exception as e:
        trial["error"]=type(e).__name__+": "+str(e)[:260]
        trial.setdefault("status","FREE_I2I_FAILED")
        write("PHOTO_QA.json",trial)
        raise

def synth_sound(seconds):
    sr=32000
    t=np.arange(round(seconds*sr),dtype=np.float32)/sr
    sig=np.zeros_like(t)
    # An original cinematic dark-strings-like underscore, not borrowed recordings.
    for ix,f in enumerate([110.,146.83,164.81,220.]):
        drift=(1+0.0005*np.sin(2*np.pi*0.29*t+ix))
        sig+=.048*np.sin(2*np.pi*f*t*drift+ix*.47)*(0.65+0.3*np.cos(t*(.18+ix*.04)))
        sig+=.009*np.sin(2*np.pi*f*2.005*t+ix*.4)
    for at in (0,2.8,7.8,13.9):
        z=t-at
        mask=(z>=0)&(z<.8)
        sig[mask]+=.062*np.sin(2*np.pi*(68*z[mask]+80*z[mask]**2))*np.exp(-7*z[mask])
    # Percussive accent around the iconic pistol gesture; synthetic sound only.
    for at in ():
        z=t-at
        mask=(z>=0)&(z<.26)
        prng=np.random.default_rng(1901)
        noise=prng.standard_normal(mask.sum()).astype("float32")
        sig[mask]+=.15*noise*np.exp(-28*z[mask])
    fade=np.minimum(1,np.maximum(0,t)/.65)*np.minimum(1,np.maximum(0,(seconds-t)/.9))
    sig=np.tanh(sig*1.2)*fade
    path=OUT/"ORIGINAL_MUSIC_1901.wav"
    with wave.open(str(path),"wb") as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr)
        w.writeframes((np.clip(sig,-1,1)*22000).astype("<i2").tobytes())
    return path

def export(images,photo,session):
    # Every shot is authentic cinema, not a panned image:
    # motion is ORIGINAL archival motion, recolor is AI interpretation.
    n=len(images)
    anchors=sorted(set([0]+list(range(0,n,2*FPS))+[n-1]))
    ab={i:dd.infer_ab(session,images[i]) for i in anchors}
    anchor_i=min(n-1,round(ANCHOR_S*FPS))
    moven=int(n*SLOW)
    insert_at=int(anchor_i*SLOW)
    holdframes=round(1.4*FPS)
    outfile=OUT/"CINEMA_1901_SILENT.mp4"
    writer=subprocess.Popen(["ffmpeg","-nostdin","-y","-v","error",
      "-f","rawvideo","-pix_fmt","bgr24","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
      "-an","-c:v","libx264","-preset","veryfast","-crf","18",
      "-pix_fmt","yuv420p","-movflags","+faststart",str(outfile)],
      stdin=subprocess.PIPE,stderr=subprocess.PIPE)
    if writer.stdin is None:raise RuntimeError("NO_VIDEO_ENCODER")
    color_samples=[]
    contact=[]
    try:
        for vi in range(moven):
            si=min(n-1,int(vi/SLOW))
            frm=images[si]
            lower=max(x for x in anchors if x<=si)
            upper=min(x for x in anchors if x>=si)
            if lower==upper: ab_now=ab[lower]
            else:
                left=dd.warp_ab(frm,images[lower],ab[lower])
                right=dd.warp_ab(frm,images[upper],ab[upper])
                mix=(si-lower)/(upper-lower)
                ab_now=left*(1-mix)+right*mix
            restored=colorize(frm,ab_now)
            sec=vi/FPS
            a=np.clip((sec-REVEAL_START)/(REVEAL_END-REVEAL_START),0,1)
            a=a*a*(3-2*a)
            view=cv2.addWeighted(frm,1-a,restored,a,0)
            # One freeze/reconstruction of THE SAME source moment with short fades.
            if vi==insert_at:
                for k in range(holdframes):
                    wt=min(1,(k+1)/3,(holdframes-k)/3)
                    wt=max(0.,wt);wt=wt*wt*(3-2*wt)
                    still=cv2.addWeighted(restored,1-wt,photo,wt,0)
                    writer.stdin.write(draw_title(still,sec).tobytes())
                contact.append(("GENERATIVE PHOTO",photo.copy()))
            view=draw_title(view,sec)
            if vi in (0,round(2*FPS),round(4*FPS),round(7*FPS),round(10*FPS),moven-1):
                contact.append((f"FILM {sec:.1f}s",view.copy()))
            if vi%72==0:
                color_samples.append({"seconds":round(sec,2),"saturation":round(float(cv2.cvtColor(view,cv2.COLOR_BGR2HSV)[:,:,1].mean()),2)})
            writer.stdin.write(view.tobytes())
    finally:
        writer.stdin.close()
        stderr=writer.stderr.read().decode(errors="ignore")
        if writer.wait()!=0:raise RuntimeError("VIDEO_RENDER_ERROR "+stderr[-700:])
    duration=(moven+holdframes)/FPS
    music=synth_sound(duration)
    final=OUT/"OLD_MAID_1901_REVIEW.mp4"
    run(["ffmpeg","-nostdin","-y","-v","error","-i",str(outfile),"-i",str(music),
         "-map","0:v","-map","1:a","-c:v","copy","-c:a","aac","-b:a","160k",
         "-movflags","+faststart","-shortest",str(final)],120)
    run(["ffmpeg","-nostdin","-v","error","-xerror","-i",str(final),"-f","null","-"],160)
    probe=cv2.VideoCapture(str(final))
    checkfps=float(probe.get(cv2.CAP_PROP_FPS))
    checkn=int(probe.get(cv2.CAP_PROP_FRAME_COUNT))
    probe.release()
    if checkfps<=0 or checkn<300:raise RuntimeError("FINAL_VIDEO_NOT_DECODABLE")
    actual_dur=checkn/checkfps
    metadata=subprocess.run(["ffmpeg","-hide_banner","-i",str(final),
                            "-f","null","-"],capture_output=True,text=True,timeout=140)
    if metadata.returncode or "Video: h264" not in metadata.stderr or "Audio: aac" not in metadata.stderr:
        raise RuntimeError("H264_AAC_CODEC_NOT_CONFIRMED "+metadata.stderr[-300:])
    meta={"format":{"duration":str(actual_dur)}} 
    assert 15<float(meta["format"]["duration"])<28
    assert final.stat().st_size>2_500_000
    cover=photo.copy()
    cv2.imwrite(str(OUT/"COVER_CINEMA_1901_NO_TEXT.jpg"),cover)
    cover=draw_title(cover,0)
    cv2.imwrite(str(OUT/"COVER_CINEMA_1901.jpg"),cover,[cv2.IMWRITE_JPEG_QUALITY,94])
    b=Image.new("RGB",(len(contact)*218,2*400),(13,16,20))
    d=ImageDraw.Draw(b)
    for i,(tag,frame) in enumerate(contact):
        small=Image.fromarray(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)).resize((212,377))
        b.paste(small,(i*218,26))
        d.text((i*218+4,4),tag,fill="white")
    b.save(OUT/"FILM_AND_AI_SCENE_REVIEW.jpg",quality=91)
    return final,{"duration_s":round(float(meta["format"]["duration"]),3),
                  "original_motion_seconds":round(n/FPS,3),
                  "authentic_film_motion":True,"AI_semantic_DDColor_anchored_motion":True,
                  "true_AI_photo_I2I":True,"num_color_anchors":len(anchors),
                  "vidu_clip_generated":False,"vidu_clip_used":False,
                  "original_music":True,"complete_decode_pass":True,
                  "bytes":final.stat().st_size,"sha256":hsh(final),
                  "color_saturation_samples":color_samples,"technical_approved":True,
                  "human_visual_approval":"PENDING","social_published":False,"site_published":False}

def package(final,report):
    write("TECHNICAL_QA.json",report)
    posts={channel:"THE OLD MAID · 1901\\nUn frammento del cinema americano di Edwin S. Porter. Movimento originale, colori e dettagli ricostruiti interpretativamente con IA. Bozza non pubblicabile prima della revisione. Fonte: "+SRC_PAGE+" #LaStoriaRivive #SilentCinema #FilmHistory" for channel in ("FACEBOOK","INSTAGRAM","TIKTOK","YOUTUBE")}
    for channel,content in posts.items():
        (OUT/f"POST_{channel}.txt").write_text(content+"\n",encoding="utf8")
    (OUT/"README_RIGHTS_AND_LIMITATIONS.txt").write_text("SOURCE: "+SRC_PAGE+"\\nEdwin S. Porter, 1901. Commons PDM, rights review pending. AI colors and photograph are interpretive, motion from source. No Vidu or paid API. No publication.",encoding="utf8")
    include=[final,OUT/"COVER_CINEMA_1901.jpg",OUT/"FILM_AND_AI_SCENE_REVIEW.jpg",
             OUT/"SOURCE_AND_RIGHTS.json",OUT/"PHOTO_QA.json",OUT/"TECHNICAL_QA.json",
             OUT/"README_RIGHTS_AND_LIMITATIONS.txt"]+[OUT/f"POST_{p}.txt" for p in posts]
    zp=OUT/"CINEMA_1901_COMPLETE_PACKAGE.zip"
    with zipfile.ZipFile(zp,"w",zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for path in include:z.write(path,path.name)
    with zipfile.ZipFile(zp) as z:
        assert z.testzip() is None
    write("DELIVERY_STATUS.json",{
        "status":"COMPLETE_REAL_MP4_ZIP_ARTISTIC_REVIEW_PENDING",
        "film":"The Old Maid Having Her Picture Taken (1901)","mp4":final.name,
        "package":zp.name,"mp4_sha256":hsh(final),"package_sha256":hsh(zp),
        "bytes_mp4":final.stat().st_size,"bytes_package":zp.stat().st_size,
        "artistic_approval":False,"new_vidu_clip":False,"paid_calls":0,"published":False})

def main():
    try:
        download()
        images,duration=frames_of_original()
        session,model_info=dd.download_model()
        write("NEURAL_COLOR_MODEL.json",model_info)
        ai_anchor=images[min(len(images)-1,round(ANCHOR_S*FPS))]
        photo_base=colorize(ai_anchor,dd.infer_ab(session,ai_anchor))
        photo=photo_finegrain(photo_base,ai_anchor)
        final,report=export(images,photo,session)
        package(final,report)
        print("DONE_REAL_NEW_CINEMA_MASTER",report["sha256"],report["duration_s"],flush=True)
    except Exception as e:
        write("FAILURE.json",{"status":"NOT_DELIVERED","error":type(e).__name__+": "+str(e)[:700],
                              "paid_calls":0,"published":False})
        raise

if __name__=="__main__":
    main()
