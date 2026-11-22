#!/usr/bin/env python3
"""ArtVision V360: five NEW owner-authorized Open Access artworks, private review only.
Five distinct critical VISUAL shorts (Italian on-screen analysis, NOT TTS).
No paid APIs, no social publishing, no historic master updates.
All original images MUST come from CMA's original binary with CC0 + hash + pixels.
"""
from __future__ import annotations
import hashlib, io, json, math, re, subprocess, sys, textwrap, urllib.parse, urllib.request, zipfile
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw, ImageFont, ImageFilter

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"output"/"artvision-five-new-open-access-v360"
sys.path.insert(0,str(ROOT/"src"))
from artvision_music_selector_v330 import load_catalog, select_music, acquire_recording, credit

WORKS={
 "ghost_story": {
  "title":"The Ghost Story","artist":"Walter MacEwen","year":"1887","accession":"1923.416",
  "query":"The Ghost Story","moods":["ghostly","mysterious","reflective"],
  "hooks":["UNA STORIA DI FANTASMI","Ma qui nessun fantasma si vede."],
  "captions":[
   "La paura è già nella stanza, ma il fantasma non compare.",
   "Una donna parla, le altre ascoltano senza distrarsi.",
   "Una bambina stringe la bambola: la storia è diventata vera per lei.",
   "La luce entra dalle finestre. Il mistero nasce tra persone comuni.",
   "MacEwen non dipinge lo spettro. Dipinge il momento in cui lo immaginiamo.",
  ],
  "post":"Il fantasma non si vede. Eppure tutti sembrano averlo davanti. È questa la trovata di Walter MacEwen.",
  "zones":[(0,0,1,1),(.02,.12,.66,.91),(.26,.14,.95,.87),(.46,.16,.98,.93),(.05,.19,.71,.93)]
 },
 "sophonisba":{
  "title":"The Death of Sophonisba","artist":"attributed to Pierre Guérin","year":"c. 1810","accession":"2008.71",
  "query":"The Death of Sophonisba","moods":["somber","grief","dark"],
  "hooks":["UN ULTIMO GESTO","E una lettera che resta a metà."],
  "captions":[
   "Una donna siede al tavolo. Il suo corpo sembra non sostenerla più.",
   "La penna è ancora tra le dita. Sta scrivendo un addio.",
   "La storia è quella di Sofonisba: sceglie il veleno invece della prigionia.",
   "Il pittore non ci mostra il momento eroico. Ci lascia con la sua fragilità.",
   "La luce piccola, sulla veste arancione, rende l'ultima attesa umana.",
  ],
  "post":"Una penna, un foglio e una scelta irreversibile: la morte di Sofonisba, nel dipinto attribuito a Pierre Guérin.",
  "zones":[(0,0,1,1),(.08,.12,.92,.89),(.10,.46,.89,.96),(.02,.10,.98,.73),(.06,.26,.92,.95)]
 },
 "twilight":{
  "title":"Twilight in the Wilderness","artist":"Frederic Edwin Church","year":"1860","accession":"1965.233",
  "query":"Twilight in the Wilderness","moods":["dramatic","mystical","somber"],
  "hooks":["IL CIELO SEMBRA BRUCIARE","Ma è soltanto il tramonto?"],
  "captions":[
   "Una luce rossa attraversa le nubi. Sotto, la terra è quasi nera.",
   "Church costruisce un paesaggio immenso senza metterci nessun eroe.",
   "Questo tramonto nasce alla vigilia della guerra civile americana.",
   "Il museo ricorda che il cielo può suggerire un incendio imminente.",
   "La bellezza resta. Ma ora quell'orizzonte ha qualcosa di inquieto.",
  ],
  "post":"Un tramonto meraviglioso, dipinto alla vigilia della Guerra civile americana. Il cielo di Frederic Edwin Church può sembrare un presagio.",
  "zones":[(0,0,1,1),(.04,.02,.88,.65),(.32,.0,1,.75),(.05,.35,.9,1),(.1,.05,.92,.94)]
 },
 "redon":{
  "title":"Below, I Saw the Vaporous Contours of a Human Form","artist":"Odilon Redon","year":"1896","accession":"1966.413.2",
  "query":"Vaporous Contours of a Human Form","moods":["eerie","ghostly","dreamlike"],
  "hooks":["UNA PRESENZA NEL BUIO","Gli occhi sono dove non guardavi."],
  "captions":[
   "Una figura pallida emerge accanto a un tavolo. Non è del tutto reale.",
   "E dal nero del fondo, due occhi sembrano fissarci.",
   "Redon realizza questa litografia per una storia di case infestate.",
   "La sua tecnica crea il terrore usando pochissime forme certe.",
   "Ci spaventa soprattutto ciò che il disegno lascia nell'ombra.",
  ],
  "post":"Una figura diafana, due occhi nel buio. Odilon Redon ci mostra quanto poco basti per immaginare un fantasma.",
  "zones":[(0,0,1,1),(.0,.15,.65,.95),(.33,.02,1,.62),(.03,.22,.96,.9),(.05,.05,.97,.94)]
 },
 "buckingham":{
  "title":"The Life of Buckingham","artist":"Augustus Leopold Egg","year":"c. 1855","accession":"2014.373",
  "query":"The Life of Buckingham","moods":["noir","dramatic","mysterious"],
  "hooks":["LA FESTA È SOLO UN TEATRO","Chi sta davvero recitando?"],
  "captions":[
   "Una tavolata affollata. Un brindisi. Tutti sembrano a proprio agio.",
   "Al centro siede Buckingham, vestito di bianco, circondato dalla corte.",
   "La scena non racconta un episodio documentato: è un'invenzione del pittore.",
   "Egg riunisce lusso, eccesso e personaggi storici in un solo sguardo.",
   "Dietro l'allegria, il quadro conserva una lieve ombra di giudizio.",
  ],
  "post":"Un banchetto di corte, una luna notturna e un duca al centro del teatro sociale. Augustus Leopold Egg inventa una scena per parlare degli eccessi.",
  "zones":[(0,0,1,1),(.02,.18,.57,.89),(.25,.06,.79,.94),(.46,.12,.98,.95),(.1,.12,.93,.96)]
 }
}

