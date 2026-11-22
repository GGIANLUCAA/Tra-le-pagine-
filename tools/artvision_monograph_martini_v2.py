#!/usr/bin/env python3
"""ArtVision 19 artisti: Alberto Martini social monograph, private QA-only render.
Reuses existing verified source loader, sound library, encoding and full-decode.
"""
import hashlib, json, sys, zipfile, subprocess
from pathlib import Path
from PIL import Image, ImageOps

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
import artvision_monograph_renderer_v1 as core

CONFIG_PATH=ROOT/"config/artvision_monograph_martini_20261122.json"
C=json.loads(CONFIG_PATH.read_text(encoding="utf8"))
core.OUT=ROOT/"output/artvision-monograph-martini"
core.OUT.mkdir(parents=True,exist_ok=True)
OUT=core.OUT
TITLE=C["episode"]; ARTIST=C["artist"]

def source_panels(assets):
    entries=[]
    for i,(source,asset) in enumerate(zip(C["sources"],assets)):
        dest=OUT/f"panel_{i:02d}.png"
        heading=TITLE if i==0 else source["title"]
        core.art_frame(asset[0], heading, ARTIST, portrait=(i==0)).save(dest,optimize=True)
        entries.append((dest,source["seconds"]))
    ending=OUT/"panel_ending.png"
    core.art_frame(assets[-1][0], TITLE, ARTIST).save(ending,optimize=True)
    entries.append((ending,C["ending_seconds"]))
    return entries

def select_music(seconds):
    sys.path.insert(0,str(ROOT/"src"))
    from artvision_music_selector_v330 import select_music,acquire_recording,load_catalog
    result=select_music(title=TITLE,artist=ARTIST,moods=["mysterious","noir","somber"],
        pinned_track_id=C["soundtrack"]["track_id"],duration=seconds,catalog=load_catalog())
    recording,proof=acquire_recording(result["selected"],OUT/"music")
    if proof.get("license")!="CC BY 4.0" or proof.get("sha256")!=core.sha(recording):
        raise ValueError("Missing proven recording SHA256 / license")
    return recording,proof

core.select_soundtrack=select_music

def package(assets,panels,video,music,probe):
    # The artwork at the end stays in frame; same title + artist bookends.
    main=Image.open(panels[2][0]).convert("RGB")
    main.save(OUT/"COVER_9x16.jpg",quality=94)
    ImageOps.fit(main,(1080,1350),method=Image.Resampling.LANCZOS).save(OUT/"COVER_4x5.jpg",quality=94)
    source_proofs=[p for _,p in assets]
    source_lines="\n".join(f"{i+1}. {a['title']}\n  {a['source_page']}\n  Binary: {a['binary_url']}\n  SHA256: {a['sha256']}\n  License: {a['license']}\n" for i,a in enumerate(source_proofs))
    text=f"""ArtVision — Alberto Martini — private review, not public release.
Authentic 1928 self-portrait and 1907–08 Edgar Allan Poe original illustrations.
Each artwork's individual Wikimedia Commons page checked before render; reproduction SHA256 documented.
WARNING: US/other-territory copyright claims may differ from Italy's public-domain status.
Do not distribute commercially until counsel/editor verifies target territories and image source rights.
No synthetic artwork, no fictional biographies, no automatic publication.
Soundtrack: {music.get('credit','Kevin MacLeod — Evening Fall (Piano); CC BY 4.0 attribution required')}
Licenza soundtrack: https://creativecommons.org/licenses/by/4.0/
"""
    (OUT/"CREDITS_AND_RIGHTS.txt").write_text(text+source_lines,encoding="utf8")
    social={
       "Instagram":"Alberto Martini disegnava quello che gli altri avevano paura di guardare. Un viaggio nelle sue visioni ispirate a Edgar Allan Poe. #ArtVision #AlbertoMartini #Arte",
       "TikTok":"Qualcuno disegnava gli incubi prima del cinema horror. Alberto Martini e i mondi di Poe. #ArtVision #Arte",
       "Facebook":"Le immagini possono raccontare il terrore senza una parola. Alberto Martini: un mondo di linee, ombre e immaginazione.",
       "YouTube Shorts":"Alberto Martini — The Art of the Unseen | ArtVision #Shorts #ArtHistory"
    }
    (OUT/"SOCIAL_4_PLATFORM.txt").write_text("\n\n".join(k+": "+v for k,v in social.items()),encoding="utf8")
    qa={
       "artist":ARTIST,"status":"TECH_QA_PASS_ARTISTIC_AND_TERRITORIAL_RIGHTS_REVIEW_PENDING",
       "duration":float(probe["format"]["duration"]),
       "sources":source_proofs,"music":music,"sha256_video":core.sha(video),
       "bytes_video":video.stat().st_size,"full_decode":"PASS",
       "resolution":[core.WIDTH,core.HEIGHT],"published":False,
       "intro_title":TITLE,"outro_title":TITLE,
       "cover":"COVER_9x16.jpg"
    }
    (OUT/"QA_AND_CHECKSUMS.json").write_text(json.dumps(qa,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    z=OUT/"ARTVISION_MARTINI_SOCIAL_REVIEW_COMPLETE.zip"
    files=[video,OUT/"COVER_9x16.jpg",OUT/"COVER_4x5.jpg",OUT/"SOCIAL_4_PLATFORM.txt",OUT/"CREDITS_AND_RIGHTS.txt",OUT/"QA_AND_CHECKSUMS.json"]
    with zipfile.ZipFile(z,"w",zipfile.ZIP_DEFLATED) as arc:
        for file in files:arc.write(file,file.name)
    with zipfile.ZipFile(z) as arc:
        if arc.testzip():raise RuntimeError("Zip CRC failed")
    print(json.dumps({"status":qa["status"],"video":str(video),"mp4_sha256":core.sha(video),"zip":str(z),"zip_sha256":core.sha(z)},indent=2))

def main():
    assert C["approved_for_private_render"] and not C["publish"]
    assert C["artist"]=="Alberto Martini" and len(C["sources"])>=5
    source_assets=[core.load_artwork(entry,i) for i,entry in enumerate(C["sources"])]
    panels=source_panels(source_assets)
    v, music,probe=core.render(C,panels)
    target=OUT/"ARTVISION_ALBERTO_MARTINI_SOCIAL_V2.mp4"
    v.rename(target)
    package(source_assets,panels,target,music,probe)

if __name__=="__main__":
    main()
