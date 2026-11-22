#!/usr/bin/env python3
"""Jan Toorop ArtVision 19: true Rijksmuseum museum originals and EXACT V339/V341 owner-approved Redon V2.1 film direction.
MUST NOT publish: editorial and museum record rights clearance remain pending.
Imports existing official film director instead of generating a new graphic/slide template.
"""
from __future__ import annotations
import hashlib,json,sys,urllib.request
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from artvision_title_safe_v1 import layer as safe_title_layer,cover as safe_cover
TITLE="BETWEEN SEA AND SYMBOLS"
ARTIST="JAN TOOROP"
OUT=ROOT/"output/artvision_toorop_v1_owner_style"
MUSEUM=ROOT/"output/artvision_19_rijks_v357"

# Choose authentic, genuinely DISTINCT Rijksmuseum artworks. Never count duplicate plates as different works.
SELECT={
 "shell":"jan_04.jpg",  # The Shell Fisher: strong naturalistic opening, not falsely called a self-portrait
 "workers":"jan_05.jpg", # Mauvais salaire: social symbolism, two workers
 "women":"jan_02.jpg", # Women at the Sea: the Dutch coast as human experience
 "sea":"jan_03.jpg", # The Sea: raw light and reflection
 "allegory":"jan_08.jpg", # Allegorical Three Women in Garden: symbolic line work
 "girls":"jan_10.jpg", # Two Girls in a Landscape: stylized figures
 "knight":"jan_06.jpg", # A mounted knight, distinctly graphic
 "misty":"jan_01.jpg", # Misty Sea: spacious ending
}
ORDER=["shell","workers","women","sea","allegory","girls","knight","misty"]
# Each movement is hand-planned around a different visual subject and natural edit pace.
DIRECTION={
 "shell":[(4.6,(.52,.36,.78),(.51,.50,1.16),"true fisher and coastal light, opening on authentic painting")],
 "workers":[(6.1,(.43,.38,.74),(.60,.55,.79),"faces of two laborers and the unspoken injustice"),
            (4.5,(.60,.55,.79),(.50,.50,1.14),"the two figures together in full")],
 "women":[(6.7,(.45,.48,.68),(.56,.48,.76),"two silhouettes under the vast sea horizon"),
          (4.3,(.56,.48,.76),(.50,.50,1.30),"shore and figures viewed as one")],
 "sea":[(5.7,(.45,.40,.75),(.58,.52,.70),"the sparkling surface becomes a breathing pause")],
 "allegory":[(6.2,(.38,.49,.80),(.59,.47,.68),"symbolic figures and hand-drawn garden details"),
             (5.1,(.59,.47,.68),(.50,.50,1.26),"reveal the entire decorative composition")],
 "girls":[(6.0,(.44,.36,.86),(.50,.50,1.20),"two girls beneath the arch of an imagined wood")],
 "knight":[(5.2,(.49,.34,.75),(.54,.53,1.14),"stylized horseman and art-nouveau letterform")],
 "misty":[(6.1,(.45,.53,.74),(.50,.48,.86),"quiet wind across the coast, final emotional landing"),
          (6.5,(.50,.48,.86),(.50,.50,1.40),"return to the complete sea painting with same title and music fade")]
}
def sha(b):return hashlib.sha256(b).hexdigest()
def approved_sources(editor):
    report=json.loads((MUSEUM/"REPORT_FINAL.json").read_text(encoding="utf8"))
    row=next(x for x in report["artists"] if x.get("artist")=="Jan Toorop")
    byname={s["filename"]:s for s in row["success"]}
    selected={}
    provenance={}
    for key,filename in SELECT.items():
        if filename not in byname:raise RuntimeError("Art source not registered by original official Rijksmuseum IIIF preflight: "+filename)
        record=byname[filename]
        path=MUSEUM/"originals"/filename
        contents=path.read_bytes()
        if sha(contents)!=record["sha256"] or len(contents)!=record["bytes"]:
            raise RuntimeError("Source bytes mismatch Rijksmuseum artifact: "+filename)
        with Image.open(path) as image:
            image.verify()
        with Image.open(path) as image:
            wh=image.size
            if list(wh)!=record["downloaded_pixel_size"] or min(wh)<900:
                raise RuntimeError("Rijksmuseum source resolution mismatch")
            import numpy as np
            selected[key]=np.array(image.convert("RGB"))
        pr=dict(record)
        pr.update(key=key,kind="color" if key in ("shell","women","sea","misty") else "symbolist",
           public_release="PENDING object-level rights check even though Rijksmuseum Open Collection generally CC0")
        provenance[key]=pr
        (editor.ASSET/(key+".jpg")).write_bytes(contents)
        print("AUTHENTIC_TOOROP_MUSEUM_WORK",key,record["title"],record["downloaded_pixel_size"],flush=True)
    if len(selected)<7 or not all(k in selected for k in ("women","allegory","workers")):
        raise RuntimeError("ARTISTIC_PREFLIGHT_FAIL: insufficient variety")
    (editor.OUT/"SOURCE_PROOFS.json").write_text(json.dumps(provenance,ensure_ascii=False,indent=2),encoding="utf8")
    return selected,provenance

