#!/usr/bin/env python3
"""ArtVision | Odilon Redon monograph. Museum CC0 artwork only, no generated paintings.
Private-review social MP4: no automatic publication and no paid image/voice API.
"""
from __future__ import annotations
import hashlib, json, os, sys, time, urllib.parse, urllib.request, zipfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
import artvision_monograph_renderer_v1 as core
ARTIST="Odilon Redon"
EPISODE="WHERE DREAMS BECOME COLOR"
OUT=ROOT/"output/artvision-redon-monograph"
OUT.mkdir(parents=True,exist_ok=True)
core.OUT=OUT
SOURCES=[]
HEADERS={"User-Agent":"ArtVision Artist Stories/1.0 (open-access noncommercial preview; https://github.com/GGIANLUCAA/Tra-le-pagine-)"}
def get(url, limit=25000000):
    last=None
    for attempt in range(2):
        try:
            req=urllib.request.Request(url,headers=HEADERS)
            with urllib.request.urlopen(req,timeout=45) as r:
                if r.status!=200:raise RuntimeError("HTTP "+str(r.status))
                data=r.read(limit+1)
            if len(data)>limit:raise ValueError("Too many bytes")
            return data
        except Exception as e:
            last=e
            time.sleep(2+attempt*3)
    raise RuntimeError(f"Download failed {url}: {last}")
def museum_records():
    out=[]
    api="https://openaccess-api.clevelandart.org/api/artworks/"
    for q in ("?artists=Odilon%20Redon&limit=100&has_image=1","?q=Odilon%20Redon&limit=100&has_image=1"):
        try:
            j=json.loads(get(api+q,10000000))
            for d in j.get("data",[]):
                who=" ".join(str(x.get("description",""))+" "+str(x.get("name","")) for x in d.get("creators",[]))
                if "Odilon Redon" not in who:continue
                if d.get("share_license_status")!="CC0":continue
                img=d.get("images") or {}
                image=(img.get("print") or img.get("web") or {}).get("url")
                if image:
                    out.append(dict(museum="Cleveland Museum of Art",id=d.get("id"),
                      title=d.get("title","Untitled"),date=d.get("creation_date"),
                      creator=who,license="CC0",source_page=d.get("url") or f"https://www.clevelandart.org/art/{d.get('accession_number')}",
                      image_url=image,kind=d.get("technique","")))
            if len({a["id"] for a in out})>=7:break
        except Exception as e:print("Cleveland route warning",str(e),flush=True)
    # Independent fallback: Open Access Art Institute of Chicago 2D works, verified is_public_domain.
    if len({a["id"] for a in out})<6:
        try:
            url="https://api.artic.edu/api/v1/artworks/search?q=Odilon%20Redon&limit=100&fields=id,title,artist_display,date_display,image_id,is_public_domain,artwork_type_title"
            j=json.loads(get(url,10000000))
            for d in j.get("data",[]):
                if "Odilon Redon" not in str(d.get("artist_display","")):continue
                if d.get("is_public_domain") is not True or not d.get("image_id"):continue
                image="https://www.artic.edu/iiif/2/"+d["image_id"]+"/full/1200,/0/default.jpg"
                out.append(dict(museum="Art Institute of Chicago",id=d["id"],
                    title=d.get("title","Untitled"),date=d.get("date_display"),
                    creator=d.get("artist_display"),license="CC0 (AIC public-domain reproduction)",
                    source_page=f"https://www.artic.edu/artworks/{d['id']}",image_url=image,
                    kind=d.get("artwork_type_title","")))
        except Exception as e:print("AIC route warning",str(e),flush=True)
    seen=set(); unique=[]
    for x in out:
        k=(x["museum"],x["id"])
        if k not in seen:seen.add(k);unique.append(x)
    return unique

