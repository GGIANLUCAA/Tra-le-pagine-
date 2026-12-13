#!/usr/bin/env python3
"""Read-only private R2 adapter for ArtVision NonStop. Never writes to R2.
Run only in authorized private Linux runtime with existing credential.
"""
import argparse
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from PIL import Image
import io
from artvision_photo_extract_private_v1 import PRIVATE, PREFIX, TOKEN, meta, list_prefix, get

SHA = re.compile(r"[a-f0-9]{64}")
def inventory():
    if not TOKEN:
        raise RuntimeError("existing ArtVision credential missing")
    if meta(PRIVATE, "domains/managed").get("enabled") is not False or meta(PRIVATE, "domains/custom").get("domains") != []:
        raise RuntimeError("private storage not confirmed")
    rows = {}
    for prefix in (PREFIX+"index/", PREFIX+"details-index/"):
        for obj in list_prefix(PRIVATE, prefix):
            key = obj["key"]
            if not key.startswith(prefix) or not key.endswith(".json"):
                continue
            doc = json.loads(get(PRIVATE, key, limit=8*1024*1024))
            for item in doc.get("items", []):
                photo = item.get("objects", {}).get("photo", {})
                k = item.get("key") or photo.get("key")
                sha = item.get("sha256") if item.get("key") else photo.get("sha256")
                if not k or not k.endswith(".jpg"): continue
                if not k.startswith(PREFIX) or not SHA.fullmatch(sha or ""):
                    raise RuntimeError("unverified manifest entry")
                if k in rows and rows[k] != sha:
                    raise RuntimeError("conflicting manifest checksum")
                rows[k] = sha
    # Recovered museum crops may be indexed directly in the private preview
    # rather than in the two historical extraction-manifest families.
    recovery = PREFIX+"museum-recovery/"
    for obj in list_prefix(PRIVATE, recovery):
        k = obj["key"]
        if not k.startswith(recovery) or not k.endswith(".jpg"):
            continue
        sha = Path(k).stem
        if not SHA.fullmatch(sha):
            raise RuntimeError("museum recovery key lacks content SHA")
        if k in rows and rows[k] != sha:
            raise RuntimeError("conflicting recovery checksum")
        rows[k] = sha
    by_sha = {}
    for k, sha in sorted(rows.items()):
        by_sha.setdefault(sha, []).append(k)
    return by_sha

def valid(b, sha):
    if hashlib.sha256(b).hexdigest() != sha: raise ValueError("checksum")
    with Image.open(io.BytesIO(b)) as im:
        if im.format != "JPEG": raise ValueError("format")
        im.load()

def atomic(p, data):
    fd, tmp = tempfile.mkstemp(dir=p.parent)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data); f.flush(); os.fsync(f.fileno())
        os.replace(tmp, p)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def sync(root, limit):
    rows = inventory()
    counts = dict(total=len(rows), cached=0, new=0, held=0, deferred=0)
    for sha, keys in rows.items():
        dest = root / (sha+".jpg")
        if dest.is_symlink(): raise RuntimeError("unexpected symlink")
        if dest.exists():
            try:
                valid(dest.read_bytes(),sha); counts["cached"]+=1; continue
            except (OSError,ValueError): pass
        if limit and counts["new"] >= limit:
            counts["deferred"]+=1; continue
        data = None
        for key in keys:
            try:
                b = get(PRIVATE,key,limit=20*1024*1024)
                valid(b,sha); data=b; break
            except (RuntimeError,OSError,ValueError): continue
        if data is None:
            counts["held"]+=1; continue
        atomic(dest,data); counts["new"]+=1
    return counts

if __name__ == "__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("cache",type=Path)
    ap.add_argument("--limit",type=int,default=200,help="new unique files per pilot run; zero for all")
    a=ap.parse_args()
    if a.limit<0: ap.error("negative limit")
    os.umask(0o077)
    a.cache.mkdir(parents=True,exist_ok=True,mode=0o700)
    print(json.dumps(sync(a.cache.resolve(),a.limit)),flush=True)
