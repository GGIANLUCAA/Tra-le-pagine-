#!/usr/bin/env python3
"""ArtVision 19 artisti - prima monografia cinematografica con opere autentiche.
No generated art, no AI faces, no fabricated painting animations, no automatic publication.
"""
from __future__ import annotations
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import zipfile

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config" / "artvision_monograph_ciurlionis_20261122.json"
OUT = ROOT / "output" / "artvision-monograph-ciurlionis"
OUT.mkdir(parents=True, exist_ok=True)
WIDTH, HEIGHT, FPS = 1080, 1920, 24
HEAD = {"User-Agent": "ArtVision/1.0 (owner editorial art film; GitHub GGIANLUCAA/Tra-le-pagine-)"}

def check_call(args, timeout=900):
    return subprocess.run(args, check=True, timeout=timeout, text=True, capture_output=True)

def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024*1024), b""):
            h.update(chunk)
    return h.hexdigest()

def fetch(url, dest, maximum=30_000_000):
    last = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers=HEAD), timeout=65) as r:
                if r.status != 200: raise RuntimeError(f"HTTP {r.status}")
                b=r.read(maximum+1)
                if not 20_000 <= len(b) <= maximum:
                    raise ValueError(f"Invalid bytes {len(b)}")
            dest.write_bytes(b)
            return
        except Exception as e:
            last=e
            time.sleep(2+attempt*5)
    raise RuntimeError(f"Cannot legally fetch/verify source {url}: {last}")

def wikimedia_url(filename):
    f=filename.replace(" ","_")
    d=hashlib.md5(f.encode("utf-8")).hexdigest()
    return "https://upload.wikimedia.org/wikipedia/commons/"+d[0]+"/"+d[:2]+"/"+urllib.parse.quote(f, safe="()/.,-_")

def page_url(filename):
    return "https://commons.wikimedia.org/wiki/File:"+urllib.parse.quote(filename.replace(" ","_"), safe="()/.,-_")

