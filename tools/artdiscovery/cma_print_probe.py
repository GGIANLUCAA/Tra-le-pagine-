"""Cleveland official print JPEG pilot, independent of Met originals and HF."""
import json
import math
import hashlib
import os
import tempfile
from pathlib import Path
import re
import time
from urllib.parse import urlsplit
from urllib.error import HTTPError, URLError
from urllib.request import build_opener, Request
from originals_verify import NoRedirect, verify
import pilot

HOST="openaccess-cdn.clevelandart.org"
CAP=15_000_000

def candidate(row):
    accession=row.get("accession_number")
    if row.get("share_license_status")!="CC0" or row.get("type")!="Painting":
        return None
    if not isinstance(accession,str) or not re.fullmatch(r"[A-Za-z0-9.()-]{1,80}",accession):
        return None
    if type(row.get("id")) is not int or row["id"]<=0:
        return None
    images=row.get("images") or {}
    url=(images.get("print") or {}).get("url") or ""
    u=urlsplit(url)
    if u.scheme!="https" or u.netloc!=HOST or u.query or u.fragment or u.path!=f"/{accession}/{accession}_print.jpg":
        return None
    return {"id":"cma:"+str(row["id"]),"title":row.get("title"),
        "image_url":url,"source_url":"https://www.clevelandart.org/art/"+accession,
        "rights_evidence":"CMA CC0","asset_kind":"museum_print_jpeg"}

def download(url,cap):
    u=urlsplit(url)
    if u.scheme!="https" or u.netloc!=HOST or u.query or u.fragment or not u.path.endswith("_print.jpg"):
        raise ValueError("unexpected URL")
    with build_opener(NoRedirect()).open(Request(url,headers={"User-Agent":pilot.UA,"Accept":"image/jpeg"}),timeout=25) as res:
        if res.headers.get_content_type()!="image/jpeg":
            raise ValueError("not JPEG response")
        data=res.read(cap+1)
        if len(data)>cap:
            raise ValueError("byte cap")
        return data

def retain_print(directory, row, data, meta):
    """Retain verified bytes locally, without overwriting an existing asset."""
    directory = Path(directory).resolve()
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    name = meta["sha256"] + ".jpg"
    path = directory / name
    if hashlib.sha256(data).hexdigest() != meta["sha256"] or len(data) != meta["bytes"]:
        raise ValueError("unverified local bytes")
    if path.is_symlink():
        raise ValueError("unexpected symlink")
    if not path.exists():
        with tempfile.NamedTemporaryFile(dir=directory, delete=False) as handle:
            tmp = Path(handle.name)
            handle.write(data)
        try:
            # Atomically install without overwriting an existing key.
            try:
                os.link(tmp, path)
            except FileExistsError:
                pass
        finally:
            tmp.unlink(missing_ok=True)
    if path.is_symlink() or not path.is_file() or path.stat().st_size != meta["bytes"]:
        raise ValueError("local print length mismatch")
    if hashlib.sha256(path.read_bytes()).hexdigest() != meta["sha256"]:
        raise ValueError("local print digest mismatch")
    return {"local_file": name, "local_verified": True}


def probe(search=pilot.api,fetch=download,delay=time.sleep, *, directory=None):
    rows={}
    errors=[]
    for term in ("woman","children","landscape"):
        try:
            doc=search("https://openaccess-api.clevelandart.org/api/artworks/",
                {"q":term,"type":"Painting","cc0":1,"has_image":1,"limit":8,"skip":0})
            for raw in doc["data"][:8]:
                r=candidate(raw)
                if r:
                    rows.setdefault(r["id"],r)
        except (HTTPError,URLError,ValueError) as exc:
            errors.append({"stage":"metadata","http":getattr(exc,"code",None),"error":type(exc).__name__})
            if getattr(exc,"code",None) in (403,429):
                break
        delay(1)
    receipts=[]
    total=0
    for r in list(rows.values())[:6]:
        if total>=50_000_000:
            break
        try:
            cap=min(CAP,50_000_000-total)
            data=fetch(r["image_url"],cap)
            if len(data)>cap:
                raise ValueError("byte cap")
            total+=len(data)
            meta=verify(data)
            retained = retain_print(directory, r, data, meta) if directory is not None else {}
            receipts.append({**r,**meta,**retained,"status":"PRINT_JPEG_VERIFIED"})
        except (HTTPError,URLError,ValueError,OSError) as exc:
            receipts.append({"id":r["id"],"status":"HOLD" if getattr(exc,"code",None) in (403,429) else "ERROR","http":getattr(exc,"code",None),"error":type(exc).__name__})
            if getattr(exc,"code",None) in (403,429):
                break
        delay(1)
    good=[r for r in receipts if r["status"]=="PRINT_JPEG_VERIFIED"]
    return {"eligible":len(rows),"verified":len(good),"distinct":len({r["sha256"] for r in good}),"source_bytes":total,"cloud_written":0,"original_tiff_verified":0,"receipts":receipts,"errors":errors}

