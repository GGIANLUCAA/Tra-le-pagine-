"""Shared preventive policy for Meta private scans and final release.

No network, no credentials, no media modification. A successful result is
permission to continue checking, never proof of rights or publication.
Use the active audio quarantine before every first Meta upload (even DRAFT).
"""
import re
import unicodedata

# Current owner quarantine covers the author/catalogue, not just Calmant.
# Known ISRCs are a secondary guard, not a complete catalogue.
QUARANTINE = re.compile(
    r"mac[\s\W_]*leod|incompetech|\bUSUAN(?:1100859|1500027|1700033|1100235|1100748|1100238|1100646|1100731)\b",
    re.I,
)

# 08/12: specific recording/title under precautionary review, not a finding of infringement.
# Match plain credit, slug or URL, including escaped spaces/underscores.
UNTOLD_STORIES_HOLD = re.compile(r"\buntold[\s_\-]+stories\b", re.I)

def quarantined_music(*fields):
    return any(QUARANTINE.search(unicodedata.normalize("NFKC", x))
               or UNTOLD_STORIES_HOLD.search(unicodedata.normalize("NFKC", x))
               for x in fields if isinstance(x, str))

def check_before_private_scan(record):
    """Require evidence references; callers still verify their underlying receipts.

    Never infer a rights clearance from a CC license, native NO_MATCH,
    owner art approval, or a missing credit.
    """
    if not isinstance(record, dict):
        return {"decision": "HOLD", "errors": ["PRESCAN_RECORD_MISSING"]}
    errors = []
    for field in ("work_id", "track", "composer", "music_source", "license_ref",
                  "recording_rights_ref", "artwork_rights_ref", "authorization_ref",
                  "caption"):
        if not isinstance(record.get(field), str) or not record[field].strip():
            errors.append("PRESCAN_MISSING_" + field.upper())
    for field in ("export_sha256", "recording_sha256"):
        if not re.fullmatch(r"[a-f0-9]{64}", str(record.get(field, ""))):
            errors.append("PRESCAN_BAD_" + field.upper())
    if record.get("worldwide_commercial_rights_verified") is not True:
        errors.append("PRESCAN_RIGHTS_HOLD")
    if quarantined_music(*(record.get(k) for k in (
            "track", "composer", "music_source", "license_ref", "isrc", "caption"))):
        errors.append("QUARANTINED_MUSIC_HOLD")
    if record.get("format") not in ("cinema", "critico", "storico", "documentario"):
        errors.append("PRESCAN_FORMAT_HOLD")
    if record.get("format") == "critico" and (
        record.get("voice_commercial_rights_verified") is not True
        or not isinstance(record.get("voice_rights_ref"), str)
        or not record["voice_rights_ref"].strip()):
        errors.append("PRESCAN_VOICE_RIGHTS_HOLD")
    return {"decision": "HOLD" if errors else "PASS", "errors": errors}

def require_before_private_scan(record):
    result = check_before_private_scan(record)
    if result["decision"] != "PASS":
        raise ValueError(",".join(result["errors"]))
    return result
