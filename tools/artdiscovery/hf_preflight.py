"""Offline HF migration gate. No credentials, network calls or upload capability.

A successful planning result is not authorization and does not prove a provider
has granted permissions. Evidence must come from a verified account preflight.
"""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import re
from urllib.parse import urlsplit

from hf_storage_budget import GB, BUCKET


def preflight(snapshot, receipts, directory, now=None):
    now = now or datetime.now(timezone.utc)
    reasons = []
    def hold(reason):
        if reason not in reasons:
            reasons.append(reason)

    if snapshot.get("account") != "gian00" or snapshot.get("bucket") != BUCKET:
        hold("ACCOUNT_OR_BUCKET_UNVERIFIED")
    for flag in ("inventory_complete", "free_tier_verified", "zero_cost_verified",
                 "scoped_bucket_write_verified", "private_bucket_verified", "terms_verified"):
        if snapshot.get(flag) is not True:
            hold(flag.upper())
    if not isinstance(snapshot.get("evidence_ref"), str) or not snapshot["evidence_ref"].strip():
        hold("MISSING_EVIDENCE")
    try:
        stamp = datetime.fromisoformat(snapshot["observed_at"].replace("Z", "+00:00"))
        if not 0 <= (now - stamp).total_seconds() <= 3600:
            hold("STALE_INVENTORY")
    except (ValueError, KeyError, TypeError, AttributeError):
        hold("INVALID_INVENTORY_TIME")
    used = snapshot.get("account_bytes")
    free_limit = snapshot.get("free_limit_bytes")
    valid_quota = (type(used) is int and used >= 0 and type(free_limit) is int and free_limit > 0)
    if not valid_quota:
        hold("QUOTA_UNKNOWN")
    root = Path(directory).resolve()
    items = {}
    seen_ids = set()
    for row in receipts.get("receipts", []):
        if row.get("status") != "ORIGINAL_LOCAL_VERIFIED":
            continue
        sha = row.get("sha256")
        size = row.get("bytes")
        ident = row.get("id")
        key = "originals/sha256/" + str(sha) + ".jpg"
        source = urlsplit(row.get("source_url") or "")
        original = urlsplit(row.get("original_url") or "")
        if (row.get("asset_kind") != "original" or not isinstance(sha, str)
                or not re.fullmatch(r"[a-f0-9]{64}", sha)
                or type(size) is not int or not 0 < size <= 25_000_000
                or not isinstance(ident, str) or not re.fullmatch(r"met:[0-9]+", ident)
                or row.get("object_key") != key
                or row.get("rights_evidence") != "MET Open Access isPublicDomain=true"
                or source.scheme != "https" or source.netloc not in ("www.metmuseum.org", "metmuseum.org")
                or original.scheme != "https" or original.netloc != "images.metmuseum.org"):
            hold("INVALID_ORIGINAL_RECEIPT")
            continue
        path = root / (sha + ".jpg")
        try:
            if (path.is_symlink() or path.resolve().parent != root
                    or not path.is_file() or path.stat().st_size != size
                    or hashlib.sha256(path.read_bytes()).hexdigest() != sha):
                hold("LOCAL_BYTES_MISMATCH")
                continue
        except OSError:
            hold("LOCAL_BYTES_MISSING")
            continue
        if ident in seen_ids:
            hold("DUPLICATE_WORK_ID")
        seen_ids.add(ident)
        items.setdefault(sha, {"object_key":"artdiscovery/"+key,"sha256":sha,"bytes":size,
                               "id":ident,"asset_kind":"original",
                               "source_url":row["source_url"],"original_url":row["original_url"],
                               "rights_evidence":row["rights_evidence"]})
    pending = sum(item["bytes"] for item in items.values())
    if len(items) != 100:
        hold("PILOT_REQUIRES_100_DISTINCT_ORIGINALS")
    projected = used + pending if valid_quota else None
    if projected is not None and projected >= min(95 * GB, free_limit):
        hold("FREE_CAPACITY_HOLD")
    return {"status":"HOLD" if reasons else "OFFLINE_PLAN_READY_NOT_AUTHORIZED",
            "reasons":reasons,"bucket":BUCKET,"distinct_local_originals":len(items),
            "pending_bytes_conservative":pending,"projected_account_bytes":projected,
            "warning_80gb":projected is not None and projected >= 80 * GB,
            "manifest":sorted(items.values(),key=lambda item:item["object_key"]),
            "cloud_written":0,"upload_authorized":False}