def font(size, bold=False):
    path=("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold
           else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    return ImageFont.truetype(path,size)

def clean(s):
    return s.replace("Č","C").replace("č","c")  # only fallback for standard TTF

def load_artwork(entry, i):
    fn=entry["filename"]
    src=OUT / ("asset_%02d.jpg" % i)
    url=wikimedia_url(fn)
    page=page_url(fn)
    # The exact Commons file page, NOT the author's copyright status alone, must be PDM.
    # If the metadata page cannot be fetched, abort instead of guessing license status.
    check=OUT / ("asset_%02d_rights.html" % i)
    try:
        fetch(page,check,maximum=5_000_000)
        rights=check.read_text("utf8",errors="ignore").lower()
        if "public domain" not in rights and "cc-pd-mark" not in rights:
            raise ValueError(f"No public-domain statement on {page}")
    except Exception as exc:
        # API / site occasionally 429s; the production report flags it, and export is blocked.
        raise RuntimeError(f"Rights page not verified for {fn}: {exc}") from exc
    route = "wikimedia-original"
    try:
        fetch(url,src)
    except Exception as primary_error:
        # Commons CDNs can respond with 429 to shared GitHub runner IPs.
        # A public image proxy recodes the same documented Commons file;
        # mark the derivative explicitly and forbid claiming original SHA proof.
        proxy = "https://images.weserv.nl/?url=" + urllib.parse.quote(url,safe="")
        try:
            fetch(proxy,src)
            route = "public-proxy-derivative-original-file-sha-not-proven"
        except Exception as mirror_error:
            raise RuntimeError(f"Both original and secondary image route failed: {primary_error} / {mirror_error}")
    with Image.open(src) as im:
        im.verify()
    with Image.open(src) as im:
        w,h=im.size
        if min(w,h)<560:
            raise ValueError(f"Insufficient artwork pixel resolution for social master: {fn}: {w}x{h}")
    expected=entry.get("expected_sha1")
    raw_sha1=hashlib.sha1(src.read_bytes()).hexdigest()
    if route == "wikimedia-original" and expected and raw_sha1.lower()!=expected.lower():
        raise ValueError(f"Source mismatch on Wikimedia original {fn}, sha1 changed")
    return src,{"title":entry["title"],"source_file":fn,"source_page":page,"binary_url":url,
                "binary_route":route,"original_sha1_matched":bool(expected and raw_sha1.lower()==expected.lower()),
                "sha256":sha(src),"sha1":raw_sha1,"bytes":src.stat().st_size,
                "width":w,"height":h,"license":"Commons public-domain status checked on individual file page",
                "duration_s":entry["seconds"]}

def art_frame(img_file, heading, subtitle, portrait=False):
    image=Image.open(img_file).convert("RGB")
    background=ImageOps.fit(image, (WIDTH,HEIGHT),method=Image.Resampling.BICUBIC)
    background=background.filter(ImageFilter.GaussianBlur(67))
    background=Image.blend(background, Image.new("RGB",(WIDTH,HEIGHT),(10,13,21)), 0.55)
    d=ImageDraw.Draw(background)
    # Keep the entire original artwork visible; never pretend it is a reconstructed scene.
    aw,ah=image.size
    boxw,boxh=1000,1490 if portrait else 1310
    scale=min(boxw/aw,boxh/ah)
    nw,nh=round(aw*scale),round(ah*scale)
    image=image.resize((nw,nh),Image.Resampling.LANCZOS)
    x=(WIDTH-nw)//2
    y=(HEIGHT-nh)//2-60
    y=max(210,y)
    y=min(y,HEIGHT-300-nh)
    if y<150: y=150
    # natural frame in a dark museum editorial backdrop, no invented gallery.
    d.rounded_rectangle((x-12,y-12,x+nw+12,y+nh+12),radius=4,fill=(5,7,10))
    background.paste(image,(x,y))
    d=ImageDraw.Draw(background)
    d.text((54,92),"ARTVISION  /  ARTIST STORIES",font=font(24),fill=(213,194,145))
    d.text((54,HEIGHT-256),clean(heading.upper()),font=font(37,True),fill=(247,238,218),
           stroke_width=1,stroke_fill=(0,0,0))
    d.text((55,HEIGHT-202),clean(subtitle),font=font(26),fill=(206,208,208))
    d.line((55,HEIGHT-155,WIDTH-55,HEIGHT-155),fill=(182,147,91),width=2)
    return background

def scenes(config, artifacts):
    results=[]
    for i,(entry,asset) in enumerate(zip(config["sources"],artifacts)):
        p=OUT/("panel_%02d.png" % i)
        art_frame(asset[0], entry["title"],config["artist"],portrait=(i==0)).save(p,optimize=True)
        results.append((p,entry["seconds"]))
    # For a meaningful ending, return to the whole masterpiece, instead of cutting to black.
    closing=OUT/"panel_ending.png"
    art_frame(artifacts[1][0], config["artist"], "The painter who heard the universe").save(closing,optimize=True)
    results.append((closing,config["ending_seconds"]))
    return results

def video_scene(panel,seconds,index):
    out=OUT/("clip_%02d.mp4" % index)
    # Variation is subtle and image-preserving, not movements inside the painting.
    direction=1 if index%2==0 else -1
    z=f"min(1+on*0.000060,1.025)" if direction==1 else "max(1.025-on*0.000060,1)"
    expression=f"zoompan=z='{z}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s={WIDTH}x{HEIGHT}:fps={FPS},format=yuv420p"
    check_call(["ffmpeg","-hide_banner","-loglevel","error","-y","-loop","1",
        "-framerate",str(FPS),"-i",str(panel),"-vf",expression,
        "-frames:v",str(round(FPS*seconds)),"-c:v","libx264","-preset","veryfast",
        "-crf","19","-pix_fmt","yuv420p","-movflags","+faststart",str(out)],timeout=600)
    return out

def select_soundtrack(seconds):
    sys.path.insert(0,str(ROOT/"src"))
    from artvision_music_selector_v330 import select_music,acquire_recording,load_catalog
    music=select_music(title="The Universe in Music",artist="M. K. Ciurlionis",
       moods=["dreamlike","mystical","tender"],pinned_track_id="dreams_become_real",
       duration=seconds,catalog=load_catalog())
    path, proof=acquire_recording(music["selected"],OUT/"music")
    if proof.get("license")!="CC BY 4.0" or proof.get("sha256")!=sha(path):
        raise ValueError("Music license or SHA cannot be verified")
    return path,proof

def render(config,panels):
    clips=[video_scene(panel,secs,i) for i,(panel,secs) in enumerate(panels)]
    concat=OUT/"clips.txt"
    concat.write_text("".join("file '"+p.as_posix()+"'\n" for p in clips),encoding="utf8")
    joined=OUT/"rough_video.mp4"
    check_call(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","concat","-safe","0",
               "-i",str(concat),"-c","copy",str(joined)])
    seconds=sum(t for _,t in panels)
    soundtrack,proof=select_soundtrack(seconds)
    video=OUT/"ARTVISION_CIURLIONIS_MONOGRAPH_SOCIAL_V1.mp4"
    check_call(["ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(joined),
       "-i",str(soundtrack),"-filter_complex",
       f"[1:a]atrim=duration={seconds},asetpts=PTS-STARTPTS,afade=t=in:st=0:d=1.4,"
       f"afade=t=out:st={seconds-2.6}:d=2.6,loudnorm=I=-18:TP=-1.5:LRA=9[a]",
       "-map","0:v:0","-map","[a]","-c:v","copy","-c:a","aac","-b:a","192k",
       "-t",str(seconds),"-movflags","+faststart",str(video)],timeout=700)
    check_call(["ffmpeg","-hide_banner","-v","error","-xerror","-i",str(video),
       "-map","0","-f","null","-"],timeout=600)
    meta=json.loads(check_call(["ffprobe","-v","error","-show_format","-show_streams",
               "-of","json",str(video)]).stdout)
    streams=meta["streams"]
    assert any(s["codec_type"]=="video" and s.get("width")==WIDTH and s.get("height")==HEIGHT for s in streams)
    assert any(s["codec_type"]=="audio" for s in streams)
    assert abs(float(meta["format"]["duration"])-seconds)<0.75
    return video,proof,meta

