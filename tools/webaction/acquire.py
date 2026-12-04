"""Bounded acquisition of a public-domain MET image, with byte-level evidence."""
import hashlib
import io
import warnings
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request

MAX_BYTES = 20 * 1024 * 1024
MAX_PIXELS = 40_000_000

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("image redirects are not permitted")

def checked_url(record):
    if record.get("isPublicDomain") is not True:
        raise ValueError("museum public-domain flag required")
    url = record.get("primaryImage")
    if not isinstance(url, str):
        raise ValueError("missing image URL")
    u = urlsplit(url)
    if (u.scheme != "https" or u.netloc != "images.metmuseum.org"
            or not u.path.startswith("/CRDImages/") or not u.path.lower().endswith((".jpg", ".jpeg"))
            or u.query or u.fragment or "%" in u.path or ".." in u.path):
        raise ValueError("image URL outside fixed museum policy")
    return url

def inspect_image(raw):
    from PIL import Image
    if not 0 < len(raw) <= MAX_BYTES:
        raise ValueError("invalid image byte size")
    with warnings.catch_warnings():
        warnings.simplefilter("error", Image.DecompressionBombWarning)
        with Image.open(io.BytesIO(raw)) as im:
            w, h = im.size
            if im.format != "JPEG" or min(w, h) < 800 or w * h > MAX_PIXELS:
                raise ValueError("image outside technical quality bounds")
            im.verify()
        with Image.open(io.BytesIO(raw)) as im:
            im.load()
    return {"format": "JPEG", "width": w, "height": h, "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest()}

def acquire(record, out):
    url = checked_url(record)
    req = Request(url, headers={"User-Agent": "WebAction public museum pilot/1.0", "Accept": "image/jpeg"})
    with build_opener(NoRedirect()).open(req, timeout=20) as res:
        if res.status != 200 or res.geturl() != url or res.headers.get_content_type() != "image/jpeg":
            raise ValueError("unexpected image response")
        raw = res.read(MAX_BYTES + 1)
    result = inspect_image(raw)
    path = Path(out) / "met-original.jpg"
    path.write_bytes(raw)
    return {**result, "source_url": url, "file": path.name, "artistic_review": "pending", "rights_review": "pending"}
