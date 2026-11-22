#!/usr/bin/env python3
"""One NEW private ArtVision Cinema Standard: Giovanni di Paolo, Met 1975.1.31.
No TTS, no paid APIs, no auto-publication. Original painting + licensed music.
"""
from __future__ import annotations
import hashlib, io, json, os, subprocess, time, zipfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
import requests

OUT=Path("output/artvision_owner29_giovanni_creation_cinema")
OUT.mkdir(parents=True,exist_ok=True)
TITLE="The Creation of the World and the Expulsion from Paradise"
ARTIST="Giovanni di Paolo"
SLUG="giovanni_di_paolo_creation_cinema_standard_owner29"
MET="https://www.metmuseum.org/art/collection/search/458971"
MET_API="https://collectionapi.metmuseum.org/public/collection/v1/objects/458971"
ART_URLS=[
 # Public-domain exact object mirrors, not crop/detail pages. Wikimedia can rate-limit.
 "https://commons.wikimedia.org/wiki/Special:Redirect/file/The_Creation_of_the_World_and_the_Expulsion_from_Paradise_MET_1975_1.31.jpg",
 "https://commons.wikimedia.org/wiki/Special:Redirect/file/Giovanni_di_Paolo_(Giovanni_di_Paolo_di_Grazia)_(Italian,_Udine_1487%E2%80%931564_Rome)_-_The_Creation_of_the_World_and_the_Expulsion_from_Paradise_-_Google_Art_Project_digitally_repaired.jpg"
]
MUSIC_URLS=[
 "https://upload.wikimedia.org/wikipedia/commons/4/49/The_Descent_by_Kevin_MacLeod.ogg",
 "https://incompetech.com/music/royalty-free/mp3-royaltyfree/The%20Descent.mp3"
]
W,H,FPS=1080,1920,30
DUR=7.0
CROSS=0.60
N=6
TOTAL=round(N*DUR-(N-1)*CROSS,2)
HEADERS={"User-Agent":"ArtVisionMuseumSources/1.0 (private artwork rights-check; contact via Github GGIANLUCAA/Tra-le-pagine-)","Accept":"image/jpeg,image/*;q=0.9,audio/ogg,audio/*;q=0.8,*/*;q=0.5"}

def sha(b): return hashlib.sha256(b).hexdigest()
def run(args):
    p=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    if p.returncode: raise RuntimeError("COMMAND_FAILED "+str(args[:6])+"\n"+p.stderr[-3000:])
    return p.stdout
def download(urls, output, verifier):
    errors=[]
    for url in urls:
        try:
            resp=requests.get(url,headers=HEADERS,timeout=45)
            resp.raise_for_status()
            content=resp.content
            verifier(content)
            output.write_bytes(content)
            return {"url":url,"sha256":sha(content),"bytes":len(content)}
        except Exception as ex:
            errors.append(url+" "+str(ex)[:180])
            time.sleep(1.5)
    raise RuntimeError("NO_LICENSED_SOURCE_RECOVERABLE: "+" | ".join(errors))
def check_image(b):
    if len(b)<150000:raise ValueError("image too small")
    im=Image.open(io.BytesIO(b));im.load()
    if im.width<2000 or im.height<1800:raise ValueError("source below HD minimum 2000x1800; do not upscale as native detail")
    if im.format!="JPEG":raise ValueError("expected photographic JPEG")

def museum_photo_candidates():
    """Discover authentic object-image URL rather than guessing unstable DT codes."""
    try:
        r=requests.get(MET_API,headers=HEADERS,timeout=20)
        r.raise_for_status()
        j=r.json()
        assert j.get("objectID")==458971, "Wrong museum object"
        assert j.get("isPublicDomain") is True, "Museum has not cleared object for Open Access"
        photo=j.get("primaryImage")
        if not photo:raise RuntimeError("Met API has no primaryImage")
        print("MET_API_OBJECT_VERIFIED",j.get("objectID"),j.get("title"),flush=True)
        return [photo]+ART_URLS, {"met_api":MET_API,"primary_image":photo,"is_public_domain":True}
    except Exception as ex:
        print("MET_API_UNAVAILABLE_TRY_DOCUMENTED_CC0_MIRRORS",str(ex)[:250],flush=True)
        return ART_URLS, {"met_api":MET_API,"primary_image":None,"is_public_domain":None}
