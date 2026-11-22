#!/usr/bin/env python3
"""ArtVision V361 — Five DISTINCT authentic-museum cinematic artist films.
V339-V341 camera/score, V356 typography pixel-safe, private review (not published).
No AI paintings, no fake artwork, no new TTS expense. Cinematic choices are per episode.
"""
from __future__ import annotations
import argparse, hashlib, json, math, subprocess, sys, time, urllib.request, urllib.error, zipfile
from pathlib import Path
import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
sys.path.insert(0,str(ROOT/"src"))
from artvision_title_safe_v1 import layout as title_layout,layer as title_layer,cover as make_cover,SAFE_HORIZONTAL
from artvision_music_selector_v330 import select_music,load_catalog,acquire_recording
W,H,FPS=1080,1920,30
UA="ArtVision Original Museum Works private QA / github.com/GGIANLUCAA/Tra-le-pagine-"
DARK=(13,17,23)
# Curated museum-only sources; no Wikipedia thumbnails, no invented attributions.
# M = official Met Collection object ID; C = official Cleveland Museum accession.
EPISODES={
 "bocklin":{
  "artist":"ARNOLD BÖCKLIN","title":"THE ISLAND BEYOND LIFE","hero":"island",
  "music":"night_on_the_docks_piano",
  "sources":[
   ("island","M",435683,"Island of the Dead"),
   ("ruin","C","1979.57","Ruin by the Sea"),
   ("roman","M",435684,"Roman Landscape (Attributed to Böcklin)")],
  "sequence":[
   ("island",4.6,(.49,.52,1.20),(.50,.50,1.03),"Full island and the silent boat, opening title"),
   ("island",5.9,(.27,.48,.82),(.44,.50,.64),"Travel across cliffs to a white doorway"),
   ("island",6.2,(.56,.53,.67),(.68,.57,.54),"Close on the boat and the shrouded figure"),
   ("island",5.1,(.67,.47,.56),(.49,.48,1.28),"Pull out, mournful cypresses"),
   ("ruin",6.1,(.48,.48,1.10),(.45,.43,.74),"Abandoned coastal architecture"),
   ("ruin",5.2,(.44,.46,.73),(.56,.53,.62),"The desolate shoreline"),
   ("ruin",4.9,(.56,.49,.64),(.49,.49,1.32),"Return to the whole ruin"),
   ("roman",5.7,(.42,.44,.93),(.58,.51,.72),"Landscape, if verified own attribution"),
   ("roman",4.7,(.57,.51,.73),(.50,.50,1.23),"Wide view"),
   ("island",7.4,(.54,.53,.77),(.50,.50,1.30),"Final breath, entire island, same title")],
  "min_sources":2
 },
 "khnopff":{
  "artist":"FERNAND KHNOPFF","title":"THE ROOM OF SILENCE","hero":"hortensia",
  "music":"immersed",
  "sources":[
    ("hortensia","M",679686,"Hortensia"),
    ("offering","M",373860,"The Offering"),
    ("anoffering","M",389748,"An Offering"),
    ("bells","M",383758,"Bells"),
    ("curtain","M",383759,"The Curtain"),
    ("roses","M",690492,"Roses and Japanese Fan"),
    ("fosset","M",774245,"In Fosset. Twilight")],
  "sequence":[
    ("hortensia",4.6,(.50,.49,1.15),(.50,.49,1.04),"Still life and hidden reading woman"),
    ("hortensia",5.2,(.63,.52,.77),(.53,.45,.62),"Leaf shadows"),
    ("hortensia",4.8,(.30,.44,.65),(.40,.43,.61),"Woman behind flowers"),
    ("offering",5.6,(.52,.40,.80),(.56,.48,.70),"A gesture of offering"),
    ("offering",4.7,(.55,.48,.70),(.50,.50,1.24),"Let the entire work breathe"),
    ("anoffering",5.9,(.55,.41,.83),(.43,.46,.72),"Another silent figure"),
    ("bells",4.6,(.42,.48,.82),(.56,.52,.75),"Hair, ornament, enigma"),
    ("curtain",5.8,(.52,.44,.84),(.50,.53,.74),"What hides beyond the curtain"),
    ("roses",4.9,(.48,.48,.90),(.50,.50,1.25),"Color enters the room"),
    ("fosset",5.3,(.49,.52,.83),(.51,.51,1.26),"Twilight and silence"),
    ("hortensia",7.5,(.55,.49,.78),(.50,.50,1.22),"Return to reading woman and the flowers; final matching title")],
  "min_sources":3
 },
 "vedder":{
  "artist":"ELIHU VEDDER","title":"DREAMS BENEATH THE SURFACE","hero":"serpent",
  "music":"myst_on_the_moor",
  "sources":[
   ("serpent","M",13065,"Lair of the Sea Serpent"),
   ("lost","M",13067,"The Lost Mind"),
   ("cup","M",13060,"The Cup of Love"),
   ("cypress","M",13061,"Cypress and Poppies"),
   ("sentinel","M",13058,"The African Sentinel"),
   ("san","M",15582,"San Gimignano"),
   ("pleiades","M",13071,"Study for The Pleiades")],
  "sequence":[
   ("serpent",4.6,(.50,.50,1.19),(.50,.51,1.08),"Coastline and mythical forms"),
   ("serpent",5.1,(.36,.58,.76),(.51,.58,.57),"The buried sea serpent"),
   ("serpent",5.8,(.57,.53,.64),(.69,.42,.68),"Horizon and mystery"),
   ("lost",5.1,(.49,.44,.87),(.55,.51,.73),"A mind in the wilderness"),
   ("lost",4.5,(.58,.51,.69),(.50,.50,1.22),"Let the landscape unravel"),
   ("cup",5.7,(.47,.38,.87),(.58,.56,.72),"A strange ritual cup"),
   ("cup",4.5,(.56,.53,.73),(.50,.50,1.28),"Reveal the painted composition"),
   ("cypress",5.4,(.43,.45,.85),(.52,.52,.80),"Trees turn into architecture"),
   ("sentinel",4.9,(.51,.40,.90),(.51,.50,.73),"Lonely figure holding watch"),
   ("san",5.2,(.55,.42,.91),(.46,.53,.75),"Italian stone city"),
   ("pleiades",4.5,(.47,.45,.85),(.54,.51,1.15),"Constellation like an afterimage"),
   ("serpent",7.5,(.59,.52,.84),(.50,.50,1.28),"Final return to the entire serpent coastline")],
  "min_sources":4
 },
 "burnejones":{
  "artist":"SIR EDWARD BURNE-JONES","title":"THE LANGUAGE OF DREAMS","hero":"love",
  "music":"calmant",
  "sources":[
   ("love","M",435826,"The Love Song"),
   ("passing","M",340951,"The Passing of Venus"),
   ("march","M",340949,"The Month of March"),
   ("gawaine","M",460054,"The Summons: Study for the Head of Gawaine"),
   ("alice","M",727694,"Alice, la Belle Pèlerine"),
   ("couple","M",334705,"A Seated Couple, Embracing"),
   ("portrait","M",373859,"Portrait of a Young Girl"),
   ("francis","M",340953,"Ascension of Christ: Study for Stained-glass Window")],
  "sequence":[
   ("love",4.6,(.50,.49,1.17),(.50,.49,1.05),"Intro: powerful mythic original oil"),
   ("love",5.2,(.44,.41,.80),(.53,.45,.69),"A hand and the music around the figures"),
   ("love",4.7,(.60,.53,.72),(.50,.50,1.30),"Reveal whole romantic composition"),
   ("passing",5.9,(.46,.43,.81),(.56,.52,.70),"Venus passes before a world of leaves"),
   ("passing",4.6,(.55,.50,.72),(.50,.50,1.26),"Whole passing scene"),
   ("alice",5.1,(.52,.45,.85),(.48,.52,.73),"Alice on the pilgrimage"),
   ("couple",5.8,(.50,.44,.79),(.54,.52,.71),"A private embrace"),
   ("portrait",4.6,(.52,.42,.87),(.50,.50,1.27),"Portrait of a girl"),
   ("gawaine",5.2,(.53,.44,.79),(.50,.48,.67),"A Arthurian face"),
   ("march",5.1,(.43,.42,.80),(.55,.51,.74),"Spring panel"),
   ("francis",4.6,(.50,.49,.86),(.50,.50,1.25),"Sacred light and quiet structure"),
   ("love",7.6,(.53,.47,.78),(.50,.50,1.34),"Last whole original, dissolve title and score")],
  "min_sources":4
 },
 "lafarge":{
  "artist":"JOHN LA FARGE","title":"WHEN COLOUR BECOMES LIGHT","hero":"portrait",
  "music":"aquarium",
  "sources":[
   ("muse","M",11379,"The Muse of Painting"),
   ("siren","M",753552,"Song of the Siren"),
   ("fortune","M",11391,"The Wheel of Fortune"),
   ("window","M",9789,"Welcome: Stained Glass Window"),
   ("portrait","M",11383,"Portrait of the Painter"),
   ("japan","M",11375,"Great Statue of Amida Buddha at Kamakura"),
   ("peonies","M",5582,"Peonies Blown in the Wind")],
  "sequence":[
   ("portrait",4.6,(.50,.48,1.16),(.51,.47,1.01),"Real artist self-portrait opening"),
   ("portrait",4.8,(.47,.42,.76),(.53,.42,.66),"Artist eyes and light"),
   ("muse",5.5,(.48,.45,.82),(.55,.53,.72),"The muse moves toward the light"),
   ("muse",4.7,(.52,.51,.74),(.50,.50,1.24),"Whole composition"),
   ("siren",5.6,(.45,.42,.81),(.55,.53,.73),"Music and mythical woman"),
   ("fortune",5.3,(.51,.42,.79),(.48,.56,.71),"Wheel of human destiny"),
   ("window",5.8,(.45,.41,.79),(.52,.54,.77),"Stained glass turns color into light"),
   ("window",4.6,(.52,.55,.75),(.50,.50,1.33),"Light flows across the whole work"),
   ("japan",5.1,(.50,.46,.88),(.52,.54,.72),"Encounter with Japanese art"),
   ("peonies",5.2,(.48,.47,.84),(.52,.56,.72),"Wind moves through peonies"),
   ("window",4.5,(.51,.49,.76),(.50,.50,1.29),"Return to luminous stained glass"),
   ("window",5.2,(.52,.45,.83),(.50,.50,1.30),"Full glass and matching closing title")],
  "min_sources":4
 }
}
def get(u,max_len=30000000):
 exc=None
 for k in range(2):
  try:
   req=urllib.request.Request(u,headers={"User-Agent":UA})
   with urllib.request.urlopen(req,timeout=80) as resp:
    if resp.status!=200:raise RuntimeError(f"HTTP {resp.status}")
    out=resp.read(max_len+1)
   if not 100<len(out)<=max_len:raise RuntimeError("Invalid source bytes")
   return out
  except Exception as e:
   exc=e;time.sleep(2+k)
 raise RuntimeError(f"Download blocked: {str(exc)[:190]}")