def original_licensed_music(seconds,editor):
    url="https://incompetech.com/music/royalty-free/mp3-royaltyfree/Evening%20Fall%20-%20Piano.mp3"
    expected="5195c266275c694f9186dceb23e667c45ed74767d97f6615df01021fed3f048e"
    target=editor.OUT/"music"/"Kevin_MacLeod_Evening_Fall_Piano_CC_BY_4.mp3"
    target.parent.mkdir(parents=True,exist_ok=True)
    request=urllib.request.Request(url,headers={"User-Agent":"ArtVision legitimate CC BY4 studio"})
    with urllib.request.urlopen(request,timeout=80) as response:
        data=response.read(9_000_000)
    if sha(data)!=expected:
        raise RuntimeError("Licensed music source is not same verified recording SHA256")
    target.write_bytes(data)
    proof={"track_id":"evening_fall_piano","title":"Evening Fall (Piano)","composer":"Kevin MacLeod",
      "isrc":"USUAN1100235","source_url":url,"sha256":expected,"bytes":len(data),
      "license":"CC BY 4.0","credit":'"Evening Fall (Piano)" Kevin MacLeod (incompetech.com). Licensed under Creative Commons Attribution 4.0 https://creativecommons.org/licenses/by/4.0/ — excerpt, fades and mix adapted for this Toorop film.'}
    return target,proof

def replace_one(source,old,new):
    if source.count(old)!=1:raise RuntimeError("Official film preset changed unexpectedly: "+old[:70])
    return source.replace(old,new)

def main():
    original=ROOT/"tools/artvision_redon_v2_approved_style.py"
    source=original.read_text(encoding="utf8")
    for before,after in [
      ('OUT=ROOT/"output/artvision_redon_v2_owner_regia"','OUT=ROOT/"output/artvision_toorop_v1_owner_style"'),
      ('TITLE="WHERE DREAMS BECOME COLOR"',f'TITLE="{TITLE}"'),
      ('ARTIST="ODILON REDON"',f'ARTIST="{ARTIST}"'),
      ('target=OUT/"ARTVISION_REDON_V2_REMAKE_OWNER_REGIA_1080p.mp4"','target=OUT/"ARTVISION_TOOROP_V1_1_OWNER_REGIA_1080p.mp4"'),
      ('zipf=OUT/"ARTVISION_REDON_V2_COMPLETO.zip"','zipf=OUT/"ARTVISION_TOOROP_V1_1_COMPLETO.zip"'),
      ('make_cover(sources["pink"])','make_cover(sources["shell"])'),
      ('y0,y1=int(.745*H),int(.88*H)','y0,y1=int(.54*H),int(.79*H)'),
      ('borderMode=cv2.BORDER_CONSTANT,borderValue=DARK','borderMode=cv2.BORDER_REPLICATE'),
      ('"cover_from_authentic_met":True','"cover_from_authentic_rijksmuseum":True'),
      ('"title_preset":"V341 approved"','"title_preset":"V341 exact + V356 safe title pixel QA"'),
      ('REDON_V2_RENDER_COMPLETE','TOOROP_V1_RENDER_COMPLETE'),
      ('for p in [target,OUT/"COVER_9x16.jpg"','for p in [target,OUT/"SOURCE_PROOFS.json",OUT/"COVER_9x16.jpg"')
    ]:
        source=replace_one(source,before,after)
    # Adapt the artist social copy and license statement BEFORE the official formatter/ZIP.
    fromsocial=source.index(" socials={")
    tosocial=source.index(' (OUT/"SOCIAL_POSTS_4.txt")',fromsocial)
    custom={
     "TikTok":"C'è una costa dove il mare diventa simbolo. Jan Toorop, tra figure silenziose e linee misteriose. #ArtVision #JanToorop #ArtHistory",
     "Instagram":"Da un pescatore sulla spiaggia alle misteriose figure simboliste: Jan Toorop ha trovato un linguaggio tutto suo. Originali Rijksmuseum. #ArtVision",
     "Facebook":"Jan Toorop ha attraversato paesaggi marini, vita sociale e simbolismo. Otto opere autentiche del Rijksmuseum rivelano l'evoluzione del suo sguardo, senza immagini sintetiche.",
     "YouTube Shorts":"Jan Toorop | BETWEEN SEA AND SYMBOLS | ArtVision Cinema"
    }
    source=source[:fromsocial]+" socials="+repr(custom)+"\n"+source[tosocial:]
    source=source.replace("Redon art sources: official Met Open Access and Cleveland Museum of Art CC0 APIs.",
       "Toorop images: genuine Rijksmuseum official linked-art IIIF files, source record and hashes in SOURCE_PROOFS.json; object-level rights release pending.")
    env={"__name__":"toorop_approved_private","__file__":str(original)}
    exec(compile(source,str(original),"exec"),env)
    editor=type("ApprovedArtVision",(),env)
    env.update(ORDER=ORDER,DIRECTION=DIRECTION)
    env["load_sources"]=lambda:approved_sources(editor)
    env["select_music"]=lambda duration:original_licensed_music(duration,editor)
    env["TITLE_RGB"],env["TITLE_ALPHA"]=safe_title_layer(1080,1920,TITLE,ARTIST)
    def cover_make(src):
        for w,h,name in [(1080,1920,"COVER_9x16.jpg"),(1080,1350,"COVER_4x5.jpg")]:
            safe_cover(Image.fromarray(src),w,h,TITLE,ARTIST,editor.OUT/name)
    env["make_cover"]=cover_make
    env["main"]()
if __name__=="__main__":main()