def package(config, assets, panels, video, music, probe):
    # 9:16 and 4:5 cover, intentionally distinct from paintings' actual geometry.
    main=Image.open(panels[2][0]).convert("RGB")
    main.save(OUT/"COVER_9x16.jpg",quality=94)
    cover=ImageOps.fit(main,(1080,1350),method=Image.Resampling.LANCZOS)
    cover.save(OUT/"COVER_4x5.jpg",quality=94)
    credits=[
      "ArtVision - Mikalojus Konstantinas Čiurlionis - artist monograph, private review",
      "Historical portrait and original paintings: Wikimedia Commons individual files; public-domain licensing checked on each file page.",
      "No AI reconstruction of artworks. Motion only on artwork reproduction and graphic presentation.",
      "Music: "+str(music["credit"]),
      "No automatic publication. Editorial and license review before social release.",
    ]
    (OUT/"CREDITS_AND_RIGHTS.txt").write_text("\n".join(credits)+"\n",encoding="utf8")
    texts={
       "TikTok":"Una persona, due linguaggi: la musica e la pittura. Entriamo nell'universo di M. K. Čiurlionis. #ArtVision #Ciurlionis #Arte",
       "Instagram":"Dipingere ciò che sembra impossibile da ascoltare. Mondi e visioni di Mikalojus Konstantinas Čiurlionis. #ArtVision #ArtHistory",
       "Facebook":"Mikalojus Konstantinas Čiurlionis era pittore e compositore: le sue opere sembrano cercare un ponte tra i due mondi. Questa è una piccola immersione nel suo universo.",
       "YouTubeShorts":"M. K. Čiurlionis: il pittore che pensava in musica. #shorts #ArtVision #Painting",
    }
    (OUT/"SOCIAL_4_PLATFORM.txt").write_text("\n\n".join(k+": "+v for k,v in texts.items())+"\n",encoding="utf8")
    report={
     "artist":config["artist"],"status":"TECH_QA_PASS_ARTISTIC_REVIEW_PENDING_NO_PUBLICATION",
     "sources":[p for _,p in assets],"music":music,
     "video":video.name,"video_sha256":sha(video),
     "size_bytes":video.stat().st_size,"duration_seconds":float(probe["format"]["duration"]),
     "dimensions":[WIDTH,HEIGHT],"codec_video":"H264","codec_audio":"AAC",
     "full_decode":"PASS","published":False,"human_artistic_review":"PENDING"
    }
    (OUT/"QA_AND_CHECKSUMS.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    targets=[video,OUT/"COVER_9x16.jpg",OUT/"COVER_4x5.jpg",
             OUT/"CREDITS_AND_RIGHTS.txt",OUT/"SOCIAL_4_PLATFORM.txt",
             OUT/"QA_AND_CHECKSUMS.json"]
    z=OUT/"ARTVISION_CIURLIONIS_SOCIAL_COMPLETE.zip"
    with zipfile.ZipFile(z,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=5) as output:
        for p in targets: output.write(p,p.name)
    with zipfile.ZipFile(z) as input:
        if input.testzip() is not None: raise RuntimeError("ZIP CRC failure")
    print(json.dumps({"video":str(video),"sha256":sha(video),"zip":str(z),"zip_sha256":sha(z),
                      "duration":report["duration_seconds"],"status":report["status"]},indent=2))

def main():
    config=json.loads(CONFIG.read_text("utf8"))
    assert config["artist"]=="Mikalojus Konstantinas Čiurlionis"
    assert len(config["sources"])>=5 and config["approved_for_private_render"] is True
    assert config["publish"] is False
    assets=[load_artwork(e,i) for i,e in enumerate(config["sources"])]
    panels=scenes(config,assets)
    video,music,probe=render(config,panels)
    package(config,assets,panels,video,music,probe)

if __name__=="__main__":
    main()
