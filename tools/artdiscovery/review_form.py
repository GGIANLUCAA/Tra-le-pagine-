"""Local score-blind review page. No network calls, storage credentials or publishing."""
import argparse
import hashlib
import html
import json
import os
import re
from pathlib import Path

HEX = re.compile(r"[a-f0-9]{64}")

def render(queue, preview_dir, out):
    root = Path(preview_dir).resolve()
    out = Path(out)
    cards = []
    seen = set()
    seen_digests = set()
    for item in queue["items"]:
        digest = item.get("preview_sha256", "")
        name = item.get("preview_file", "")
        ident = item.get("id")
        if (not isinstance(ident,str) or not ident or not HEX.fullmatch(digest)
                or not re.fullmatch(r"[a-f0-9]{64}\.jpg",name)
                or item.get("decision") != "pending" or ident in seen or digest in seen_digests):
            raise ValueError("invalid review queue item")
        path = root / name
        if path.is_symlink() or path.resolve().parent != root or not path.is_file():
            raise ValueError("missing or unsafe preview")
        if not 0 < path.stat().st_size <= 8_000_000 or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError("preview integrity mismatch")
        seen.add(ident)
        seen_digests.add(digest)
        src = html.escape(os.path.relpath(path,out.parent.resolve()),quote=True)
        cards.append(f'<article data-id="{html.escape(ident,quote=True)}" data-sha="{digest}">'
                     f'<img src="{src}" alt="Opera {len(cards)+1}" loading="lazy">'
                     f'<label>Valutazione artistica <select><option value="">Non valutata</option>'
                     '<option value="1">1 – Debole</option><option value="2">2 – Modesta</option>'
                     '<option value="3">3 – Interessante</option><option value="4">4 – Molto bella</option>'
                     '<option value="5">5 – Straordinaria</option></select></label>'
                     '<label>Selezione artistica <select class="decision"><option value="">Non scelta</option>'
                     '<option value="approved">Da conservare</option><option value="rejected">Da scartare dalla selezione</option>'
                     '</select></label></article>')
    if queue.get("count") != len(cards) or len(cards)>100:
        raise ValueError("invalid queue count")
    page = '''<!doctype html><html lang="it"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ArtDiscovery — revisione alla cieca</title><style>
*{box-sizing:border-box}body{font:16px system-ui;color:#eee;background:#161616;padding:16px;margin:0}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,290px),1fr));gap:16px}article{border:1px solid #444;border-radius:12px;padding:12px}img{width:100%;height:300px;object-fit:contain;background:#111}label{display:block;margin:10px 0}input,select,button{font:inherit;padding:10px;max-width:100%}select{width:100%}button{margin:12px 0}p{line-height:1.5}</style>
<h1>Revisione artistica alla cieca</h1><p>Giudica soltanto l'immagine: bellezza, originalità, emozione e composizione. I punteggi AI sono nascosti. La scelta non autorizza pubblicazione o cancellazione di file.</p>
<label>Nome del revisore <input id="reviewer" maxlength="100" autocomplete="off"></label>
<button id="save">Esporta valutazioni JSON</button><p id="status" role="status"></p><main>'''
    page += "".join(cards) + '''</main><script>
document.getElementById("save").addEventListener("click",()=>{
 const reviewer=document.getElementById("reviewer").value.trim(),status=document.getElementById("status");
 if(!reviewer){status.textContent="Inserisci il nome del revisore.";return;}
 const result=Object.create(null);
 for(const card of document.querySelectorAll("article")){
   const rating=card.querySelector("select").value,decision=card.querySelector(".decision").value;
   if(!rating&&!decision)continue;
   if(!rating||!decision){status.textContent="Completa entrambe le scelte delle immagini valutate.";return;}
   result[card.dataset.id]={preview_sha256:card.dataset.sha,reviewer,decision,artistic_rating:Number(rating)};
 }
 if(!Object.keys(result).length){status.textContent="Nessuna valutazione da esportare.";return;}
 const url=URL.createObjectURL(new Blob([JSON.stringify(result,null,2)],{type:"application/json"}));
 const a=document.createElement("a");a.href=url;a.download="reviews-artistic.json";a.click();URL.revokeObjectURL(url);
 status.textContent=Object.keys(result).length+" valutazioni preparate. Nessuna pubblicazione autorizzata.";
});
</script></html>'''
    out.parent.mkdir(parents=True,exist_ok=True)
    tmp=out.with_suffix(".tmp")
    tmp.write_text(page,encoding="utf-8")
    tmp.replace(out)
    return len(cards)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--queue",type=Path,required=True)
    p.add_argument("--preview-dir",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    if a.out.resolve().is_relative_to(Path(__file__).resolve().parents[2]):
        p.error("review page must remain outside repository")
    if a.out.resolve()==a.queue.resolve(): p.error("distinct output required")
    print("PRIVATE_REVIEW_FORM",render(json.loads(a.queue.read_text()),a.preview_dir,a.out))

if __name__=="__main__":
    main()
