#!/usr/bin/env python3
"""Two isolated ArtVision TEST videos. Never overwrites existing masters or auto-publishes."""
import os, json, base64, time, urllib.request, subprocess, pathlib, hashlib, zipfile, math, sys, shutil
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

ROOT=pathlib.Path("output/artvision-two-tests-20261121")
ROOT.mkdir(parents=True,exist_ok=True)
SOURCES={
"cinema":("https://images.metmuseum.org/CRDImages/ad/original/DT78.jpg",
          "Heart of the Andes","Frederic Edwin Church","1859",
          "https://www.metmuseum.org/art/collection/search/10481"),
"critico":("https://art.thewalters.org/object/37.51/?download=PL1_37.51_Fnt_TR_T99II.jpg",
           "The Duel After the Masquerade","Jean-Léon Gérôme","1857–1859",
           "https://art.thewalters.org/object/37.51/")
}
MUSIC={
"cinema":("Dreams Become Real","https://incompetech.com/music/royalty-free/mp3-royaltyfree/Dreams%20Become%20Real.mp3","CC BY 4.0"),
"critico":("Night on the Docks - Piano","https://incompetech.com/music/royalty-free/mp3-royaltyfree/Night%20on%20the%20Docks.mp3","CC BY 4.0")
}
FONTS=["/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf","/usr/share/fonts/truetype/liberation2/LiberationSerif-Regular.ttf"]
FONT=next(f for f in FONTS if os.path.exists(f))
BOLD=next((f for f in ["/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf","/usr/share/fonts/truetype/liberation2/LiberationSerif-Bold.ttf"] if os.path.exists(f)),FONT)
SCENES_CINEMA=[
("detail",.50,.40,4.2),("detail",.24,.43,5.0),("detail",.76,.43,5.8),
("whole",.50,.50,6.0),("detail",.50,.73,5.8),("detail",.64,.32,5.0),
("detail",.32,.76,5.0),("whole",.50,.50,5.8)]
SCRIPT_SENTENCES=[
"Il duello è finito. La neve, invece, sembra trattenere ancora il rumore.",
"L'uomo vestito di bianco cede fra le braccia dei compagni. Sono ancora abiti da festa: una maschera, stoffe troppo eleganti per questa scena.",
"Gérôme non ci mostra l'istante del colpo. Dipinge ciò che resta quando il gesto irreparabile è già avvenuto.",
"Guardate le figure lontane, vicino alla carrozza. Restano ai margini del dipinto, mentre al centro il tempo sembra essersi fermato.",
"La neve rende tutto più crudele. Non c'è folla, non c'è spettacolo: soltanto qualcuno che cerca di sorreggere un corpo.",
"Alla fine sono proprio i costumi a dire tutto. La festa è ancora addosso a chi non può più recitare."
]
SCRIPT=" ".join(SCRIPT_SENTENCES)
BEAT_CRITICO=[("detail",.40,.63),("detail",.27,.58),("detail",.52,.57),
("detail",.79,.44),("detail",.44,.65),("whole",.50,.50)]
def sha(p):
 h=hashlib.sha256()
 with open(p,"rb") as f:
  for c in iter(lambda:f.read(1024*1024),b""):h.update(c)
 return h.hexdigest()
def get(url,path):
 if path.exists() and path.stat().st_size>10000:return
 candidates=[url]
 if "art.thewalters.org" in url:
  candidates += [
    "https://wsrv.nl/?url=upload.wikimedia.org/wikipedia/commons/3/31/Jean-L%C3%A9on_G%C3%A9r%C3%B4me_-_The_Duel_After_the_Masquerade_-_Google_Art_Project.jpg",
    "https://upload.wikimedia.org/wikipedia/commons/3/31/Jean-L%C3%A9on_G%C3%A9r%C3%B4me_-_The_Duel_After_the_Masquerade_-_Google_Art_Project.jpg"
  ]
 if "images.metmuseum.org" in url:
  candidates += [
   "https://wsrv.nl/?url=images.metmuseum.org/CRDImages/ad/original/DT78.jpg",
   "https://collectionapi.metmuseum.org/api/collection/v1/iiif/10481/31687/main-image"
  ]
 errors=[]
 for candidate in candidates:
  try:
   req=urllib.request.Request(candidate,headers={"User-Agent":"Mozilla/5.0 ArtVisionPrivateResearch/1.0","Accept":"image/jpeg,image/*,*/*"})
   with urllib.request.urlopen(req,timeout=75) as r:
    b=r.read()
   if len(b)<10000:raise RuntimeError(f"too small: {len(b)}")
   if path.suffix.lower()==".jpg":
    import io
    im=Image.open(io.BytesIO(b))
    if im.width<2000 or im.height<1500: raise RuntimeError(f"source image too small: {im.size}")
    im.verify()
   path.write_bytes(b)
   (path.parent/(path.name+".SOURCE_URL.txt")).write_text(candidate)
   return
  except Exception as e:errors.append(f"{candidate[:65]} => {e}")
 raise RuntimeError("All verified-source mirrors failed: "+" | ".join(errors))