def sha(data):return hashlib.sha256(data).hexdigest()
def run(cmd,timeout=480):
 p=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True,timeout=timeout)
 if p.returncode:raise RuntimeError("FAILED "+str(cmd[:6])+"\n"+p.stderr[-1400:])
 return p.stdout

def grab(url,max_bytes=35_000_000):
 req=urllib.request.Request(url,headers={"User-Agent":"ArtVision/1.0 (OpenAccess ArtVision editorial research)","Accept":"application/json,image/jpeg,image/*;q=.9,*/*;q=.2"})
 with urllib.request.urlopen(req,timeout=60) as response:
  data=response.read(max_bytes+1)
 if not data or len(data)>max_bytes:raise ValueError("BAD_SIZE "+str(len(data)))
 return data

def origin(item,folder):
 acc=item["accession"];url="https://www.clevelandart.org/art/"+acc
 registry=json.loads((ROOT/"data"/"archivio-generale"/"opere.json").read_text())
 key=lambda v:re.sub(r"[^a-z0-9]","",(v or "").casefold())
 title=key(item["title"])
 if any(key(w.get("title"))==title for w in registry["works"]):
  raise RuntimeError("DUPLICATE_WORK_IN_ARCHIVE "+item["title"])
 q=urllib.parse.urlencode({"q":item["query"],"limit":100})
 raw=json.loads(grab("https://openaccess-api.clevelandart.org/api/artworks/?"+q,5_000_000))
 records=raw.get("data") or []
 matches=[row for row in records if str(row.get("accession_number","")).strip()==acc]
 if not matches:raise ValueError("MUSEUM_API_NO_EXACT_ACCESSION "+acc)
 m=matches[0]
 if m.get("share_license_status")!="CC0":raise ValueError("IMAGE_NOT_CC0 "+repr(m.get("share_license_status")))
 image_meta=m.get("images") or {}
 links=[]
 for k in ("print","full","web"):
  v=image_meta.get(k)
  if isinstance(v,dict) and v.get("url"):links.append(v["url"])
 links.append("https://openaccess-cdn.clevelandart.org/"+acc+"/"+acc+"_print.jpg")
 errors=[]
 for link in list(dict.fromkeys(links))[:3]:
  try:
   if not link.startswith("https://openaccess-cdn.clevelandart.org/"):raise ValueError("OFFICIAL_CDN_ONLY")
   binary=grab(link)
   if len(binary)<120000:raise ValueError("TOO_SMALL_BINARY")
   im=Image.open(io.BytesIO(binary));im.verify()
   im=Image.open(io.BytesIO(binary)).convert("RGB")
   w,h=im.size
   if min(w,h)<1600:raise ValueError("LOW_RES_PIXELS "+str(im.size))
   photo=folder/"ORIGINAL_ARTWORK.jpg";photo.write_bytes(binary)
   return im,{"museum":"The Cleveland Museum of Art","record_url":url,"museum_api_id":m.get("id"),
    "title":item["title"],"artist":item["artist"],"accession":acc,
    "source_url":link,"share_license_status":"CC0","license_url":"https://www.clevelandart.org/open-access",
    "bytes":len(binary),"sha256":sha(binary),"pixels":[w,h],
    "source_original_verified":True,"commercial_status":"PRIVATE_REVIEW_CC0_RECORD_VERIFIED_PUBLICATION_NOT_AUTHORIZED"}
  except Exception as exc:errors.append(type(exc).__name__+":"+str(exc)[:180])
 raise RuntimeError("SOURCE_QUALITY_BLOCKED: "+"; ".join(errors))

