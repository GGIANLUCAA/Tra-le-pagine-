"""Offline, fail-closed integration of GraphPost and Facebook MCP; no Meta writes."""
from __future__ import annotations
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from graphpost.facebook import Facebook
from facebook_mcp import FacebookGraphAPI

PAGE = "1510949542095441"
REEL_MAX = 90

def digest(path: Path) -> str:
    with path.open("rb") as fh:
        return hashlib.file_digest(fh, "sha256").hexdigest()

def checked_plan(*, media_root, video, cover, video_sha, cover_sha, duration_s,
                 requested_kind, when, title, caption, rights_confirmed=False,
                 qa_confirmed=False, owner_authorized=False):
    root = Path(media_root).resolve(strict=True)
    files = []
    for p, sha, ext in ((video, video_sha, ".mp4"), (cover, cover_sha, ".jpg")):
        f = Path(p).resolve(strict=True)
        if not f.is_relative_to(root) or not f.is_file() or f.suffix.lower()!=ext:
            raise ValueError("Media outside permitted root or wrong extension")
        if digest(f) != sha:
            raise ValueError("Media SHA mismatch")
        files.append(f)
    if not all((rights_confirmed, qa_confirmed, owner_authorized)):
        raise ValueError("Rights, QA and owner authorization required")
    if requested_kind not in ("video", "reel") or not 3 <= duration_s:
        raise ValueError("Invalid media kind or duration")
    if requested_kind=="reel" and duration_s>REEL_MAX:
        raise ValueError("Reel exceeds documented API limit; select Page video explicitly")
    if when.tzinfo is None or when.utcoffset() is None:
        raise ValueError("Explicit time zone required")
    if (when.astimezone(timezone.utc)-datetime.now(timezone.utc)).total_seconds()<900:
        raise ValueError("Schedule in past or too close; no publish-now fallback")
    spec={"network":"facebook","kind":requested_kind,"video":str(files[0]),
          "cover_image":str(files[1]),"duration_s":duration_s,
          "title":title,"caption":caption}
    # GraphPost routing inspected; reject any silent conversion.
    route=Facebook(None,PAGE).route(spec)
    if route!=requested_kind:
        raise ValueError("Implicit media conversion refused")
    return {"page_id":PAGE,"spec":spec,"scheduled_for":when.isoformat(),
            "video_sha256":video_sha,"cover_sha256":cover_sha,
            "state":"PLAN_ONLY","live_write_enabled":False}

def read_audit(client: FacebookGraphAPI, title_fragments: tuple[str,...]):
    """Read-only evidence, never certify absence if the upstream cap was reached."""
    scheduled=client.get_scheduled_posts(limit=100,max_items=500)
    recent=client.get_recent_posts(limit=100)
    def matching(rows):
        return [r for r in rows if any(s.casefold() in str(r.get("message","")).casefold()
                                       for s in title_fragments)]
    return {"scheduled_matches":matching(scheduled),"recent_matches":matching(recent),
            "scheduled_cap_reached":len(scheduled)>=500,
            "recent_cap_reached":len(recent)>=100,
            "scope":"upstream returned rows only","state":"READ_ONLY"}