def sha(p):
 h=hashlib.sha256()
 with open(p,"rb") as f:
  for block in iter(lambda:f.read(1<<20),b""):h.update(block)
 return h.hexdigest()
def cmd(args,timeout=400):
 p=subprocess.run(args,timeout=timeout,capture_output=True,text=True)
 if p.returncode:raise RuntimeError("Command failed: "+p.stderr[-2300:])
 return p.stdout
def met(i):
 info=json.loads(get(f"https://collectionapi.metmuseum.org/public/collection/v1/objects/{i}",3_000_000))
 if int(info.get("objectID") or 0)!=i:raise ValueError("ID mismatch")
 if info.get("isPublicDomain") is not True:raise ValueError("No PD rights from official Met")
 u=info.get("primaryImage") or ""
 if not u.startswith("https://images.metmuseum.org/"):raise ValueError("Met object has no verifiable image")
 return {"title":info.get("title"),"artist":info.get("artistDisplayName"),"object_id":i,
         "museum":"The Metropolitan Museum of Art","date":info.get("objectDate"),
         "object_url":info.get("objectURL") or f"https://www.metmuseum.org/art/collection/search/{i}",
         "image_url":u,"rights":"Met CC0; isPublicDomain=true"}
def cma(accession):
 import urllib.parse
 q=urllib.parse.quote(accession)
 meta=json.loads(get(f"https://openaccess-api.clevelandart.org/api/artworks/?q={q}&limit=100&has_image=1",5_000_000))
 for x in meta.get("data",[]):
  if str(x.get("accession_number"))!=accession:continue
  if x.get("share_license_status")!="CC0":continue
  u=(x.get("images") or {}).get("print",{}).get("url") or (x.get("images") or {}).get("web",{}).get("url")
  if not u:continue
  names="; ".join(str(a.get("description") or a.get("name") or "") for a in x.get("creators",[]))
  return {"title":x.get("title"),"artist":names,"object_id":accession,
          "museum":"Cleveland Museum of Art","date":x.get("creation_date"),
          "object_url":x.get("url") or f"https://www.clevelandart.org/art/{accession}",
          "image_url":u,"rights":"CMA CC0; share_license_status=CC0"}
 raise ValueError("CMA accession no verifiable CC0 image")