def verified_assets():
    recs=museum_records()
    print("RECORDS_OPEN_ACCESS",len(recs),flush=True)
    if len(recs)<6:raise RuntimeError("Preflight STOP: fewer than six artist-attributed, CC0 artworks with museum URLs")
    # Give priority to varied paintings/drawings; avoid multiple catalogue copies of the same piece.
    ordered=sorted(recs,key=lambda r:(
        0 if any(w in str(r["title"]).lower() for w in ["flower","vase","spirit","angel","eye","apollo","dream","butterfly","head"]) else 1,
        str(r["title"])))
    seen_titles=set(); picked=[]
    for x in ordered:
        normalized=str(x["title"]).lower().strip()
        if normalized in seen_titles:continue
        seen_titles.add(normalized)
        try:
            path=OUT/f"source_{len(picked):02d}.img"
            data=get(x["image_url"],35000000)
            if len(data)<30000:raise ValueError("Image too small in bytes")
            path.write_bytes(data)
            with Image.open(path) as im: im.verify()
            with Image.open(path) as im:
                w,h=im.size
                if min(w,h)<650:raise ValueError(f"Image too small in pixels: {w}x{h}")
                fmt=im.format
            x.update(source_sha256=core.sha(path),source_bytes=path.stat().st_size,
                source_resolution=[w,h],source_encoding=fmt)
            picked.append((path,x))
            print("VERIFIED",x["title"],w,h,x["museum"],flush=True)
            if len(picked)>=7:break
        except Exception as e:print("SKIP_ASSET",x["title"],str(e),flush=True)
    if len(picked)<5:raise RuntimeError("Insufficient verified real artist images; no fake fill or rerender")
    return picked

def font(size,bold=False):
    p="/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
    return ImageFont.truetype(p,size)

def frame(path,title,artist,portrait=False):
    im=Image.open(path).convert("RGB")
    bg=ImageOps.fit(im,(1080,1920),method=Image.Resampling.LANCZOS)
    bg=bg.filter(ImageFilter.GaussianBlur(45))
    bg=Image.blend(bg,Image.new("RGB",(1080,1920),(12,13,18)),.73)
    pw,ph=im.size
    scale=min(1010/pw,1360/ph)
    nw,nh=int(pw*scale),int(ph*scale)
    fg=im.resize((nw,nh),Image.Resampling.LANCZOS)
    x=(1080-nw)//2;y=max(180,(1920-nh)//2-38)
    bg.paste(fg,(x,y))
    draw=ImageDraw.Draw(bg)
    draw.line((70,99,1010,99),fill=(177,141,89),width=2)
    draw.text((72,57),"A R T V I S I O N",fill=(210,183,131),font=font(24))
    # Identical bookend treatment: English episode title + the artist, gold and warm ivory.
    bookend=title==EPISODE
    upper=EPISODE if bookend else title
    while draw.textbbox((0,0),upper,font=font(43,True))[2]>955 and len(upper)>22:
        spl=upper.split(" ")
        mid=len(spl)//2
        upper="\n".join([" ".join(spl[:mid])," ".join(spl[mid:])]);break
    if bookend:
        draw.rectangle((35,1560,1045,1810),fill=(11,13,18))
        draw.multiline_text((67,1617),upper,fill=(220,186,119),font=font(43,True),spacing=6)
        draw.text((68,1750),artist.upper(),font=font(28),fill=(244,236,220))
    else:
        draw.rectangle((30,1580,1050,1810),fill=(11,13,18))
        draw.multiline_text((66,1620),upper,fill=(238,223,194),font=font(36,True),spacing=6)
        draw.text((68,1751),artist.upper(),font=font(25),fill=(205,171,112))
    draw.line((70,1843,1010,1843),fill=(177,141,89),width=2)
    return bg

def select_music(seconds):
    sys.path.insert(0,str(ROOT/"src"))
    from artvision_music_selector_v330 import select_music,acquire_recording,load_catalog
    selected=select_music(title=EPISODE,artist=ARTIST,moods=["dreamlike","mystical","tender"],
        pinned_track_id="dreams_become_real",duration=seconds,catalog=load_catalog())
    path,proof=acquire_recording(selected["selected"],OUT/"music")
    if proof.get("license")!="CC BY 4.0" or core.sha(path)!=proof.get("sha256"):
        raise RuntimeError("Real music licensing/binary preflight failed")
    return path,proof

