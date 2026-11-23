#!/usr/bin/env python3
"""ArtVision V367 recovery: two new museum-authenticated artist monographs.
Replacements for source-rights-blocked Thomas Moran and Mary Cassatt; no fake MP4s.
"""
from __future__ import annotations
import argparse,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from artvision_five_more_cinema_v367 import v
v.EPISODES.update({
 "church":{
  "artist":"FREDERIC EDWIN CHURCH","title":"THE HORIZON HAS NO END",
  "hero":"aegean","music":"magistar","min_sources":3,
  "sources":[
   ("aegean","M",10480,"The Aegean Sea"),
   ("andes","M",10481,"Heart of the Andes"),
   ("parthenon","M",10482,"The Parthenon")],
  "sequence":[
   ("aegean",4.6,(.49,.50,1.24),(.50,.50,1.08),"Dramatic Aegean view, sea and a rainbow, opening identity"),
   ("aegean",6.1,(.39,.44,.84),(.54,.51,.70),"Mysterious carved cliffs and shattered ancient columns"),
   ("aegean",4.8,(.61,.46,.71),(.50,.50,1.27),"Pull back to place ancient ruins in a wider world"),
   ("parthenon",5.9,(.54,.41,.82),(.40,.55,.71),"A golden temple catches light on the Acropolis"),
   ("parthenon",5.0,(.40,.52,.72),(.50,.50,1.26),"An architecture that survives the centuries"),
   ("andes",6.0,(.38,.42,.81),(.57,.49,.69),"Green tropical mountain ranges stretch across the panorama"),
   ("andes",6.1,(.59,.54,.73),(.46,.59,.66),"Waterfall and tiny human figures below the mountain"),
   ("andes",4.9,(.50,.53,.78),(.50,.50,1.30),"The whole masterpiece returns to visible scale"),
   ("aegean",5.6,(.54,.48,.79),(.44,.45,.72),"Rainbow and clouds bind ruins with the sea"),
   ("aegean",7.2,(.55,.52,.80),(.50,.50,1.35),"Full true Aegean Sea at the close, V356 two-line title and music resolves")],
 },
 "heade":{
  "artist":"MARTIN JOHNSON HEADE","title":"BEFORE THE THUNDER BREAKS",
  "hero":"storm","music":"night_on_the_docks_piano","min_sources":4,
  "sources":[
   ("storm","M",11050,"Approaching Thunder Storm"),
   ("meadows","M",11053,"Newburyport Meadows"),
   ("passion","M",11052,"Hummingbird and Passionflowers"),
   ("apple","M",11051,"Hummingbird and Apple Blossoms"),
   ("sketch","M",16734,"Sketch for Approaching Thunder Storm")],
  "sequence":[
   ("storm",4.6,(.50,.50,1.22),(.50,.50,1.04),"Stillness before a storm and sunlit coastline, genuine oil"),
   ("storm",5.5,(.30,.45,.83),(.52,.43,.69),"Black ominous clouds consume the sky"),
   ("storm",4.8,(.57,.55,.73),(.50,.50,1.31),"Small human figures under enormous sky"),
   ("meadows",5.9,(.35,.45,.79),(.55,.47,.70),"Rain arrives over New England meadow grasses"),
   ("meadows",4.7,(.53,.56,.74),(.50,.50,1.29),"Color and light restored in full horizontal landscape"),
   ("apple",5.2,(.46,.40,.84),(.57,.48,.73),"A hovering green hummingbird approaching petals"),
   ("apple",4.6,(.53,.49,.70),(.50,.50,1.27),"Full luminous botanical composition"),
   ("passion",5.5,(.48,.44,.82),(.54,.55,.72),"Exotic blossoms and tiny wingbeats"),
   ("passion",4.7,(.54,.54,.72),(.50,.50,1.26),"A dark rainforest world, art restored full"),
   ("sketch",4.6,(.50,.45,.80),(.52,.52,1.23),"Brief historic drawing prefigures the cloud"),
   ("storm",7.2,(.55,.47,.78),(.50,.50,1.32),"Whole storm painting and same elegant title, no abrupt black card")],
 }
})
def main():
 ap=argparse.ArgumentParser();ap.add_argument("--episode",choices=("church","heade"),required=True)
 a=ap.parse_args()
 v.main(a.episode)
if __name__=="__main__":main()
