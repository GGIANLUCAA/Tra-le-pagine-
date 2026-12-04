"""Build a private, local HTML gallery from integrity-checked previews."""
import argparse
import hashlib
import html
import json
import math
import re
from pathlib import Path
from urllib.parse import urlsplit

import editorial

HEX=re.compile(r"^[0-9a-f]{64}$")
def esc(value):
    return html.escape(str(value or ""),quote=True)

def entries(report,preview_dir, *, discovery=False):
    root=preview_dir.resolve()
    for row in report.get("records",[]):
        reuse = bool(row.get("download_allowed") and row.get("rights_evidence"))
        review_access = (discovery and row.get("discovery_preview_allowed") is True
                         and isinstance(row.get("discovery_access_evidence"), str)
                         and bool(row["discovery_access_evidence"].strip()))
        if row.get("analysis_status")!="VISUAL_V2_UNCALIBRATED" or not (reuse or review_access):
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
        discovery_genres=sorted({q["genre"] for q in row.get("discovery_queries",[]) if "genre" in q})
        corroborated = row.get("corroborated_genres", editorial.corroborated_genres(row))
        yield dict(row,tags=tags,discovery=discovery_genres,corroborated=corroborated)
def verified_print_link(row, directory, ledger, out):
    """Only private, current, integrity-checked museum print links."""
    import os
    from cma_print_probe import candidate, CAP
    if row.get("source") != "CMA" or not row.get("download_allowed") or row.get("rights_evidence") != "CMA CC0":
        return ""
    expected = candidate(row.get("museum_print_candidate") or {})
    receipt = ledger.get(row["id"])
    if not expected or not isinstance(receipt, dict):
        return ""
    if expected["id"] != row["id"] or expected["source_url"] != row.get("source_url"):
        return ""
    if any(receipt.get(k) != expected[k] for k in ("id","image_url","source_url","rights_evidence","asset_kind")):
        return ""
    if receipt.get("status") != "PRINT_JPEG_VERIFIED" or receipt.get("local_verified") is not True:
        return ""
    sha = receipt.get("sha256")
    if not isinstance(sha, str) or not HEX.fullmatch(sha) or receipt.get("local_file") != sha+".jpg":
        return ""
    root = Path(directory).resolve()
    p = root/(sha+".jpg")
    try:
        if p.is_symlink() or not p.is_file() or p.resolve().parent != root:
            return ""
        size = p.stat().st_size
        if not 0 < size <= CAP or size != receipt.get("bytes") or hashlib.sha256(p.read_bytes()).hexdigest() != sha:
            return ""
    except OSError:
        return ""
    pixels = receipt.get("pixels")
    dims = f"{pixels[0]} × {pixels[1]} px · " if isinstance(pixels, list) and len(pixels)==2 and all(type(n) is int and n>0 for n in pixels) else ""
    src = os.path.relpath(p,out.parent).replace(os.sep,"/")
    return f'<p class="museum-print"><a href="{esc(src)}" target="_blank" rel="noopener noreferrer">Apri alta risoluzione</a> · {dims}{size/1_000_000:.2f} MB · file locale verificato</p>'