def acquire_catalog_prints(report, directory, ledger_path, *, fetch=download,
                           delay=time.sleep, max_items=6, max_bytes=50_000_000, reviews=None):
    """Reuse cataloged, visually analyzed painting candidates and retain private JPEGs.
    A verified prior receipt suppresses network retrieval of the same source asset.
    """
    if not 1 <= max_items <= 6 or not 1 <= max_bytes <= 50_000_000:
        raise ValueError("invalid print acquisition budget")
    directory, ledger_path = Path(directory).resolve(), Path(ledger_path).resolve()
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    ledger_path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    ledger = json.loads(ledger_path.read_text(encoding="utf-8")) if ledger_path.exists() else {}
    if not isinstance(ledger, dict):
        raise ValueError("invalid print ledger")
    used = sum(p.stat().st_size for p in directory.glob("*.jpg") if p.is_file())
    receipts, seen, attempted = [], set(), 0
    received = 0
    retained = 0
    reused = 0

    def checkpoint():
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=ledger_path.parent, delete=False) as handle:
            tmp = Path(handle.name)
            json.dump(ledger, handle, ensure_ascii=False, indent=2)
        tmp.replace(ledger_path)

    # A recorded review applies only to the exact preview it assessed.
    reviews = reviews or {}
    def matched_review(row):
        review = reviews.get(row.get("id"), {})
        digest = row.get("preview_sha256", "")
        if (isinstance(review, dict) and isinstance(digest, str)
                and re.fullmatch(r"[a-f0-9]{64}", digest)
                and review.get("preview_sha256") == digest and review.get("reviewer")):
            return review
        return {}

    def priority(row):
        review = matched_review(row)
        rating = review.get("artistic_rating")
        approved = review.get("decision") == "approved"
        rating = rating if type(rating) is int and 1 <= rating <= 5 else 0
        raw = row.get("aesthetic_raw")
        raw = raw if type(raw) in (float, int) and math.isfinite(raw) else float("-inf")
        return (not approved, -rating, row.get("owner_priority") is not True, -raw, str(row.get("id", "")))

    for row in sorted(report.get("records", []), key=priority):
        if matched_review(row).get("decision") == "rejected":
            continue
        if (row.get("source") != "CMA" or row.get("analysis_status") != "VISUAL_V2_UNCALIBRATED"
                or not row.get("download_allowed") or row.get("rights_evidence") != "CMA CC0"):
            continue
        r = candidate(row.get("museum_print_candidate") or {})
        if not r or r["id"] != row.get("id") or r["source_url"] != row.get("source_url") or r["id"] in seen:
            continue
        seen.add(r["id"])
        prior = ledger.get(r["id"], {})
        if prior.get("image_url") == r["image_url"] and prior.get("source_url") == r["source_url"]:
            sha = prior.get("sha256", "")
            if isinstance(sha, str) and re.fullmatch(r"[a-f0-9]{64}", sha):
                path = directory / (sha + ".jpg")
                if (not path.is_symlink() and path.is_file() and path.stat().st_size == prior.get("bytes")
                        and path.stat().st_size <= CAP and hashlib.sha256(path.read_bytes()).hexdigest() == sha):
                    reused += 1
                    continue
                if path.exists() or path.is_symlink():
                    receipts.append({"id": r["id"], "status": "LOCAL_INTEGRITY_HOLD"})
                    continue
        cap = min(CAP, max_bytes-received, 500_000_000-used)
        if attempted >= max_items or cap <= 0:
            break
        attempted += 1
        try:
            data = fetch(r["image_url"], cap)
            if len(data) > cap:
                raise ValueError("byte cap")
            received += len(data)
            meta = verify(data)
            saved = retain_print(directory, r, data, meta)
            receipt = {**r, **meta, **saved, "status": "PRINT_JPEG_VERIFIED"}
            ledger[r["id"]] = receipt
            checkpoint()
            receipts.append(receipt)
            retained += 1
            used = sum(p.stat().st_size for p in directory.glob("*.jpg") if p.is_file())
        except (HTTPError, URLError, ValueError, OSError) as exc:
            receipts.append({"id": r["id"], "status": "HOLD", "http": getattr(exc, "code", None),
                             "error": type(exc).__name__})
            if getattr(exc, "code", None) in (403, 429):
                break
        finally:
            delay(1)
    return {"attempted": attempted, "new_local_receipts": retained, "reused": reused,
            "source_bytes": received, "local_storage_bytes": used,
            "remote_writes": 0, "receipts": receipts}


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, help="Persistent private local print directory")
    parser.add_argument("--out", type=Path, help="Private JSON receipt path")
    args = parser.parse_args()
    if any(p and p.resolve().is_relative_to(Path(__file__).resolve().parents[2])
           for p in (args.directory, args.out)):
        parser.error("image bytes and receipts must remain outside the repository")
    result=probe(directory=args.directory)
    if args.out:
        args.out.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=args.out.parent, delete=False) as handle:
            tmp = Path(handle.name)
            json.dump(result, handle, ensure_ascii=False, indent=2)
        tmp.replace(args.out)
    print("CMA_PRINT_PROBE",json.dumps(result,ensure_ascii=False))
    if not result["distinct"]:
        raise SystemExit(2)