def check_music(b):
    if len(b)<500000:raise ValueError("audio too small")
    if not (b.startswith(b"OggS") or b.startswith(b"ID3") or b[:1]==b"\xff"):
        raise ValueError("not verified OGG/MP3 music")
def facefont(size):
    candidates=["/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf","/usr/share/fonts/truetype/liberation2/LiberationSerif-Regular.ttf"]
    for f in candidates:
        if Path(f).exists():return ImageFont.truetype(f,size)
    return ImageFont.load_default()
def cover_img(im, finale=False):
    bg=ImageOps.fit(im,(W,H),method=Image.Resampling.LANCZOS,centering=(0.5,0.45)).filter(ImageFilter.GaussianBlur(55))
    bg=Image.blend(bg,Image.new("RGB",(W,H),(9,13,28)),0.76)
    # Entire source painting is visible, not distorted.
    painting=ImageOps.contain(im,(920,895),method=Image.Resampling.LANCZOS)
    px=(W-painting.width)//2;py=220+(895-painting.height)//2
    bg.paste(painting,(px,py))
    d=ImageDraw.Draw(bg)
    d.line((135,1128,945,1128),fill=(182,152,93),width=2)
    lines=["THE CREATION OF THE WORLD","AND THE EXPULSION","FROM PARADISE"]
    y=1150
    allboxes=[]
    for line in lines:
        f=facefont(40)
        while d.textbbox((0,0),line,font=f,stroke_width=1)[2]>820 and f.size>25:
            f=facefont(f.size-1)
        bb=d.textbbox((0,0),line,font=f,stroke_width=1)
        width=bb[2]-bb[0]
        x=(W-width)//2
        d.text((x,y),line,font=f,fill=(235,226,202),stroke_width=1,stroke_fill=(14,14,21))
        allboxes.append((x,y,x+width,y+bb[3]-bb[1]))
        y+=65
    f=facefont(33)
    artist="GIOVANNI DI PAOLO"
    bb=d.textbbox((0,0),artist,font=f)
    x=(W-(bb[2]-bb[0]))//2
    y=1390
    d.text((x,y),artist,font=f,fill=(193,167,107))
    allboxes.append((x,y,x+bb[2]-bb[0],y+bb[3]-bb[1]))
    assert all(129<=x1 and x2<=951 and 1056<=y1 and y2<=1468 for x1,y1,x2,y2 in allboxes),allboxes
    return bg,allboxes
def detail(im,focus):
    # Focus positions are genuine photographic crops; no new painted content.
    iw,ih=im.size
    centers=[(.29,.52),(.18,.20),(.74,.48),(.55,.64)]
    sizes=[(.56,.88),(.42,.66),(.45,.84),(.50,.85)]
    idx=focus-1
    cx,cy=centers[idx]
    fw,fh=sizes[idx]
    cropw=int(iw*fw);croph=int(ih*fh)
    l=min(max(int(cx*iw-cropw/2),0),iw-cropw)
    t=min(max(int(cy*ih-croph/2),0),ih-croph)
    detail=im.crop((l,t,l+cropw,t+croph))
    # authentic detail in vertical frame; no AI additions or aspect distortion
    frame=ImageOps.fit(detail,(W,H),method=Image.Resampling.LANCZOS,centering=(0.5,0.5))
    return frame
