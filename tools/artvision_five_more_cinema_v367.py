#!/usr/bin/env python3
"""ArtVision batch of FIVE MORE artist Cinema episodes on 23 Nov 2026.
Private owner review, no auto-publishing. Imported director is the five-owner-approved V361.
Distinct artistic sequences; verified Met CC0 image and provenance for every original.
"""
from __future__ import annotations
import argparse,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
import artvision_five_new_cinema_v361 as v
v.EPISODES.update({
 "ryder":{
  "artist":"ALBERT PINKHAM RYDER","title":"MOONLIGHT WITHOUT SHORE","hero":"moon",
  "music":"ghost_processional","min_sources":4,
  "sources":[
   ("moon","M",11979,"Moonlight Marine"),("toilers","M",11981,"The Toilers of the Sea"),
   ("cloud","M",11974,"Under a Cloud"),("cove","M",11980,"The Smugglers' Cove"),
   ("land","M",11978,"Landscape")],
  "sequence":[
   ("moon",4.6,(.52,.49,1.23),(.50,.50,1.05),"Hero moon above a nearly black sea, antique oil illuminated slowly"),
   ("moon",5.6,(.39,.43,.79),(.54,.46,.72),"Trace light across the dark clouds"),
   ("toilers",5.3,(.42,.45,.83),(.53,.53,.70),"A tiny boat navigating tremendous darkness"),
   ("toilers",4.5,(.56,.51,.71),(.50,.50,1.25),"Pull back to the physical image"),
   ("cloud",5.8,(.47,.39,.88),(.55,.56,.72),"Under cloud, shadow above wave"),
   ("cloud",4.9,(.53,.54,.70),(.50,.50,1.30),"Let the troubled surface settle"),
   ("cove",5.7,(.43,.45,.86),(.55,.48,.73),"Mysterious coastline and long diagonal"),
   ("cove",4.7,(.56,.52,.70),(.50,.50,1.27),"Reveal smugglers cove composition"),
   ("land",4.9,(.47,.40,.83),(.53,.54,.74),"Landscape without a fixed horizon"),
   ("land",4.5,(.50,.52,.77),(.50,.50,1.27),"Unfurl stylized hills"),
   ("moon",7.0,(.47,.48,.76),(.50,.50,1.31),"End on full moonlit original, V356 title stays safe and quiet")],
 },
 "inness":{
  "artist":"GEORGE INNESS","title":"WHEN THE LANDSCAPE BREATHES","hero":"sunrise",
  "music":"ever_mindful","min_sources":4,
  "sources":[
   ("sunrise","M",11235,"Sunrise"),("oaks","M",11227,"Autumn Oaks"),
   ("peace","M",11232,"Peace and Plenty"),("pine","M",11233,"Pine Grove of the Barberini Villa"),
   ("valley","M",11228,"The Delaware Valley"),("gap","M",11229,"Delaware Water Gap")],
  "sequence":[
   ("sunrise",4.6,(.51,.52,1.24),(.50,.50,1.06),"Warm horizon gives way to twilight fog"),
   ("sunrise",5.3,(.44,.46,.82),(.55,.51,.70),"Slow tracking in translucent light"),
   ("oaks",5.6,(.43,.39,.88),(.54,.49,.78),"Trees in late autumn"),
   ("oaks",4.5,(.55,.51,.76),(.50,.50,1.26),"Release the whole woodland painting"),
   ("gap",5.7,(.38,.48,.86),(.59,.53,.74),"River bends to distant mountains"),
   ("peace",5.8,(.55,.45,.82),(.44,.54,.70),"Field workers in fertile land"),
   ("peace",4.5,(.43,.51,.71),(.50,.50,1.30),"Large canvas revealed from a human trace"),
   ("pine",5.3,(.52,.39,.89),(.49,.54,.73),"Dark canopy and long Italian pines"),
   ("valley",4.9,(.45,.47,.90),(.55,.47,.74),"A contemplative river valley"),
   ("valley",4.4,(.51,.53,.79),(.50,.50,1.26),"Horizon returns, no slide transition"),
   ("sunrise",7.1,(.53,.49,.78),(.50,.50,1.31),"Full original painting, music resolves and title bookend")],
 },
 "moran":{
  "artist":"THOMAS MORAN","title":"BEYOND THE EDGE OF THE WORLD","hero":"teton",
  "music":"magistar","min_sources":3,
  "sources":[
   ("teton","M",11600,"The Teton Range"),("canyon","M",17656,"The Grand Canyon: Head of the Old Hance Trail"),
   ("butte","M",19745,"Colburn's Butte, South Utah"),("como","M",11598,"Lake Como")],
  "sequence":[
   ("teton",4.6,(.50,.52,1.25),(.50,.50,1.06),"Mountain cathedral wide shot, pale sky over peaks"),
   ("teton",6.2,(.33,.39,.88),(.53,.45,.68),"Climb into blue stone and a sunlit summit"),
   ("teton",4.6,(.57,.55,.76),(.50,.50,1.29),"Reveal immensity of the Teton Range"),
   ("canyon",5.6,(.42,.42,.87),(.58,.49,.73),"Canyon cliffs and geological deep time"),
   ("canyon",4.7,(.55,.50,.73),(.50,.50,1.26),"Entire canyon drawing visible"),
   ("butte",5.3,(.38,.50,.86),(.55,.44,.72),"Rock monument on the desert horizon"),
   ("butte",4.8,(.54,.49,.71),(.50,.50,1.28),"Reveal western Utah beyond the framing rocks"),
   ("como",5.2,(.54,.48,.82),(.47,.53,.70),"A soft Italian interlude of atmospheric water"),
   ("como",4.8,(.47,.54,.76),(.50,.50,1.30),"Whole Lake Como original"),
   ("teton",6.8,(.52,.49,.76),(.50,.50,1.34),"Return to the high peak, dramatic music resolves and fades")],
 },
 "homer":{
  "artist":"WINSLOW HOMER","title":"THE SEA REMEMBERS EVERYTHING","hero":"gulf",
  "music":"lightless_dawn","min_sources":5,
  "sources":[
   ("gulf","M",11122,"The Gulf Stream"),("bar","M",11125,"Inside the Bar"),
   ("bridge","M",11129,"Natural Bridge, Bermuda"),("nassau","M",11128,"Nassau"),
   ("surf","M",11138,"Shore and Surf, Nassau"),("wall","M",11147,"A Wall, Nassau"),
   ("garden","M",11121,"Flower Garden and Bungalow, Bermuda"),
   ("palm","M",11131,"Palm Tree, Nassau")],
  "sequence":[
   ("gulf",4.6,(.50,.48,1.24),(.50,.50,1.08),"The damaged boat in shark-filled sea: real oil canvas"),
   ("gulf",5.4,(.44,.57,.83),(.53,.51,.66),"Human isolated in vast forces"),
   ("gulf",4.5,(.59,.45,.71),(.50,.50,1.27),"Water and black hull return to full frame"),
   ("bar",5.6,(.45,.40,.83),(.56,.54,.74),"Fisherwoman stands against storm"),
   ("bar",4.5,(.54,.51,.77),(.50,.50,1.29),"Steady wide image, human resilience"),
   ("surf",5.4,(.43,.44,.80),(.53,.55,.72),"Surf foams as painting turns to watercolor"),
   ("bridge",5.4,(.41,.52,.84),(.57,.45,.74),"Blue sea and limestone bridge"),
   ("nassau",4.8,(.57,.42,.81),(.45,.53,.73),"Small people walking on Caribbean beach"),
   ("palm",4.8,(.48,.48,.81),(.54,.49,.77),"Palm sways in painted water"),
   ("garden",5.1,(.42,.40,.87),(.57,.56,.72),"Unexpected colour, bungalow and blossoms"),
   ("wall",4.5,(.49,.50,.81),(.50,.49,1.30),"Painted light on a white wall"),
   ("gulf",7.0,(.55,.52,.82),(.50,.50,1.35),"Last whole original oil, dramatic release and safe V356 closing title")],
 },
 "cassatt":{
  "artist":"MARY CASSATT","title":"THE QUIET LANGUAGE OF LOVE","hero":"sewing",
  "music":"at_rest","min_sources":5,
  "sources":[
   ("sewing","M",10425,"Young Mother Sewing"),("tea","M",10388,"The Cup of Tea"),
   ("spring","M",10422,"Spring: Margot Standing in a Garden"),
   ("wake","M",10400,"Mother and Child (Baby Getting Up from His Nap)"),
   ("child","M",10397,"Mother and Child"),("pastel","M",10398,"Mother and Child"),
   ("peasant","M",357165,"Peasant Mother and Child"),
   ("chestnut","M",334658,"Under the Horse Chestnut Tree")],
  "sequence":[
   ("sewing",4.6,(.50,.50,1.22),(.50,.50,1.08),"Child at the mother's knee in morning light"),
   ("sewing",5.3,(.37,.44,.80),(.50,.50,.70),"A face turns toward the open window"),
   ("sewing",4.6,(.54,.52,.73),(.50,.50,1.27),"Needle, fabric and full domestic scene"),
   ("tea",5.5,(.45,.39,.82),(.54,.52,.75),"Sister Lydia quietly drinking tea"),
   ("tea",4.6,(.52,.52,.73),(.50,.50,1.28),"Recede to the table and the entire canvas"),
   ("spring",5.2,(.48,.45,.83),(.53,.57,.72),"Child in a flowering garden"),
   ("wake",5.3,(.50,.44,.83),(.46,.53,.73),"A child opening eyes after a nap"),
   ("child",4.7,(.56,.49,.80),(.50,.50,1.26),"Gentle physical gesture in pastel light"),
   ("pastel",5.0,(.44,.46,.85),(.54,.50,.72),"A different handling of the same human bond"),
   ("peasant",5.3,(.43,.40,.79),(.56,.55,.71),"Warm colored print and solid mother form"),
   ("chestnut",4.8,(.47,.44,.80),(.53,.51,.73),"Under a tree, held above the grass"),
   ("sewing",7.1,(.53,.49,.77),(.50,.50,1.34),"Return to original whole painting, quiet music and V356 bookend")],
 }
})
def main():
 p=argparse.ArgumentParser(description="Five additional ArtVision Cinematic films, source-authenticated")
 p.add_argument("--episode",required=True,choices=("ryder","inness","moran","homer","cassatt"))
 a=p.parse_args()
 v.main(a.episode)
if __name__=="__main__":main()