def render(report,preview_dir,out, reviews=None, *, approved_only=False, discovery=False,
           print_dir=None, print_ledger=None):
    import os
    reviews = reviews or {}
    discovery = discovery and not approved_only
    rows=sorted(entries(report,preview_dir,discovery=discovery),key=lambda r:(-r["aesthetic_raw"],r["id"]))
    if approved_only:
        rows = [r for r in rows if editorial.approved(r, reviews)]
    out.parent.mkdir(parents=True,exist_ok=True)
    cards=[]
    tags=sorted({t for r in rows for t in r["tags"]})
    for r in rows:
        src=os.path.relpath(preview_dir/r["preview_file"],out.parent).replace(os.sep,"/")
        source=r.get("source_url") or ""
        u=urlsplit(source)
        link=f'<a href="{esc(source)}" rel="noopener noreferrer">Fonte originale</a>' if u.scheme=="https" and u.hostname and not u.username and not u.password else ""
        approved = editorial.approved(r, reviews)
        state, label = ("approved", "Approvata") if approved else ("pending", "Da rivedere")
        reuse_label = "Riutilizzo da verificare" if not (r.get("download_allowed") and r.get("rights_evidence")) else "Evidenza diritti presente"
        print_link = verified_print_link(r, print_dir, print_ledger, out) if discovery and print_dir is not None and isinstance(print_ledger, dict) else ""
        cards.append(f'<article data-tags="{esc("|".join(r["tags"]))}" data-review="{state}" data-genre="{esc("|".join(r["corroborated"]))}" data-source="{esc(r.get("source"))}" data-score="{r["aesthetic_raw"]}"><img loading="lazy" src="{esc(src)}" alt="{esc(r.get("title"))}"><h2>{esc(r.get("title"))}</h2><p>{esc(r.get("artist"))} · {esc(r.get("source"))}</p><p>Tag visivi IA: {esc(", ".join(r["tags"])) or "—"}</p><p>Genere corroborato: {esc(", ".join(r["corroborated"])) or "—"}</p><p>Ricerca: {esc(", ".join(r["discovery"]))}</p><p>Indice estetico grezzo: {r["aesthetic_raw"]:.2f} · non calibrato</p>{link}{print_link}<p>{reuse_label}</p><p>Revisione artistica: {label}</p></article>')
    options="".join(f'<option value="{esc(t)}">{esc(t)}</option>' for t in tags)
    genres="".join(f'<option value="{esc(t)}">{esc(t)}</option>'
                   for t in sorted({genre for r in rows for genre in r["corroborated"]}))
    sources="".join(f'<option value="{esc(t)}">{esc(t)}</option>' for t in sorted({r.get("source","") for r in rows}))
    page='''<!doctype html><html lang="it"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>ArtDiscovery – revisione privata</title><style>
    *{box-sizing:border-box}body{font:16px system-ui;background:#171717;color:#eee;margin:0;padding:16px}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr));gap:16px}article{background:#242424;border:1px solid #444;border-radius:12px;padding:12px}article[hidden]{display:none}img{width:100%;height:280px;object-fit:contain;background:#111}h2{font-size:18px}a{color:#e9cf95}label{display:inline-block;margin:8px}select{font:inherit;max-width:90vw;padding:8px}</style>
    <h1>ArtDiscovery · Galleria privata</h1><p>Solo anteprime verificate. Gli indici AI non sono giudizi umani né previsioni social.</p>'''
    page+=f'<p id="count">{len(rows)} {"immagine" if len(rows)==1 else "immagini"}</p><label>Tag visivo <select id="tag"><option value="">Tutti</option>{options}</select></label><label>Genere corroborato <select id="genre"><option value="">Tutti</option>{genres}</select></label><label>Fonte <select id="source"><option value="">Tutte</option>{sources}</select></label><label>Revisione <select id="review"><option value="">Tutte</option><option value="approved">Approvate</option><option value="pending">Da rivedere</option></select></label><label>Indice estetico minimo <input type="number" step="0.1" id="score"></label><main>{"".join(cards)}</main>'
    page+='''<script>const tag=document.getElementById("tag"),source=document.getElementById("source"),genre=document.getElementById("genre"),review=document.getElementById("review"),score=document.getElementById("score");function filter(){let n=0;for(const card of document.querySelectorAll("article")){card.hidden=!!((tag.value&&!card.dataset.tags.split("|").includes(tag.value))||(genre.value&&!card.dataset.genre.split("|").includes(genre.value))||(source.value&&source.value!==card.dataset.source)||(review.value&&review.value!==card.dataset.review)||(score.value&&Number(card.dataset.score)<Number(score.value)));if(!card.hidden)n++}document.getElementById("count").textContent=n+(n===1?" immagine":" immagini")}tag.addEventListener("change",filter);[source,genre,review,score].forEach(input=>input.addEventListener("input",filter));</script></html>'''
    if discovery:
        visible = {r["id"] for r in rows}
        links = []
        for r in report.get("records", []):
            if r.get("id") in visible:
                continue
            source = r.get("source_url")
            if not isinstance(source, str):
                continue
            try:
                u = urlsplit(source)
                valid = u.scheme == "https" and u.hostname and not u.username and not u.password
            except ValueError:
                valid = False
            if valid:
                links.append(f'<li>{esc(r.get("title"))} · {esc(r.get("source"))} · <a href="{esc(source)}" rel="noopener noreferrer">Visualizza alla fonte</a></li>')
        page = page.replace("</html>", f'<section><h2>Opere da esplorare alla fonte ({len(links)})</h2><p>Nessun download o riutilizzo autorizzato da questo elenco.</p><ul>{"".join(links)}</ul></section></html>')
    tmp = out.with_suffix(".tmp")
    tmp.write_text(page,encoding="utf-8")
    tmp.replace(out)
    return len(rows)
def build_site(report, preview_dir, destination, reviews):
    """Package approved images only into a new, self-contained gallery directory."""
    import shutil
    import tempfile

    if destination.exists():
        raise FileExistsError("site build must be a new directory")
    destination.parent.mkdir(parents=True, exist_ok=True)
    selected = [r for r in entries(report, preview_dir) if editorial.approved(r, reviews)]
    with tempfile.TemporaryDirectory(dir=destination.parent) as temp:
        site = Path(temp) / "site"
        images = site / "images"
        images.mkdir(parents=True)
        for row in selected:
            shutil.copyfile(preview_dir / row["preview_file"], images / row["preview_file"])
        count = render({"records": selected}, images, site / "index.html", reviews, approved_only=True)
        if count != len(selected):
            raise ValueError("site preview changed during packaging")
        site.rename(destination)
    return count


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--report",type=Path,required=True)
    p.add_argument("--preview-dir",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--reviews", type=Path)
    p.add_argument("--approved-only", action="store_true")
    p.add_argument("--discovery", action="store_true", help="Private review and source links; never a production export")
    a=p.parse_args()
    if a.out.resolve().is_relative_to(Path(__file__).resolve().parents[2]): p.error("gallery must be outside repository")
    reviews = json.loads(a.reviews.read_text(encoding="utf-8")) if a.reviews else {}
    report = json.loads(a.report.read_text(encoding="utf-8"))
    count = render(report, a.preview_dir, a.out, reviews, approved_only=a.approved_only, discovery=a.discovery)
    print("GALLERY_HUMAN_REVIEW", json.dumps(editorial.review_agreement(
        [row for row in report.get("records", []) if "aesthetic_raw" in row], reviews)))
    print("GALLERY_VERIFIED_ENTRIES",count)
if __name__=="__main__": main()