def fonts(size,bold=False):
 paths=("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf","/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf") if bold else ("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf","/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
 for path in paths:
  if Path(path).exists():return ImageFont.truetype(path,size)
 return ImageFont.load_default()

def lines(text,max_width=544,font=None):
 d=ImageDraw.Draw(Image.new("RGB",(10,10)))
 current="";ret=[]
 for word in text.split():
  trial=(current+" "+word).strip()
  if current and d.textbbox((0,0),trial,font=font)[2]>max_width:
   ret.append(current);current=word
  else:current=trial
 if current:ret.append(current)
 return ret

def plate(source,item,index,caption,rect,opening=False,closing=False):
 W,H=720,1280
 bg=ImageOps.fit(source,(W,H),method=Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(35))
 base=Image.blend(bg,Image.new("RGB",(W,H),(12,12,19)),.88)
 iw,ih=source.size;x0,y0,x1,y1=rect
 if opening or closing:rect=(0,0,1,1);x0,y0,x1,y1=rect
 part=source.crop((int(iw*x0),int(ih*y0),int(iw*x1),int(ih*y1)))
 art=ImageOps.contain(part,(666,700),Image.Resampling.LANCZOS)
 px=(W-art.width)//2;py=43+(700-art.height)//2
 dr=ImageDraw.Draw(base)
 dr.rounded_rectangle((px-7,py-7,px+art.width+7,py+art.height+7),radius=7,fill=(13,13,19),outline=(115,98,69),width=2)
 base.paste(art,(px,py))
 d=ImageDraw.Draw(base)
 d.text((W//2,22),"A R T V I S I O N  ·  C R I T I C O",font=fonts(17),fill=(207,184,139),anchor="ma")
 d.line((101,728,619,728),fill=(151,126,86),width=2)
 if opening or closing:
  title=item["title"].upper()
  if len(title)>35:
   chunks=lines(title,506,fonts(27,True))
   if len(chunks)>3:chunks=lines(title,515,fonts(22,True))
   f=fonts(27 if len(chunks)<=3 else 22,True)
  else:chunks=lines(title,515,fonts(34,True));f=fonts(34,True)
  if len(chunks)>3:raise ValueError("TITLE_SAFEZONE_FAIL "+title)
  start=758-(len(chunks)-1)*22
  for j,chunk in enumerate(chunks):d.text((W//2,start+j*48),chunk,font=f,fill=(247,236,211),anchor="mm",stroke_width=1,stroke_fill=(9,9,12))
  d.text((W//2,920),item["artist"],font=fonts(24),fill=(211,187,145),anchor="mm")
 else:
  bits=lines(caption,535,fonts(29))
  if len(bits)>4:bits=lines(caption,540,fonts(25))
  if len(bits)>4:raise ValueError("CAPTION_SAFEZONE_FAIL "+caption)
  st=766-(len(bits)-1)*14
  for j,bit in enumerate(bits):
   d.text((W//2,st+j*45),bit,font=fonts(29 if len(bits)<=4 else 25),fill=(249,238,214),anchor="mm",stroke_width=1,stroke_fill=(11,11,15))
 d.text((W//2,1018),item["artist"]+" · "+item["year"],font=fonts(19),fill=(171,162,149),anchor="mm")
 d.text((W//2,1072),"CLEVELAND MUSEUM OF ART · CC0",font=fonts(16),fill=(154,156,150),anchor="mm")
 return base

def film(item,folder,original,proof):
 idd=next(k for k,v in WORKS.items() if v is item)
 mood=item["moods"]
 sel=select_music(title=item["title"],artist=item["artist"],moods=mood,catalog=load_catalog(),duration=43)
 track_candidates=[sel["selected"]]+sel["alternates"]
 music=None;mp=None;muserrors=[]
 for track in track_candidates:
  try:music,mp=acquire_recording(track);break
  except Exception as e:muserrors.append(str(e)[:250])
 if music is None:raise RuntimeError("MUSIC_V330_UNAVAILABLE "+repr(muserrors))
 (folder/"SOURCE_AND_RIGHTS.json").write_text(json.dumps(proof,indent=2,ensure_ascii=False))
 (folder/"MUSIC_RIGHTS.json").write_text(json.dumps({"track":track,"binary_proof":mp,"attribution":credit(track)},indent=2,ensure_ascii=False))
 scene_dir=folder/"scenes";scene_dir.mkdir(exist_ok=True)
 clips=[];story=[];tt=0.0
 # 11 views: opener, 9 organically chosen visual exploration shots, whole-art closing
 plan=[(0,4.0,"",True,False)]
 for n in range(9):
  caption=item["captions"][min(4,n//2)]
  z=item["zones"][(n+1)%len(item["zones"])]
  plan.append((n+1,3.7+(n%3)*.25,caption,False,False))
 plan.append((10,4.2,"",False,True))
 for n,secs,cap,isopen,isclose in plan:
  rect=item["zones"][n%len(item["zones"])]
  still=plate(original,item,n,cap,rect,isopen,isclose)
  jpeg=scene_dir/("scene_%02d.jpg"%n);still.save(jpeg,quality=93,subsampling=0)
  if n==0:
   still.save(folder/"COVER_9x16.jpg",quality=94,subsampling=0)
   ImageOps.fit(still,(960,1200),Image.Resampling.LANCZOS).save(folder/"COVER_4x5.jpg",quality=92)
  target=scene_dir/("shot_%02d.mp4"%n);frames=round(secs*24)
  vf="zoompan=z='min(zoom+0.00038,1.035)':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=720x1280:fps=24,format=yuv420p"
  run(["ffmpeg","-hide_banner","-loglevel","error","-y","-loop","1","-framerate","24","-i",str(jpeg),
       "-vf",vf,"-frames:v",str(frames),"-an","-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p",str(target)],180)
  clips.append(target)
  story.append({"start_s":round(tt,3),"end_s":round(tt+frames/24,3),"source_crop":rect if not (isopen or isclose) else [0,0,1,1],
                "commentary_it":cap,"full_image":isopen or isclose})
  tt+=frames/24
 manifest=folder/"concat.txt"
 manifest.write_text("\n".join("file '"+str(p.resolve()).replace("'","'\\''")+"'" for p in clips)+"\n")
 silent=folder/"intermediate_silent.mp4"
 run(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","concat","-safe","0","-i",str(manifest),"-c","copy",str(silent)],180)
 dest=folder/("ARTVISION_"+idd.upper()+"_CRITICO_TESTUALE_V360.mp4")
 run(["ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(silent),"-i",str(music),
      "-filter_complex",f"[1:a]atrim=0:{tt:.3f},asetpts=PTS-STARTPTS,volume=0.16,afade=t=in:st=0:d=1.5,afade=t=out:st={tt-3.5:.3f}:d=3.5[a]",
      "-map","0:v","-map","[a]","-c:v","copy","-c:a","aac","-b:a","160k","-ar","48000","-ac","2","-movflags","+faststart","-t",f"{tt:.3f}",str(dest)],180)
 p=json.loads(run(["ffprobe","-v","error","-show_entries","format=duration,size:stream=codec_type,codec_name,width,height","-of","json",str(dest)]))
 assert any(x.get("codec_name")=="h264" and x.get("width")==720 for x in p["streams"])
 assert any(x.get("codec_name")=="aac" for x in p["streams"])
 assert 40<float(p["format"]["duration"])<48
 run(["ffmpeg","-hide_banner","-loglevel","error","-xerror","-i",str(dest),"-f","null","-"],240)
 captions=" ".join(item["captions"])
 for platform in ("INSTAGRAM","FACEBOOK","TIKTOK","YOUTUBE_SHORTS"):
  message=(item["post"]+"\n\n"+("Che dettaglio ti ha colpito?" if platform=="INSTAGRAM" else "Osserva il dipinto completo alla fine.")+
   "\n#ArtVision #Arte #ArtHistory #"+re.sub(r"[^A-Za-z]","",item["artist"].split()[-1])+
   "\n\nOpera: "+item["artist"]+", "+item["title"]+" ("+item["year"]+"), Cleveland Museum of Art, inv. "+item["accession"]+
   ". Immagine originale CMA Open Access CC0. "+credit(track))
  (folder/("POST_"+platform+".txt")).write_text(message,encoding="utf-8")
 (folder/"COMMENTO_CRITICO_ITALIANO.txt").write_text("\n".join([item["hooks"][0]]+item["captions"]),encoding="utf-8")
 (folder/"STORYBOARD.json").write_text(json.dumps(story,indent=2,ensure_ascii=False))
 zpath=folder/("ARTVISION_"+idd.upper()+"_ANDROID.zip")
 keep=[dest,folder/"COVER_9x16.jpg",folder/"COVER_4x5.jpg",folder/"SOURCE_AND_RIGHTS.json",
       folder/"MUSIC_RIGHTS.json",folder/"COMMENTO_CRITICO_ITALIANO.txt",folder/"STORYBOARD.json"]
 keep.extend(folder.glob("POST_*.txt"))
 qa={"status":"TECH_PASS_ART_REVIEW_PENDING","private_only":True,"published":False,"gold":False,
     "type":"CRITICO_VISIVO_TESTUALE_NO_TTS","voice":None,"source_photo":proof,
     "music":track,"duration":round(tt,2),"shots":len(plan),"codec":"H264/AAC","pixels":[720,1280],
     "mp4_sha256":sha(dest.read_bytes()),"mp4_bytes":dest.stat().st_size,"full_av_ffmpeg_decode":"PASS",
     "android_real_device_test":"NOT_TESTED","music_listening_review":"PENDING",
     "rights_final_commercial_and_social":"PENDING_OWNER_APPROVAL"}
 (folder/"QA_MANIFEST.json").write_text(json.dumps(qa,indent=2,ensure_ascii=False))
 keep.append(folder/"QA_MANIFEST.json")
 with zipfile.ZipFile(zpath,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=4) as z:
  for fn in keep:z.write(fn,arcname=fn.name)
 with zipfile.ZipFile(zpath) as z:
  if z.testzip():raise RuntimeError("ZIP_CRC_FAIL")
 qa["zip_sha256"]=sha(zpath.read_bytes());qa["zip_crc"]="PASS"
 (folder/"QA_MANIFEST.json").write_text(json.dumps(qa,indent=2,ensure_ascii=False))
 print("V360_COMPLETED",idd,json.dumps({"mp4_sha256":qa["mp4_sha256"],"zip_sha256":qa["zip_sha256"],"duration":qa["duration"],"source_px":proof["pixels"]}))
 # keep only deliverables + source image; no previous masters altered
 for f in clips+[silent,manifest]:f.unlink(missing_ok=True)
 for f in scene_dir.glob("*.jpg"):f.unlink()
 scene_dir.rmdir()

if __name__=="__main__":
 import argparse
 parser=argparse.ArgumentParser();parser.add_argument("--work",choices=WORKS,required=True);args=parser.parse_args()
 target=WORKS[args.work]
 folder=OUT/args.work;folder.mkdir(parents=True,exist_ok=True)
 try:
  image,source=origin(target,folder)
  film(target,folder,image,source)
 except Exception as exc:
  (folder/"BLOCKED_STATUS.json").write_text(json.dumps({"status":"NO_MP4_COMPLETED","work":args.work,"reason":str(exc)[:900],"publication":False},indent=2))
  raise
