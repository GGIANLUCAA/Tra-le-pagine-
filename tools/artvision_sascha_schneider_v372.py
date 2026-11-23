#!/usr/bin/env python3
"""ArtVision V372 — one new Sascha Schneider cinema monograph.
Only original historically-authenticated Commons public-domain reproductions.
6 different images, 11 hand-directed scenes, music from owned CC catalog.
No nude-forward iconic plates: focus on celestial, figures and mysterious atmosphere.
"""
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
import artvision_5_symbolist_v368_source_audit as sourcing
import artvision_5_symbolist_v368_cinema as film
KEY="schneider"
sourcing.ARTISTS[KEY]={
  "title":"THE LIGHT BEYOND SHADOW",
  "artist":"SASCHA SCHNEIDER",
  "hero":"night","min_count":5,
  "files":[
   ("portrait","Sascha Schneider (1904).jpg"),
   ("night","Mondnacht.jpg"),
   ("peace","Friede auf Erden.jpg"),
   ("coat","Jüngling im blauen Mantel.jpg"),
   ("old","Old Surehand.jpg"),
   ("tobias","Tobias und der Engel.jpg"),
   ("glow","Morgendämmerung von Sascha Schneider.jpg")
  ]
}
film.PRODUCTIONS[KEY]={
 "artist":"SASCHA SCHNEIDER","title":"THE LIGHT BEYOND SHADOW",
 "music":"myst_on_the_moor",
 "order":["portrait","night","night","peace","old","coat","tobias","peace","glow","old","night"],
 "motifs":[
  "A verified 1904 portrait of the man who visualized the unseen",
  "Moon Night emerges from the original work, all figures intact",
  "A shadow travels into the nocturnal symbol, gentle reframing",
  "A winged figure reveals a luminous heavenly globe",
  "Karl May illustration shows another secret world and human scale",
  "The youth in blue, a quiet visual counterpoint",
  "A guide and a solitary traveler: authentic Tobias and the Angel",
  "Light in the heavens, near-human detail remains visible",
  "The artist's Dawn image holds a fragile horizon",
  "The illustration returns on a calm, wider camera",
  "Moon Night in full, matching end title and unbroken score"
 ]
}
def main():
 # Ensure preflight is actually run now and prints explicit licensing/quality failures.
 sourcing.main(KEY)
 report=json.loads((sourcing.OUT/KEY/"SOURCE_AUDIT.json").read_text())
 count=report["artwork_count"]
 if not report["source_pass"]:
  raise RuntimeError("SASCHA_SCHNEIDER_SOURCE_BLOCKED "+json.dumps(
   {"count":count,"hero":report["hero_available"],"portrait":report["real_portrait_available"],
    "errors":report["errors"]},ensure_ascii=False)[:1900])
 if count<6:raise RuntimeError("LACK_VARIETY: Require >=6 original distinct art references, found "+str(count))
 if not report["commercial_release_ready"]:print("V372_PRIVATE_ONLY_SOURCE_RIGHTS_CHECK",flush=True)
 print("V372_SHOT_DIRECTOR_READY",count,flush=True)
 film.main(KEY)
 out=ROOT/"output/artvision_five_v361"/KEY
 qa=json.loads((out/"QA.json").read_text())
 assert qa["complete_ffmpeg_decode"] and qa["V356_title_layout"]
 assert qa["duration"]>=48 and qa["scene_count"]>=10
 print("V372_REAL_VIDEO_COMPLETED",json.dumps({
  "name":"Sascha Schneider - The Light Beyond Shadow",
  "artist":"Sascha Schneider","length":qa["duration"],
  "scene_count":qa["scene_count"],"verified_originals":count,
  "android_sha":qa["android_sha256"],"fullhd_sha":qa["fullhd_sha256"],
  "rights":report["commercial_release_ready"],"owner_review":"PENDING"
  }),flush=True)
if __name__=="__main__":main()
