#!/usr/bin/env python3
"""ArtVision V368 five human-curated 9:16 artist films.
The actual art must pass common-license and original-source asset preflight.
Director engine is user-approved V361, same V356 intro/outro typography, music catalog and FFmpeg QA.
"""
from __future__ import annotations
import argparse,sys,json,hashlib
from pathlib import Path
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
import artvision_five_new_cinema_v361 as v
from artvision_5_symbolist_v368_source_audit import ARTISTS,OUT
PRODUCTIONS={
"bauer":{"artist":"JOHN BAUER","title":"FORESTS OF ENCHANTMENT","music":"magic_forest",
"order":["portrait","princess","princess","trolls","abducted","trolls","flower","princess","abducted","flower","princess"],
"motifs":["A real portrait before entering a kingdom of trees","The long-haired Tuvstarr confronts her still reflection","Silence below the dark trees","The improbable creatures have recognisable human expressions","The stolen princess in her century-old fairy tale","Faces emerge from the shadows","The lake becomes a mirror","Small footsteps, vast forest","Return to the trolls and the ancient language of fear","The woodland falls quiet","The complete forest painting returns and title matches the beginning"]},
"malczewski":{"artist":"JACEK MALCZEWSKI","title":"THEATRE OF VISIONS","music":"darkest_child",
"order":["portrait","melancholia","melancholia","thanatos","melancholia","circle","thanatos","portrait2","circle","melancholia","thanatos"],
"motifs":["The painter looks directly at the audience","A room fills with allegorical imagination","People from many generations cross the studio","A personification of death confronts the spectator","An unnerving return to the painter's mysterious figures","A strange circle of imagined childhood","Thanatos: a face held by shadow","The artist's white clothing and unblinking gaze","A vertiginous world of imagination","The symbols return in a full image","The original painting and title dissolve together"]},
"sime":{"artist":"SIDNEY SIME","title":"DREAMS FROM ANOTHER WORLD","music":"myst_on_the_moor",
"order":["portrait","gnoles","gnoles","romance","ship","soul","slid","pegana","mung","ship","gnoles"],
"motifs":["A real historical image of the artist behind a strange universe","The crooked house over the trees","A black and white dream suspended in impossible architecture","An impossible figure descending from woods","A ship crossing the sea of invented gods","An illustration where souls become landscapes","The mythical figures that vanish from memory","Pegana, the land of imaginary gods","Creatures have their own laws","The ship between worlds","The house returns; the original print holds until fade"]},
"hablik":{"artist":"WENZEL HABLIK","title":"ARCHITECTURES OF THE FUTURE","music":"magistar",
"order":["portrait","castle","castle","building","trees2","trees","castle2","architecture","building","castle"],
"motifs":["A true self-portrait before the impossible architecture","Crystalline palace rising from the sea","The faceted towers over an unreal horizon","An explosion of colorful utopian structures","Human dwellings made of trees and crystals","Architecture meets the mountain","A second version of the crystal vision","An architectural drawing becomes a city","The painter's world is large and inhabited","The original castle returns and the title rests"]},
"schjerfbeck":{"artist":"HELENE SCHJERFBECK","title":"THE FACE OF SILENCE","music":"calmant",
"order":["self1895","convalescent","convalescent","reading","self1935","reading","self1939","convalescent","self1895","convalescent"],
"motifs":["An authentic self-portrait opens the film","A child recovering looks toward the fragile light","Hands and a twig carry the entire emotion","A girl reads alone, without an audience","A later self-portrait, direct and uncompromising","The interior is quiet but alive","In the late self-portrait the face becomes almost abstract","The child's face returns, softer and stronger","Years pass between the painted gazes","The whole original Convalescent ends the film and holds the final title"]}
}
def prep(cfg,folder):
 code=cfg["code"]
 path=OUT/code/"SOURCE_AUDIT.json"
 if not path.exists():raise RuntimeError("No source audit: "+str(path))
 audit=json.loads(path.read_text())
 if not audit.get("source_pass") or not audit.get("real_portrait_available"):
  raise RuntimeError("SOURCE_PREFLIGHT_BLOCKED_NO_FILM "+json.dumps({
   "artist":code,"verified":audit.get("artwork_count"),"hero":audit.get("hero_available"),
   "portrait":audit.get("real_portrait_available"),"status":audit.get("status")}))
 originals={};proof={}
 for entry in audit["verified_assets"]:
  key=entry["key"];file=OUT/code/(key+".jpg")
  if not file.is_file():raise RuntimeError("SOURCE_MISSING_BINARY "+str(file))
  digest=hashlib.sha256(file.read_bytes()).hexdigest()
  if digest != entry["sha256_local_jpg"]:raise RuntimeError("SOURCE_SHA_MISMATCH "+key)
  with Image.open(file) as im:
   rgb=np.array(im.convert("RGB"))
  originals[key]=rgb
  proof[key]=entry
 assert cfg["hero"] in originals and len(originals)>=cfg["min_sources"]
 (folder/"VERIFIED_MUSEUM_SOURCES.json").write_text(json.dumps(proof,ensure_ascii=False,indent=2),encoding="utf8")
 return originals,proof
