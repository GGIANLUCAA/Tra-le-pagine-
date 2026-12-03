"""Build a private, local HTML gallery from integrity-checked previews."""
import argparse
import hashlib
import html
import json
import math
import re
from pathlib import Path
from urllib.parse import urlsplit

HEX=re.compile(r"^[0-9a-f]{64}$")
def esc(value):
    return html.escape(str(value or ""),quote=True)

def entries(report,preview_dir):
    root=preview_dir.resolve()
    for row in report.get("records",[]):
        if row.get("analysis_status")!="VISUAL_V2_UNCALIBRATED" or not row.get("download_allowed") or not row.get("rights_evidence"):
            continue
        name=row.get("preview_file","")
        sha=row.get("preview_sha256","")
        if not re.fullmatch(r"[0-9a-f]{64}\.jpg",name) or not HEX.fullmatch(sha): continue
        path=(root/name).resolve()
        if path.parent!=root or not path.is_file() or path.stat().st_size>8_000_000: continue
        if path.stat().st_size!=row.get("preview_bytes") or hashlib.sha256(path.read_bytes()).hexdigest()!=sha: continue
        score=row.get("aesthetic_raw")
        if not isinstance(score,(int,float)) or not math.isfinite(score): continue
        tags=sorted(set(row.get("subject_tags",[])+row.get("mood_tags",[])))
        discovery=sorted({q["genre"] for q in row.get("discovery_queries",[]) if "genre" in q})
        yield dict(row,tags=tags,discovery=discovery)
def render(report,preview_dir,out):
    import os
    rows=sorted(entries(report,preview_dir),key=lambda r:(-r["aesthetic_raw"],r["id"]))
    out.parent.mkdir(parents=True,exist_ok=True)
    cards=[]
    tags=sorted({t for r in rows for t in r["tags"]})
    for r in rows:
        src=os.path.relpath(preview_dir/r["preview_file"],out.parent).replace(os.sep,"/")
        source=r.get("source_url") or ""
        u=urlsplit(source)
        link=f'<a href="{esc(source)}" rel="noopener noreferrer">Fonte originale</a>' if u.scheme=="https" and u.hostname and not u.username and not u.password else ""
        cards.append(f'<article data-tags="{esc("|".join(r["tags"]))}" data-source="{esc(r.get("source"))}" data-score="{r["aesthetic_raw"]}"><img loading="lazy" src="{esc(src)}" alt="{esc(r.get("title"))}"><h2>{esc(r.get("title"))}</h2><p>{esc(r.get("artist"))} · {esc(r.get("source"))}</p><p>Tag visivi: {esc(", ".join(r["tags"])) or "—"}</p><p>Ricerca: {esc(", ".join(r["discovery"]))}</p><p>Indice estetico grezzo: {r["aesthetic_raw"]:.2f} · non calibrato</p>{link}<p>Revisione artistica umana: da effettuare</p></article>')
    options="".join(f'<option value="{esc(t)}">{esc(t)}</option>' for t in tags)
    sources="".join(f'<option value="{esc(t)}">{esc(t)}</option>' for t in sorted({r.get("source","") for r in rows}))
    page='''<!doctype html><html lang="it"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>ArtDiscovery – revisione privata</title><style>
    *{box-sizing:border-box}body{font:16px system-ui;background:#171717;color:#eee;margin:0;padding:16px}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr));gap:16px}article{background:#242424;border:1px solid #444;border-radius:12px;padding:12px}article[hidden]{display:none}img{width:100%;height:280px;object-fit:contain;background:#111}h2{font-size:18px}a{color:#e9cf95}label{display:inline-block;margin:8px}select{font:inherit;max-width:90vw;padding:8px}</style>
    <h1>ArtDiscovery · Galleria privata</h1><p>Solo anteprime verificate. Gli indici AI non sono giudizi umani né previsioni social.</p>'''
    page+=f'<p id="count">{len(rows)} immagini</p><label>Tag visivo <select id="tag"><option value="">Tutti</option>{options}</select></label><label>Fonte <select id="source"><option value="">Tutte</option>{sources}</select></label><main>{"".join(cards)}</main>'
    page+='''<script>const tag=document.getElementById("tag"),source=document.getElementById("source");function filter(){let n=0;for(const card of document.querySelectorAll("article")){card.hidden=!!((tag.value&&!card.dataset.tags.split("|").includes(tag.value))||(source.value&&source.value!==card.dataset.source));if(!card.hidden)n++}document.getElementById("count").textContent=n+" immagini"}tag.addEventListener("change",filter);source.addEventListener("change",filter);</script></html>'''
    out.write_text(page,encoding="utf-8")
    return len(rows)
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--report",type=Path,required=True)
    p.add_argument("--preview-dir",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    if a.out.resolve().is_relative_to(Path(__file__).resolve().parents[2]): p.error("gallery must be outside repository")
    count=render(json.loads(a.report.read_text(encoding="utf-8")),a.preview_dir,a.out)
    print("GALLERY_VERIFIED_ENTRIES",count)
if __name__=="__main__": main()