def source_prep(config,out):
 assets=out/"sources";assets.mkdir(parents=True,exist_ok=True)
 originals={};proofs={};hero=config["hero"];artist=config["artist"].casefold()
 for key,museum,oid,want in config["sources"]:
  try:
   m=met(oid) if museum=="M" else cma(oid)
   verified=str(m.get("artist","")).casefold()
   # Artist identity should come from the museum, not the request.
   family=artist.split()[-1].strip()
   if family not in verified and "böcklin" not in verified and "bocklin" not in verified:
    raise ValueError(f"Artist mismatch; expected {family}, museum says {verified}")
   data=get(m["image_url"])
   fn=assets/(key+".jpg");fn.write_bytes(data)
   with Image.open(fn) as image:
    image.verify()
   with Image.open(fn) as image:
    if min(image.size)<700:raise ValueError(f"Image undersized: {image.size}")
    img=np.array(image.convert("RGB"))
   m.update(key=key,intended_title=want,image_size=[img.shape[1],img.shape[0]],
            bytes=len(data),sha256=sha(fn),local_name=fn.name)
   originals[key]=img;proofs[key]=m
   print("SOURCE_VERIFIED",key,m["title"],m["image_size"],m["rights"],flush=True)
  except Exception as e:print("SOURCE_SKIPPED",key,str(e)[:210],flush=True)
 if hero not in originals:raise RuntimeError("HERO original unavailable => no cinematic film")
 if len(originals)<config["min_sources"]:
  raise RuntimeError("ARTISTIC_SOURCE_BLOCK: insufficient varied museum artworks "+str(len(originals)))
 (out/"VERIFIED_MUSEUM_SOURCES.json").write_text(json.dumps(proofs,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
 return originals,proofs
def eased(x):x=max(0.,min(1.,x));return x*x*(3-2*x)
def whole(im):
 h,w=im.shape[:2]
 return max(1.035,(w/h)/(W/H)*1.04)
def camera(im,c):
 h,w=im.shape[:2];cx,cy,z=c
 scale=H/(h*z)
 affine=np.array([[scale,0,W/2-w*cx*scale],[0,scale,H/2-h*cy*scale]],dtype="float32")
 return cv2.warpAffine(cv2.cvtColor(im,cv2.COLOR_RGB2BGR),affine,(W,H),flags=cv2.INTER_LINEAR,
                        borderMode=cv2.BORDER_CONSTANT,borderValue=DARK)
def title_alpha(t,total):
 return eased((t-.22)/.65)*eased((4.6-t)/.7) if t<4.6 else eased((t-(total-4.8))/.9) if t>total-4.8 else 0.0
def main(code):
 cfg=EPISODES[code];out=ROOT/"output/artvision_five_v361"/code
 out.mkdir(parents=True,exist_ok=True)
 originals,proofs=source_prep(cfg,out)
 # Every director's clip has semantic artist-specific camera movement; missing optional sources drop individual clips, not content quality.
 seq=[(key,dur,a,b,why) for key,dur,a,b,why in cfg["sequence"] if key in originals]
 used={k for k,*_ in seq}
 if len(used)<cfg["min_sources"]:raise RuntimeError("Insufficient distinct sources in directorial shotlist")
 total=round(sum(x[1] for x in seq),3)
 if not 42<=total<=130:raise RuntimeError("Film duration not justified")
 q=json.loads((ROOT/"queue/artvision_monografie_19_owner_20261122.json").read_text())
 assert not q["format"]["publish"] and q["artists"] and q["owner_latest_design_feedback"]
 title_layout(W,H,cfg["title"],cfg["artist"])
 title_rgb,title_a=title_layer(W,H,cfg["title"],cfg["artist"])
 y0,y1=int(H*.53),int(H*.80)
 raw=out/"silent.mp4";film=out/(f"ARTVISION_{code.upper()}_V361_FULLHD.mp4")
 errfile=(out/"ENCODE.log").open("wb")
 ff=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pixel_format","bgr24",
      "-video_size",f"{W}x{H}","-framerate",str(FPS),"-i","pipe:0",
      "-c:v","libx264","-preset","veryfast","-crf","19","-pix_fmt","yuv420p",
      "-movflags","+faststart",str(raw)]
 proc=subprocess.Popen(ff,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=errfile,bufsize=0)
 seen=[];shot_list=[];n=0
 samples=[0,1,3,5,7,total*.27,total*.55,total*.78,total-9,total-5,total-3,total-1,total-.2]
 try:
  for key,dur,a,b,why in seq:
   im=originals[key]
   def norm(c):
    return (c[0],c[1],whole(im) if c[2]>1.01 else c[2])
   a,b=norm(a),norm(b)
   start=n/FPS
   count=round(dur*FPS)
   for f in range(count):
    t=n/FPS
    p=eased(f/max(1,count-1))
    pos=[u+(v-u)*p for u,v in zip(a,b)]
    frame=camera(im,pos)
    alpha=title_alpha(t,total)
    if alpha>.0001:
     base=frame[y0:y1].astype(np.float32);cover=title_rgb[y0:y1].astype(np.float32)
     opac=title_a[y0:y1]*alpha
     frame[y0:y1]=np.clip(base*(1-opac)+cover*opac,0,255).astype("uint8")
    if any(abs(t-s)<1.0/FPS for s in samples):
     seen.append((t,cv2.resize(frame,(360,640),interpolation=cv2.INTER_AREA)))
    proc.stdin.write(frame.tobytes());n+=1
   shot_list.append({"source":key,"duration_s":dur,"start_s":round(start,2),"purpose":why,"camera_start":a,"camera_end":b})
   print("DIRECTED_SHOT",code,key,why,round(n/FPS,2),flush=True)
  proc.stdin.close()
  if proc.wait()!=0:raise RuntimeError("FFmpeg encode failure "+(out/"ENCODE.log").read_text(errors="replace")[-1900:])
 finally:
  if proc.poll() is None:proc.kill();proc.wait()
  errfile.close()
 real=n/FPS
 music_result=select_music(title=cfg["title"],artist=cfg["artist"],moods=["dreamlike","mysterious"],
     pinned_track_id=cfg["music"],duration=real,catalog=load_catalog())
 music,proof=acquire_recording(music_result["selected"],out/"soundtrack")
 if proof.get("license")!="CC BY 4.0" or proof.get("sha256")!=sha(music):
  raise RuntimeError("Music proof mismatch")
 audio=f"[1:a]atrim=duration={real},asetpts=PTS-STARTPTS,afade=t=in:st=0:d=1.25,afade=t=out:st={real-4.1}:d=4.1,loudnorm=I=-16:TP=-1.5:LRA=10[a]"
 cmd(["ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(raw),
      "-stream_loop","-1","-i",str(music),"-filter_complex",audio,
      "-map","0:v:0","-map","[a]","-c:v","copy","-c:a","aac","-b:a","160k",
      "-t",str(real),"-movflags","+faststart",str(film)],timeout=900)
 raw.unlink()
 android=out/(f"ARTVISION_{code.upper()}_V361_ANDROID.mp4")
 cmd(["ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(film),"-vf","scale=720:1280:flags=lanczos",
      "-c:v","libx264","-preset","veryfast","-crf","21","-pix_fmt","yuv420p",
      "-c:a","aac","-b:a","160k","-movflags","+faststart",str(android)],timeout=900)
 for f,w,h in [(film,1080,1920),(android,720,1280)]:
  p=json.loads(cmd(["ffprobe","-v","error","-show_entries",
                  "format=duration,size:stream=codec_name,width,height,avg_frame_rate","-of","json",str(f)]))
  assert abs(float(p["format"]["duration"])-real)<.4
  assert any(x.get("width")==w and x.get("height")==h and x.get("codec_name")=="h264" for x in p["streams"])
  assert any(x.get("codec_name")=="aac" for x in p["streams"])
  cmd(["ffmpeg","-hide_banner","-loglevel","error","-xerror","-i",str(f),"-f","null","-"],timeout=1000)
  title_layout(w,h,cfg["title"],cfg["artist"])
 # Contact sheet actual rendered frames, not mockups
 pw,ph=240,427
 tiles=Image.new("RGB",(4*pw,math.ceil(len(seen)/4)*(ph+24)),(15,18,23))
 d=ImageDraw.Draw(tiles)
 for i,(t,im) in enumerate(seen):
  x=(i%4)*pw;y=(i//4)*(ph+24)
  pil=Image.fromarray(cv2.cvtColor(im,cv2.COLOR_BGR2RGB)).resize((pw,ph),Image.Resampling.LANCZOS)
  tiles.paste(pil,(x,y));d.text((x+6,y+ph+4),f"{t:.1f}s",fill=(247,246,238))
 tiles.save(out/"QA_CONTACT_SHEET.jpg",quality=89)
 hero=originals[cfg["hero"]]
 make_cover(hero,W,H,cfg["title"],cfg["artist"],out/"COVER_9x16.jpg")
 make_cover(hero,1080,1350,cfg["title"],cfg["artist"],out/"COVER_4x5.jpg")
 credits=("ArtVision V361: five unique authentic-museum Cinema films, 22 November 2026. "+
  f"Episode: {cfg['title']}, {cfg['artist']}. Sources: The Met Open Access/Cleveland Museum of Art CC0. "+
  "See VERIFIED_MUSEUM_SOURCES.json for each original museum URL, image license and SHA256. "+
  f"Music: {proof['title']} — Kevin MacLeod, CC BY 4.0. https://creativecommons.org/licenses/by/4.0/ "+
  "Private review, not released/published. No altered art, no AI images.").replace("  "," ")
 (out/"SOURCE_CREDITS.txt").write_text(credits,encoding="utf8")
 (out/"SOCIAL_4.txt").write_text(
   "\n\n".join(f"{p}: {cfg['artist'].title()} — {cfg['title'].title()}. Un mondo autentico di {len(used)} opere originali, raccontato attraverso la regia ArtVision. #ArtVision #ArtHistory #Arte"
   for p in ["TikTok","Instagram","Facebook","YouTube Shorts"]),encoding="utf8")
 report={"artist":cfg["artist"],"episode":cfg["title"],"version":"V361","status":"TECH_PASS_OWNER_ARTISTIC_REVIEW_PENDING",
         "content_type":"artist_monograph_cinema_sole_vision","duration":real,"fps":30,
         "sources_count":len(used),"scene_count":len(seq),"source_proofs":proofs,"shot_list":shot_list,
         "music":proof,"V356_title_layout":True,"intro_outro_same_title":True,
         "fullhd_sha256":sha(film),"android_sha256":sha(android),
         "complete_ffmpeg_decode":True,"published":False,"approved":False}
 (out/"QA.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
 packed=out/(f"ARTVISION_{code.upper()}_V361_COMPLETO.zip")
 with zipfile.ZipFile(packed,"w",zipfile.ZIP_DEFLATED,compresslevel=2) as zipf:
  for p in [film,android,out/"COVER_9x16.jpg",out/"COVER_4x5.jpg",
            out/"QA_CONTACT_SHEET.jpg",out/"QA.json",
            out/"SOURCE_CREDITS.txt",out/"SOCIAL_4.txt",
            out/"VERIFIED_MUSEUM_SOURCES.json"]:
   zipf.write(p,p.name)
 with zipfile.ZipFile(packed) as z: assert z.testzip() is None
 print("ARTVISION_NEW_VIDEO_DELIVERED",json.dumps(
  {"artist":cfg["artist"],"title":cfg["title"],"duration":real,
    "hd_sha":sha(film),"android_sha":sha(android),
    "verified_artworks":len(used),"pack":packed.name,"zip_crc":"PASS","QA":"TECH PASS, OWNER PENDING"},ensure_ascii=False),flush=True)
if __name__=="__main__":
 p=argparse.ArgumentParser()
 p.add_argument("--episode",required=True,choices=tuple(EPISODES))
 cfg=p.parse_args()
 main(cfg.episode)
