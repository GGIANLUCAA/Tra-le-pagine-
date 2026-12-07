"""Read-only photo release contract; no network and no publishing."""
import hashlib
import json
import re
import unicodedata

def norm(s):
    return " ".join(re.findall(r"\w+",unicodedata.normalize("NFKC",str(s or "")).casefold()))

def validate(drafts, *, published=(), require_approval=False):
    """Reject repeated works even if alternate crops have different file hashes."""
    works=set(published); ids=set(); sources=set(); images=set()
    if not drafts: raise ValueError("EMPTY_QUEUE")
    for pos,d in enumerate(drafts,1):
        if d.get("position")!=pos: raise ValueError("ORDER")
        ident=d.get("id")
        if not ident or ident in ids: raise ValueError("DUPLICATE_ID")
        ids.add(ident)
        work=(norm(d.get("artist")),norm(d.get("title")))
        if not all(work) or work in works: raise ValueError("DUPLICATE_WORK")
        works.add(work)
        a=d.get("images",[])
        if len(a)!=1: raise ValueError("ONE_PHOTO_PER_WORK")
        a=a[0]
        if a.get("license") not in {"CC0","Public Domain"}: raise ValueError("RIGHTS")
        for field in ("sha256","sourceSha256","thumbSha256"):
            if not re.fullmatch(r"[a-f0-9]{64}",str(a.get(field,""))): raise ValueError("HASH")
        if a["sourceSha256"] in sources: raise ValueError("REPEATED_SOURCE")
        if a["sha256"] in images: raise ValueError("DUPLICATE_BYTES")
        sources.add(a["sourceSha256"]);images.add(a["sha256"])
        if min(a.get("width",0),a.get("height",0))<1080:raise ValueError("RESOLUTION")
        if not d.get("caption") or not a.get("url"):raise ValueError("MISSING_PROVENANCE")
        if require_approval and d.get("decision")!="approve":raise ValueError("OWNER_APPROVAL_REQUIRED")
    return {"works":len(works)-len(published),"photos":len(images),"sources":len(sources)}

def package_digest(drafts):
    """Bind the final approval to exact ordered images, text and metadata."""
    return hashlib.sha256(json.dumps(drafts,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()

if __name__=="__main__":
    from pathlib import Path
    p=Path("integrations/video_library_laboratorio/facebook-preview-v1.mjs")
    line=next(l for l in p.read_text().splitlines() if l.startswith("const DRAFTS="))
    drafts=json.loads(line[len("const DRAFTS="):-1])
    print(json.dumps({**validate(drafts),"package_sha256":package_digest(drafts),"publish":False}))