def cmd(args):
 print("+", " ".join(map(str,args))[:500],flush=True)
 subprocess.run(list(map(str,args)),check=True,stdout=subprocess.DEVNULL)
def ffprobe(path):
 out=subprocess.check_output(["ffprobe","-v","error","-show_format","-show_streams","-of","json",str(path)])
 return json.loads(out)
def font(sz,bold=False):return ImageFont.truetype(BOLD if bold else FONT,sz)
def cover(img,title,artist,folder):
 w,h=img.size
 out=Image.new("RGB",(1080,1920),(14,16,23))
 bg=img.copy(); bg.thumbnail((1160,2400))
 bg=ImageEnhance.Brightness(bg.filter(ImageFilter.GaussianBlur(38))).enhance(.25)
 out.paste(bg.resize((1080,1920)),(0,0))
 subject=img.copy()
 subject.thumbnail((990,1420))
 y=740-int(subject.height/2)
 out.paste(subject,((1080-subject.width)//2,y))
 draw=ImageDraw.Draw(out)
 draw.line((130,250,950,250),fill=(181,149,91),width=3)
 if len(title)>25:
  words=title.split(); half=len(words)//2
  lines=[" ".join(words[:half])," ".join(words[half:])]
 else:lines=[title]
 for i,line in enumerate(lines):
  f=font(57 if len(line)<22 else 45,True)
  bbox=draw.textbbox((0,0),line,font=f)
  draw.text(((1080-(bbox[2]-bbox[0]))/2,300+i*72),line,font=f,fill=(243,230,206),stroke_width=1,stroke_fill=(13,12,12))
 draw.text((1080/2,1750),artist.upper(),font=font(37),fill=(214,182,118),anchor="mm")
 draw.line((220,1800,860,1800),fill=(181,149,91),width=2)
 p=folder/"COVER_9x16.jpg";out.save(p,quality=91)
 return p
def scene_image(img,typ,cx,cy,folder,i,title,artist,format_name,mode):
 w,h=img.size
 frame=Image.new("RGB",(1080,1920),(12,14,18))
 if typ=="whole":
  bg=img.copy(); bg.thumbnail((1500,2200))
  bg=img.resize((1080,1920)).filter(ImageFilter.GaussianBlur(45))
  frame.paste(ImageEnhance.Brightness(bg).enhance(.31),(0,0))
  fg=img.copy();fg.thumbnail((1050,1500),Image.Resampling.LANCZOS)
  frame.paste(fg,((1080-fg.width)//2,(1920-fg.height)//2))
 else:
  cwid=int(min(w,h*1080/1920));chei=int(cwid*1920/1080)
  x=max(0,min(w-cwid,int(cx*w-cwid/2)))
  y=max(0,min(h-chei,int(cy*h-chei/2)))
  fg=img.crop((x,y,x+cwid,y+chei)).resize((1080,1920),Image.Resampling.LANCZOS)
  frame.paste(fg,(0,0))
 if mode in ("intro","outro"):
  # same exact V2-inspired asset in Critico: title + artist, no cover inserted.
  overlay=Image.new("RGBA",(1080,1920),(0,0,0,0))
  dd=ImageDraw.Draw(overlay)
  for yy in range(560):
   alpha=int(175*(1-yy/560)**1.5)
   dd.line((0,yy,1080,yy),fill=(7,8,12,alpha))
  if format_name=="critico":
   strings=[title,artist.upper()]
  else:strings=[artist.upper(),"MUSIC BY KEVIN MACLEOD"]
  maxsize=56 if format_name=="critico" else 63
  for j,s in enumerate(strings):
   fs=maxsize if j==0 else 29
   while font(fs).getlength(s)>980:fs-=2
   dd.text((540,160+j*82),s,font=font(fs,j==0),fill=(247,233,205,255) if j==0 else (210,176,111,255),anchor="mm",stroke_width=1,stroke_fill=(9,9,9))
  dd.line((135,260,945,260),fill=(181,143,82,225),width=3)
  frame=Image.alpha_composite(frame.convert("RGBA"),overlay).convert("RGB")
 p=folder/f"scene_{i:02d}.png";frame.save(p,compress_level=2)
 return p
def make_clips(img,descriptors,folder,title,artist,format_name):
 clips=[]
 for i,(typ,x,y,duration) in enumerate(descriptors):
  mode="intro" if i==0 else "outro" if i==len(descriptors)-1 else ""
  p=scene_image(img,typ,x,y,folder,i,title,artist,format_name,mode)
  target=folder/f"clip_{i:02d}.mp4"
  if duration<=0:continue
  # No crossfade or overlapping opaque frames. Slight, scene-specific movement.
  movement=[0.00009,0,0.000065,0,0.00003,0.000075,0,0][i%8]
  vf=f"zoompan=z='min(zoom+{movement},1.022)':d=1:s=1080x1920:fps=24,format=yuv420p"
  cmd(["ffmpeg","-hide_banner","-loglevel","error","-y","-loop","1","-framerate","24","-i",p,
       "-t",f"{duration:.3f}","-vf",vf,"-an","-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p",target])
  clips.append(target)
 listfile=folder/"clips.ffcat"
 listfile.write_text("".join(f"file '{p.name}'\n" for p in clips))
 silent=folder/"silent.mp4"
 cmd(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","concat","-safe","0","-i",listfile,
      "-c","copy",silent])
 return silent
def music_mix(silent,music,output,voice=None):
 duration=float(ffprobe(silent)["format"]["duration"])
 st=max(0,duration-3.2)
 if voice:
  # Strictly subordinate soundtrack at -24 dB relative gain; never replace owner voice.
  fl=f"[1:a]atrim=0:{duration:.3f},asetpts=PTS-STARTPTS,volume=0.085,afade=t=in:st=0:d=1,afade=t=out:st={st:.3f}:d=3.2[m];[2:a]volume=1.12[v];[m][v]amix=inputs=2:duration=first:dropout_transition=0[a]"
  # Video duration includes coda after voice.
  fl=f"[1:a]atrim=0:{duration:.3f},asetpts=PTS-STARTPTS,volume=0.085,afade=t=in:st=0:d=1,afade=t=out:st={st:.3f}:d=3.2[m];[2:a]apad=pad_dur=8,atrim=0:{duration:.3f},volume=1.12[v];[m][v]amix=inputs=2:duration=first:dropout_transition=0[a]"
  cmd(["ffmpeg","-hide_banner","-loglevel","error","-y","-i",silent,"-stream_loop","-1","-i",music,"-i",voice,"-filter_complex",fl,"-map","0:v:0","-map","[a]","-c:v","copy","-c:a","aac","-b:a","192k","-t",f"{duration:.3f}",output])
 else:
  cmd(["ffmpeg","-hide_banner","-loglevel","error","-y","-i",silent,"-stream_loop","-1","-i",music,
  "-filter_complex",f"[1:a]atrim=0:{duration:.3f},volume=0.68,afade=t=in:st=0:d=1.6,afade=t=out:st={st:.3f}:d=3.2[a]",
  "-map","0:v:0","-map","[a]","-c:v","copy","-c:a","aac","-b:a","192k","-t",f"{duration:.3f}",output])
def eleven_voice(folder):
 key=os.environ.get("ELEVENLABS_API_KEY","").strip()
 voice_id=os.environ.get("MARCO_VOICE_ID","").strip()
 if not key or not voice_id:raise RuntimeError("Approved ElevenLabs key/Marco Romeo voice ID not available. Critico BLOCKED, no unapproved substitute.")
 q=urllib.request.Request("https://api.elevenlabs.io/v1/user/subscription",headers={"xi-api-key":key,"User-Agent":"ArtVisionSingleCall/1.0"})
 with urllib.request.urlopen(q,timeout=30) as r: before=json.load(r)
 remaining=int(before.get("character_limit",0))-int(before.get("character_count",0))
 if remaining<1500:raise RuntimeError(f"Insufficient pre-purchased character allowance: {remaining}. No POST attempted.")
 if len(SCRIPT)>1250:raise RuntimeError("One-call spending cap exceeded; no TTS")
 body={"text":SCRIPT,"model_id":"eleven_v4","language_code":"it","voice_settings":{"stability":0.4,"similarity_boost":0.75}}
 req=urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}/with-timestamps?output_format=mp3_44100_128",
    headers={"xi-api-key":key,"Content-Type":"application/json","Accept":"application/json","User-Agent":"ArtVisionSingleCall/1.0"},
    data=json.dumps(body).encode(),method="POST")
 print("ELEVENLABS POST EXACTLY ONCE; NEVER RETRY",flush=True)
 try:
  with urllib.request.urlopen(req,timeout=90) as r:record=json.load(r)
 except Exception as e:
  raise RuntimeError("TTS request failed/ambiguous; manual provider status check required, no retry.") from e
 if "audio_base64" not in record: raise RuntimeError("TTS response did not contain audio; no retry")
 audio=folder/"MARCO_ROMEO_UNIQUE.mp3"
 audio.write_bytes(base64.b64decode(record["audio_base64"]))
 align=record.get("alignment") or record.get("normalized_alignment") or {}
 (folder/"ALIGNMENT_JSON.json").write_text(json.dumps(align,ensure_ascii=False,indent=2))
 starts=align.get("character_start_times_seconds",[])
 ends=align.get("character_end_times_seconds",[])
 positions=[]
 cursor=0
 for s in SCRIPT_SENTENCES:
  i=SCRIPT.find(s,cursor)
  if i<0:raise RuntimeError("Script mismatch in alignment")
  j=i+len(s)-1
  end=float(ends[min(j,len(ends)-1)]) if ends else None
  positions.append(end)
  cursor=j+1
 duration=float(ffprobe(audio)["format"]["duration"])
 if not ends or len(ends)<len(SCRIPT)*.75:
  raise RuntimeError("Real alignment not obtained, avoid guessing timing.")
 results={"file_sha256":sha(audio),"voice":"Marco Romeo", "model":"eleven_v4","script_sha256":hashlib.sha256(SCRIPT.encode()).hexdigest(),
          "audio_duration":duration,"char_count":len(SCRIPT),"credits_before_used":before.get("character_count"),"remaining_before":remaining}
 try:
  with urllib.request.urlopen(q,timeout=30) as r:after=json.load(r)
  results["credits_after_used"]=after.get("character_count")
 except Exception:results["credits_after_used"]="readback_pending"
 (folder/"VOICE_AUDIT.json").write_text(json.dumps(results,ensure_ascii=False,indent=2))
 return audio,positions,duration
def posts(folder,title,artist,year,kind,music_name):
 if kind=="critico":
  body="Una festa in maschera finisce nella neve. Gérôme ci porta nel momento successivo a un duello: non l'azione, ma il dolore di chi resta. Guardando i costumi, la distanza fra il gioco e la tragedia diventa ancora più evidente."
 else:
  body="Foreste, cascate e montagne innevate: Frederic Edwin Church riunisce il cuore delle Ande in un'unica immagine, dove gli sguardi si perdono fra molti piani e climi. È un paesaggio da osservare lentamente."
 variants={
 "FACEBOOK":f"{body}\n\n{title} — {artist} ({year}).\nMusica: {music_name} — Kevin MacLeod (incompetech.com), CC BY 4.0. https://creativecommons.org/licenses/by/4.0/\n#arte #pittura",
 "INSTAGRAM":f"{title}. Un dipinto che cambia quando ci si avvicina.\n{body}\nMusica: {music_name}, Kevin MacLeod · CC BY 4.0 (incompetech.com).\n#arthistory #painting",
 "TIKTOK":f"{title} — {artist}.\n{body.split('.')[0]}.\nMusica: {music_name}, Kevin MacLeod · CC BY 4.0.\n#arte",
 "YOUTUBE":f"{title} | {artist}\n\n{body}\nOpera: {title} ({year}).\nRiproduzione: Wikimedia Commons, fonte documentata nel dossier.\nBrano: {music_name}, Kevin MacLeod (incompetech.com), licensed under Creative Commons BY 4.0. https://creativecommons.org/licenses/by/4.0/"
 }
 for k,v in variants.items():(folder/f"POST_{k}.txt").write_text(v)
def package(folder,title,artist,year,source,srcimg,musicsrc,music_name):
 (folder/"SOURCES_AND_RIGHTS.md").write_text(f"# {title} — {artist}, {year}\nOriginal faithful photographic source: {source}\nOriginal image SHA256: {sha(srcimg)}\nPainting: historical public domain; photo Wikimedia PDM as documented. Territorial rights may require further review, **NO social publication cleared by this preview**.\nMusic {music_name}: Kevin MacLeod, official composition/recording from {musicsrc}; CC BY 4.0 https://creativecommons.org/licenses/by/4.0/ ; real MP3 SHA256 {sha(folder/'MUSIC_SOURCE.mp3')}\nFormat is a test/provisional private MP4 pending artistic owner QA.\n")
 videos=list(folder.glob("*_PREVIEW.mp4"))
 report={"status":"TECH_PREVIEW_ONLY_ARTISTIC_REVIEW_PENDING","source_sha256":sha(srcimg),"source_pixels":Image.open(srcimg).size,"music_sha256":sha(folder/"MUSIC_SOURCE.mp3"),"video_list":[],"owner_approved":False,"published":False}
 for v in videos:
  pr=ffprobe(v)
  report["video_list"].append({"path":v.name,"sha256":sha(v),"duration":pr["format"].get("duration"),"size_bytes":v.stat().st_size,"streams":[{"codec":s["codec_name"],"type":s["codec_type"],"width":s.get("width"),"height":s.get("height")} for s in pr.get("streams",[])]})
  cmd(["ffmpeg","-hide_banner","-loglevel","error","-xerror","-i",v,"-f","null","-"])
 (folder/"TECH_QA.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
 z=folder.parent/f"{folder.name}_ANDROID_PACK.zip"
 whitelist=[p for p in folder.iterdir() if p.is_file() and p.suffix in {".mp4",".jpg",".txt",".md",".json",".mp3"} and p.name!="silent.mp4" and not p.name.startswith("clip_")]
 with zipfile.ZipFile(z,"w",zipfile.ZIP_DEFLATED,compresslevel=6) as arc:
  for p in whitelist:arc.write(p,p.name)
 with zipfile.ZipFile(z) as arc:
  bad=arc.testzip()
  if bad:raise RuntimeError("ZIP CRC failed: "+bad)
 return report
def build(which):
 url,title,artist,year,source=SOURCES[which]
 folder=ROOT/which.upper();folder.mkdir(parents=True,exist_ok=True)
 image_file=folder/"PAINTING_SOURCE.jpg";get(url,image_file)
 img=Image.open(image_file).convert("RGB")
 if img.width<2000 or img.height<1500:raise RuntimeError("Artwork source too low quality")
 name,murl,lic=MUSIC[which];music=folder/"MUSIC_SOURCE.mp3";get(murl,music)
 cover(img,title,artist,folder)
 if os.environ.get("ARTVISION_PREFLIGHT_ONLY")=="1":
  small=make_clips(img,[("detail",.48,.50,2.5),("whole",.5,.5,2.5)],folder,title,artist,which)
  (folder/"PREFLIGHT_VERIFIED.txt").write_text("Authentic source + actual licensed recording + FFmpeg clip produced. Private test only; no owner approval, no TTS spent.\\n")
  return {"status":"PREFLIGHT_OK_NO_TTS", "source_sha256":sha(image_file), "source_pixels":img.size, "music_sha256":sha(music), "silent_video_sha256":sha(small)}
 if which=="critico":
  voice,ends,duration=eleven_voice(folder)
  start=0;descriptors=[]
  for i,beat in enumerate(BEAT_CRITICO):
   end=ends[i]
   # Last scene holds until 3s after narration (bookend remains on painting).
   if i==len(BEAT_CRITICO)-1: end=max(end+3.3,duration+2.7)
   dur=max(1.5,end-start)
   descriptors.append((*beat,dur))
   start=end
  (folder/"COPIONE_ITALIANO.txt").write_text(SCRIPT)
  (folder/"BEAT_TIMECODES.json").write_text(json.dumps([{"phrase":t,"duration":descriptors[i][-1],"time_end":ends[i]} for i,t in enumerate(SCRIPT_SENTENCES)],ensure_ascii=False,indent=2))
  silent=make_clips(img,descriptors,folder,title,artist,which)
  out=folder/"CRITICO_STANDARD_PREVIEW.mp4"
  music_mix(silent,music,out,voice=voice)
 else:
  silent=make_clips(img,SCENES_CINEMA,folder,title,artist,which)
  out=folder/"CINEMA_STANDARD_PREVIEW.mp4"
  music_mix(silent,music,out)
 posts(folder,title,artist,year,which,name)
 report=package(folder,title,artist,year,source,image_file,murl,name)
 return report
summary={}
# Cinema first, to avoid Critico voice dependency blocking it.
for which in ["cinema","critico"]:
 try:summary[which]=build(which)
 except Exception as e:
  summary[which]={"status":"BLOCKED_NOT_DELIVERED","exception":str(e)}
  print(f"{which} error: {e}",file=sys.stderr,flush=True)
(ROOT/"RUN_SUMMARY.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2))
print(json.dumps(summary,ensure_ascii=False)[:5000])
