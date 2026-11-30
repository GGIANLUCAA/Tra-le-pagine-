"""Fail closed for NEW artwork production, not historical recovery or publication.
Any prior variant/legacy/site candidate is a HOLD for a new subject.
A missing file or undocumented slot does not prove novelty.
"""
import argparse,json
from pathlib import Path
from scripts.artvision_master_registry_v1 import build,artist_key,title_key

def decision(registry,work_id,title,artist=None):
    if not isinstance(registry,dict) or not isinstance(registry.get("works"),list):
        return "HOLD_REGISTRY_INVALID"
    candidates=[w for w in registry["works"] if w.get("id")==work_id or
        (title_key(w.get("title"))==title_key(title) and (not artist or artist_key(w.get("artist"))==artist_key(artist)))]
    if not candidates:return "HOLD_UNKNOWN_WORK_RESEARCH"
    if len(candidates)!=1:return "HOLD_AMBIGUOUS_WORK"
    w=candidates[0]
    if w.get("id")!=work_id or title_key(w.get("title"))!=title_key(title) or (artist and artist_key(w.get("artist"))!=artist_key(artist)):
        return "HOLD_IDENTITY_MISMATCH"
    if w.get("excluded"):return "HOLD_EXCLUDED"
    if w.get("legacy_video_claims") or w.get("site_candidates") or w.get("site_playback_verified") or w.get("published_confirmed") or w.get("render_documented"):
        return "HOLD_PRIOR_ARTWORK"
    if any(v.get("state") in ("render_documentato","render_respinto") or any(e.get("sha256") for e in v.get("evidence",[]) if isinstance(e,dict)) for v in w.get("variants",{}).values()):
        return "HOLD_PRIOR_ARTWORK"
    return "NO_PRIOR_MATCH_IN_CHECKED_SOURCES"

def require(root,work_id,title,artist=None):
    root=Path(root)
    path=root/"data/archivio-generale/catalogo_sito.json"
    if not path.is_file():raise ValueError("HOLD_SITE_SNAPSHOT_MISSING")
    site=json.loads(path.read_text())
    if not isinstance(site,dict) or not isinstance(site.get("items"),list):raise ValueError("HOLD_SITE_SNAPSHOT_INVALID")
    current=build(root,site,"fresh_local_queue_cached_site","read_only")
    result=decision(current,work_id,title,artist)
    if result!="NO_PRIOR_MATCH_IN_CHECKED_SOURCES":raise ValueError(result)
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--work-id",required=True);p.add_argument("--title",required=True);p.add_argument("--artist",required=True)
    a=p.parse_args()
    print(require(Path(__file__).resolve().parents[1],a.work_id,a.title,a.artist))
