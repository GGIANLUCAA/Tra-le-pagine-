"""Muse bridge request validation; no network, credentials or side effects."""
import json
import re
from pathlib import Path

OPERATIONS = frozenset(("bridge_ping", "meta_auth_check"))
FIELDS = frozenset(("request_id", "operation", "dry_run",
                    "approved_by_gianluca", "approval_reference", "params"))

def unique_pairs(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("DUPLICATE_KEY")
        out[key] = value
    return out

def validate(raw):
    if len(raw) > 4096:
        raise ValueError("REQUEST_TOO_LARGE")
    r = json.loads(raw, object_pairs_hook=unique_pairs)
    if type(r) is not dict or set(r) != FIELDS:
        raise ValueError("INVALID_SCHEMA")
    i, op = r["request_id"], r["operation"]
    if type(i) is not str or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", i):
        raise ValueError("INVALID_ID")
    if type(op) is not str or op not in OPERATIONS:
        raise ValueError("OPERATION_NOT_ALLOWLISTED")
    if (r["dry_run"] is not True or r["approved_by_gianluca"] is not False
            or r["approval_reference"] != "" or r["params"] != {}):
        raise ValueError("READ_ONLY_PILOT_REJECTED")
    return i, op

def load_request(root):
    root = Path(root)
    queue = root / "queue"
    reqdir = queue / "muse_requests"
    p = reqdir / "current.json"
    receipts = queue / "muse_receipts"
    if any(x.is_symlink() for x in (queue, reqdir, p, receipts)):
        raise ValueError("SYMLINK_REJECTED")
    if not p.is_file() or p.stat().st_size > 4096:
        raise ValueError("INVALID_REQUEST_FILE")
    i, op = validate(p.read_bytes())
    dest = receipts / (i + ".json")
    return i, op, not (dest.exists() or dest.is_symlink())
