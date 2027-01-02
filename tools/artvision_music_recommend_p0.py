"""Recommend replacement music for ArtVision; metadata proposals only.
No downloads, rendering, rights certification or publishing side effects.
"""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "research/artvision-music-candidate-registry-v2-20261130.json"
META = ROOT / "queue/meta_safe_20_candidates_20261127.json"
BLOCK = re.compile(r"mac[\s\W_]*leod|incompetech|\bcalmant\b|\bUSUAN1100859\b", re.I)

def recommend(moods, fmt, registry, meta, recent=(), excluded=()):
    if fmt not in ("cinema", "critico", "unknown"):
        raise ValueError("Unknown format")
    moods = [s.casefold().strip() for s in moods if isinstance(s,str) and s.strip()]
    excluded = {str(s).casefold() for s in excluded} | {"cylinder two", "candidate-14"}
    recent = {str(s).casefold() for s in recent}
    rows = []
    for track in list(registry) + list(meta):
        identity = " ".join(str(track.get(k) or "") for k in ("title","artist","artist_search","source_url","source","isrc"))
        if BLOCK.search(identity) or str(track.get("id","")).casefold() in excluded or str(track.get("title","")).casefold() in excluded:
            continue
        fit = str(track.get("editorial_fit_hypothesis") or track.get("suggested_mood_unverified") or "").casefold()
        hits = [m for m in moods if m in fit]
        if not hits: continue
        if fmt == "critico" and track.get("format_hypothesis") == "cinema": continue
        artist = track.get("artist") or track.get("artist_search")
        rows.append({"track_id":track.get("id"),"title":track.get("title"),"artist":artist,
                     "source":track.get("source_url") or track.get("source"),
                     "meta_candidate":str(track.get("id","")).startswith("MSC-"),
                     "matched_moods":hits,"recent":str(track.get("id","")).casefold() in recent,
                     "status":"RESEARCH_ONLY_HOLD","eligible_for_publication":False})
    rows.sort(key=lambda t:(-len(t["matched_moods"]),not t["meta_candidate"],t["recent"],str(t["track_id"])))
    chosen=[]; artists=set(); titles=set()
    for row in rows:
        key=str(row["artist"]).casefold(); title=str(row["title"]).casefold()
        if key in artists or title in titles: continue
        chosen.append(row); artists.add(key); titles.add(title)
        if len(chosen)==3:break
    return {"decision":"HOLD","candidates":chosen,"format":fmt,
            "reason":"Metadata fit only; verify exact recording, license, territories, instrumental/voice fit, full listening and native scan on export. Cylinder Two held pending incident reconciliation.",
            "publication_authorized":False}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--mood",action="append",required=True)
    p.add_argument("--format",choices=("cinema","critico","unknown"),required=True)
    p.add_argument("--recent",action="append",default=[])
    a=p.parse_args()
    print(json.dumps(recommend(a.mood,a.format,json.loads(REGISTRY.read_text())["tracks"],json.loads(META.read_text())["tracks"],a.recent),ensure_ascii=False,indent=2))
if __name__=="__main__":main()