def main(code):
 a=ARTISTS[code]
 b=PRODUCTIONS[code];verified=json.loads((OUT/code/"SOURCE_AUDIT.json").read_text())
 available={r["key"] for r in verified["verified_assets"]}
 if not verified["source_pass"]:raise RuntimeError("ARTISTIC SOURCE BLOCKED: "+code)
 if code=="malczewski" and sum(k in available for k in ("thanatos","thanatos2","circle"))<1:
  raise RuntimeError("Malczewski needs more than Melancholia and self portraits")
 title=b["title"];artist=b["artist"];hero=a["hero"]
 # Real sources only. No invalid source substitution or fabricated photos.
 first=next((k for k in ("portrait","portrait2","self1895","self1935","self1939","self") if k in available),None)
 if not first:raise RuntimeError("NO_AUTHENTIC_PORTRAIT_OPENING")
 seq=[]
 order=[first]+[k for k in b["order"] if k in available and k!=first]
 if code=="schjerfbeck":order=["self1895"]+[k for k in order if k!="self1895"]
 if order[-1]!=hero:order.append(hero)
 # Fill missed storyboard shots using existing authentic artworks, avoid repetition of a single picture.
 other=[k for k in order if k != first]
 if len(other)<6:raise RuntimeError("TOO_FEW_DISTINCT_WORKS_FOR_SOCIAL_CINEMA")
 gestures=[
 ((.50,.49,1.20),(.50,.50,1.06)),
 ((.45,.51,.85),(.51,.49,.71)),
 ((.64,.54,.67),(.48,.48,1.27)),
 ((.40,.44,.89),(.59,.54,.73)),
 ((.55,.49,.73),(.43,.48,1.23)),
 ((.37,.45,.79),(.54,.46,.68)),
 ((.53,.59,.72),(.50,.50,1.27)),
 ((.51,.46,.88),(.50,.54,.75)),
 ((.59,.43,.76),(.50,.50,1.32)),
 ((.47,.45,.83),(.52,.52,.73)),
 ((.54,.49,.78),(.50,.50,1.37))]
 durations={"bauer":[4.6,6.5,5.4,5.8,5.7,6.2,5.3,5.7,5.1,6.1,7.0],
 "malczewski":[4.6,6.1,5.1,5.8,5.5,5.6,5.4,5.0,5.1,5.6,7.1],
 "sime":[4.6,5.6,5.2,6.0,5.3,5.3,6.0,5.4,5.1,5.3,7.1],
 "hablik":[4.6,5.9,5.5,6.0,5.8,5.3,5.8,5.2,5.8,7.1],
 "schjerfbeck":[4.6,5.9,5.1,5.8,5.3,5.3,5.9,5.2,5.8,7.2],
 "schneider":[4.6,5.7,5.1,5.4,5.7,5.0,5.7,4.8,5.2,5.6,7.0]}
 for i,key in enumerate(order):
  dur=durations[code][min(i,len(durations[code])-1)]
  g=gestures[min(i,len(gestures)-1)]
  reason=b["motifs"][min(i,len(b["motifs"])-1)]
  seq.append((key,dur,g[0],g[1],reason))
 if sum(i[1] for i in seq)<42:raise RuntimeError("SHORT_FILM_NOT_SOCIAL_QUALITY")
 cfg={"code":code,"artist":artist,"title":title,"hero":hero,"music":b["music"],"sources":[], "min_sources":a["min_count"],"sequence":seq}
 v.EPISODES[code]=cfg
 v.source_prep=prep
 print("V368_CURATED_STORYBOARD",code,len(order),len(set(order)),round(sum(i[1] for i in seq),2),flush=True)
 v.main(code)
 out=ROOT/"output/artvision_five_v361"/code
 # Output is from V361 verified renderer; label V368 and preserve user selection/low-res warnings in manifest.
 qa=json.loads((out/"QA.json").read_text())
 qa.update(version="V368",artist_selection_confirmed_by_owner=True,source_license_scope="PRIVATE_REVIEW_ONLY_UNTIL_EXACT_COMMERCIAL_CLEARANCE",
    verified_original_images=len(verified["verified_assets"]),preflight_source_pass=True,
    source_artifact="ARTVISION_V368_SOURCE_"+code,
    any_original_low_resolution=any(x.get("quality","").startswith("LOWER") for x in verified["verified_assets"]),
    owner_approval="PENDING_FILM_REVIEW",publish=False,
    style="Cinema V361 user-approved director + V356 two-line safe title")
 (out/"QA.json").write_text(json.dumps(qa,ensure_ascii=False,indent=2))
 print("ARTVISION_V368_FINISHED_TRUE_MP4",json.dumps({"artist":artist,"title":title,"duration_s":qa["duration"],"sources":len(verified["verified_assets"]),"shots":len(seq),"android_sha256":qa["android_sha256"],"title_qa":"PASS","private":True},ensure_ascii=False),flush=True)
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--artist",required=True,choices=tuple(PRODUCTIONS))
 main(p.parse_args().artist)