def main():
    with open(ROOT/"queue/artvision_monografie_19_owner_20261122.json",encoding="utf8") as f:
        queue=json.load(f)
    assert len(queue["artists"])==19 and queue["format"]["publish"] is False
    assets=verified_assets()
    core.art_frame=frame
    core.select_soundtrack=select_music
    # Entire genuine works, no newly imagined brush strokes.
    scenes=[]
    cover_artwork=assets[0][0]
    titlepanel=OUT/"scene_intro.png"
    frame(cover_artwork,EPISODE,ARTIST,True).save(titlepanel,optimize=True)
    scenes.append((titlepanel,5.0))
    for i,(p,meta) in enumerate(assets):
        panel=OUT/f"scene_work_{i:02d}.png"
        frame(p,meta["title"],ARTIST).save(panel,optimize=True)
        scenes.append((panel,8.0 if i in (0,3) else 7.0))
    final=OUT/"scene_final.png"
    frame(assets[-1][0],EPISODE,ARTIST).save(final,optimize=True)
    scenes.append((final,5.0))
    video,music,probe=core.render({"artist":ARTIST,"sources":assets},scenes)
    target=OUT/"ARTVISION_ODILON_REDON_SOCIAL_MONOGRAPH_V1.mp4"
    video.rename(target)
    Image.open(titlepanel).convert("RGB").save(OUT/"COVER_9x16.jpg",quality=94)
    ImageOps.fit(Image.open(titlepanel).convert("RGB"),(1080,1350)).save(OUT/"COVER_4x5.jpg",quality=94)
    source_proofs=[meta for _,meta in assets]
    credits={"artist":ARTIST,"license_policy":"Museum records individually flagged CC0/public-domain (check territory before publication)",
             "source_records":source_proofs,"music":music,"not_published":True}
    (OUT/"CREDITS_AND_RIGHTS.json").write_text(json.dumps(credits,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    social={
      "Instagram":"Odilon Redon trasformò i suoi sogni in immagini. Dal mistero alla luce: sette visioni che sembrano venire da un altro mondo. #ArtVision #OdilonRedon #Arte",
      "TikTok":"Queste immagini sono state create più di un secolo fa. E sembrano ancora provenire dal futuro. Odilon Redon. #ArtVision",
      "Facebook":"C'è una pittura che non descrive il mondo: ci mostra ciò che sentiamo e non sappiamo nominare. Un incontro con le opere di Odilon Redon.",
      "YouTube Shorts":"Odilon Redon — Where Dreams Become Color | ArtVision #Shorts"
    }
    (OUT/"SOCIAL_4_PLATFORM.txt").write_text("\n\n".join(k+": "+v for k,v in social.items())+"\n",encoding="utf8")
    qa={"status":"TECH_QA_PASS_ARTISTIC_REVIEW_PENDING_NO_PUBLICATION",
        "artist":ARTIST,"work_count":len(assets),"artworks":source_proofs,
        "duration_seconds":float(probe["format"]["duration"]),
        "audio":music,"full_ffmpeg_decode":"PASS","mp4":target.name,
        "mp4_sha256":core.sha(target),"mp4_bytes":target.stat().st_size,
        "render_dimensions":[1080,1920],"published":False}
    (OUT/"QA_AND_CHECKSUMS.json").write_text(json.dumps(qa,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    files=[target,OUT/"COVER_9x16.jpg",OUT/"COVER_4x5.jpg",OUT/"CREDITS_AND_RIGHTS.json",OUT/"SOCIAL_4_PLATFORM.txt",OUT/"QA_AND_CHECKSUMS.json"]
    z=OUT/"ARTVISION_ODILON_REDON_PRIVATE_REVIEW.zip"
    with zipfile.ZipFile(z,"w",zipfile.ZIP_DEFLATED) as arc:
        for p in files:arc.write(p,p.name)
    with zipfile.ZipFile(z) as arc:
        if arc.testzip():raise RuntimeError("Zip integrity failed")
    print(json.dumps({"status":qa["status"],"mp4":str(target),"zip":str(z),"mp4_sha256":qa["mp4_sha256"],"zip_sha256":core.sha(z)},indent=2))
if __name__=="__main__":
    try:main()
    except Exception as e:
        print("ARTVISION_MONOGRAPH_PREFLIGHT_OR_RENDER_STOP",repr(e),flush=True)
        raise