def main():
    source=(OUT/"museum_original.jpg")
    candidates,museum_meta=museum_photo_candidates()
    smeta=download(candidates,source,check_image)
    img=Image.open(source).convert("RGB")
    smeta.update({"width":img.width,"height":img.height,"museum":"Metropolitan Museum of Art","accession":"1975.1.31","license":"CC0 1.0 Metropolitan Museum Open Access (verify exact mirror attribution)","official":MET,"museum_api":museum_meta,"restored_if_google_art_mirror":"digitally_repaired" in smeta["url"]})
    soundtrack=OUT/"music_original.ogg"
    mmeta=download(MUSIC_URLS,soundtrack,check_music)
    mmeta.update({"artist":"Kevin MacLeod","title":"The Descent","license":"CC BY 4.0, credit required","license_url":"https://creativecommons.org/licenses/by/4.0/","source_page":"https://commons.wikimedia.org/wiki/File:The_Descent_by_Kevin_MacLeod.ogg","adaptation":"Excerpt shortened, fade-in/out and gain adjusted"})
    scenes=[]
    title_boxes=[]
    for i in range(N):
        if i in (0,N-1):
            frame,boxes=cover_img(img,finale=i==N-1)
            title_boxes.append({"scene":i,"boxes":boxes})
        else:frame=detail(img,i)
        p=OUT/f"scene_{i}.jpg";frame.save(p,quality=96,subsampling=0)
        scenes.append(p)
    cover=OUT/"COVER_GIOVANNI_DI_PAOLO_CREATION.jpg"
    Image.open(scenes[0]).save(cover,quality=96,subsampling=0)
    # gentle zoom within the original image, not artificial movement of figures
    cmd=["ffmpeg","-hide_banner","-loglevel","error","-y"]
    for p in scenes:cmd+=["-loop","1","-framerate","1","-i",str(p)]
    cmd+=["-i",str(soundtrack)]
    filt=[]
    for i in range(N):
        direction="zoom+0.00016" if i%2==0 else "zoom+0.00012"
        filt.append(f"[{i}:v]zoompan=z='min({direction},1.055)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={int(DUR*FPS)}:s={W}x{H}:fps={FPS},trim=duration={DUR},setpts=PTS-STARTPTS,format=yuv420p[v{i}]")
    chain="v0"
    for i in range(1,N):
        label=f"f{i}"
        offset=round(i*(DUR-CROSS),2)
        filt.append(f"[{chain}][v{i}]xfade=transition=fade:duration={CROSS}:offset={offset}[{label}]")
        chain=label
    fade_out=round(TOTAL-2.2,2)
    filt.append(f"[{N}:a]atrim=duration={TOTAL},asetpts=PTS-STARTPTS,volume=0.64,afade=t=in:st=0:d=1.1,afade=t=out:st={fade_out}:d=2.2[a]")
    video=OUT/"GIOVANNI_DI_PAOLO_CREATION_CINEMA_STANDARD_FULLHD.mp4"
    cmd+=["-filter_complex",";".join(filt),"-map",f"[{chain}]","-map","[a]","-c:v","libx264","-preset","medium","-crf","19","-pix_fmt","yuv420p","-r",str(FPS),"-c:a","aac","-b:a","160k","-movflags","+faststart","-t",str(TOTAL),str(video)]
    run(cmd)
    probe=json.loads(run(["ffprobe","-v","error","-show_format","-show_streams","-of","json",str(video)]))
    streams=probe["streams"]
    assert any(s["codec_type"]=="video" and s["codec_name"]=="h264" and s["width"]==1080 and s["height"]==1920 for s in streams)
    assert any(s["codec_type"]=="audio" and s["codec_name"]=="aac" for s in streams)
    assert abs(float(probe["format"]["duration"])-TOTAL)<0.4
    run(["ffmpeg","-v","error","-xerror","-i",str(video),"-f","null","-"])
    # Real rendered screenshots for later human/art QA
    screenshots=[]
    for sec in [0.2,4,9,16,24,31,round(TOTAL-2,1)]:
        p=OUT/f"QA_AT_{str(sec).replace('.','_')}.jpg"
        run(["ffmpeg","-v","error","-y","-ss",str(sec),"-i",str(video),"-frames:v","1",str(p)])
        assert p.stat().st_size>3000
        screenshots.append(p.name)
    credits=f"""ARTVISION · PRIVATE REVIEW ONLY
{TITLE} — {ARTIST}, c. 1445
Metropolitan Museum of Art, Robert Lehman Collection, 1975.1.31.
Art photo: {smeta['url']} (CC0 1.0, Met Open Access)
Music: "The Descent" — Kevin MacLeod (incompetech.com), CC BY 4.0.
https://creativecommons.org/licenses/by/4.0/
Music excerpt was edited (length, fade, volume).
Source image SHA256: {smeta['sha256']}
Music source SHA256: {mmeta['sha256']}
No AI imagery or paid API call; subjects stay pictorially static.
"""
    (OUT/"CREDITI_FONTI_DIRITTI.txt").write_text(credits,encoding="utf-8")
    posts={
      "Facebook":"Un universo intero dentro un dipinto del Quattrocento. A sinistra, il cosmo ordinato in cerchi; a destra, un paradiso che si chiude. Giovanni di Paolo, circa 1445. #ArtVision #StoriaDellArte",
      "Instagram":"Il cielo aveva una forma. E il Paradiso un confine. Due mondi, un solo dipinto. Giovanni di Paolo — The Creation of the World and the Expulsion from Paradise. #ArtVision #Arte",
      "TikTok":"Quanti mondi riesci a vedere in questo unico quadro del 1445? Guarda il cosmo a sinistra. Poi guarda cosa accade a destra. #Arte #ArtVision",
      "YouTube":"Giovanni di Paolo (c. 1445): un universo di sfere e la cacciata dall'Eden. Cinema d'arte con riproduzione originale CC0 del Metropolitan Museum. #ArtVision #Shorts"
    }
    for platform in posts:
        posts[platform]+='\n\nMusica: "The Descent" — Kevin MacLeod (incompetech.com), CC BY 4.0 https://creativecommons.org/licenses/by/4.0/ (estratto modificato).'
    (OUT/"QUATTRO_POST_SOCIAL.json").write_text(json.dumps(posts,ensure_ascii=False,indent=2),encoding="utf-8")
    manifest={"status":"TECH_QA_PASS_ARTISTIC_REVIEW_PENDING_PRIVATE_ONLY","title":TITLE,"artist":ARTIST,"variant":"cinema_standard","rendered_new_mp4_count":1,"music_license":mmeta,"image_license":smeta,"duration_seconds":TOTAL,"output_mp4_sha256":sha(video.read_bytes()),"output_bytes":video.stat().st_size,"codec":"H264/AAC","resolution":"1080x1920","fps":FPS,"full_decode":"PASS","cover":cover.name,"cover_sha256":sha(cover.read_bytes()),"safe_title_boxes":title_boxes,"screen_capture_files":screenshots,"paid_apis_used":0,"published":False,"owner_art_review":"PENDING"}
    (OUT/"QA_MANIFEST.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
    package=OUT/"GIOVANNI_DI_PAOLO_CREATION_ANDROID_COMPLETO.zip"
    with zipfile.ZipFile(package,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=2) as z:
        for file in [video,cover,OUT/"QA_MANIFEST.json",OUT/"QUATTRO_POST_SOCIAL.json",OUT/"CREDITI_FONTI_DIRITTI.txt"]:
            z.write(file,arcname=file.name)
    with zipfile.ZipFile(package) as z:
        assert z.testzip() is None and video.name in z.namelist()
    manifest["zip_sha256"]=sha(package.read_bytes())
    manifest["zip_crc"]="PASS"
    (OUT/"QA_MANIFEST.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
    # checkpoint intended for repository sync in separate workflow step
    checkpoint={"schema":"artvision-single-new-cinema-source-and-render-v1","title":TITLE,"artist":ARTIST,
                "owner_selection":"research/artvision_owner_selected_29_critico_future_20261122.json",
                "slot":"cinema_standard","status":"TECH_QA_PASS_ARTISTIC_PENDING","qa":manifest,
                "not_a_new_critico":True,"published":False}
    (OUT/"CHECKPOINT.json").write_text(json.dumps(checkpoint,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("REAL_NEW_MP4_OK",video.name,video.stat().st_size,manifest["output_mp4_sha256"],"ANDROID_ZIP",package.name,flush=True)
if __name__=="__main__":
    main()
