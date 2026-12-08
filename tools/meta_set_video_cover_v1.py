#!/usr/bin/env python3
"""Set the VisioneVideo lock-v1 cover on one existing Page video/Reel.

Fail-closed, single-write, no retry. Default is dry-run (reads only).
Reuses tools/meta_page_auth_v3.resolve_page_token() from this repo:
the Page token is derived in-memory from META_USER_ACCESS_TOKEN2 and
never printed or stored. Receipt contains no token and no CDN URI.

Meta endpoint (Graph API reference, Video Thumbnails):
  POST /{video_id}/thumbnails   multipart: source=<image>, is_preferred=true
  GET  /{video_id}/thumbnails   readback: id,is_preferred,width,height,uri
Limits: max 10 MB, video must be associated with a Page, same aspect
ratio as the video recommended. Create permissions per reference:
pages_read_user_content, pages_manage_engagement, pages_show_list
(App or Page token). Whether a Reel/scheduled video honours the
preferred thumbnail in the grid is NOT guaranteed by the reference:
verify visually after the first real run.
"""
import argparse, hashlib, io, json, re, sys, time
from pathlib import Path
from urllib.parse import urlparse

import requests
from PIL import Image, ImageChops, ImageOps, ImageStat

PAGE_ID = "1510949542095441"  # visionevideo
WARM_BLACK = (13, 12, 10)      # #0D0C0A lock v1
MAE_MATCH = 8.0                # visual-match threshold (existing repair v2)

receipt = {"state": "START", "page_id": PAGE_ID, "writes": 0}


def save(path, state):
    receipt["state"] = state
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(receipt, ensure_ascii=False, indent=2))
    print("COVER_STATE:", state, flush=True)


def fail(path, state):
    save(path, state)
    sys.exit(1)


def validate_cover(path, expected_sha):
    data = Path(path).read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    receipt["cover_sha256"] = sha
    receipt["cover_bytes"] = len(data)
    if expected_sha and sha != expected_sha.lower():
        raise ValueError("COVER_SHA_MISMATCH")
    if len(data) > 10_000_000:
        raise ValueError("COVER_OVER_10MB")
    im = Image.open(io.BytesIO(data))
    fmt = im.format
    im.verify()
    rgb = Image.open(io.BytesIO(data)).convert("RGB")
    if fmt not in ("JPEG", "PNG"):
        raise ValueError("COVER_FORMAT_NOT_JPEG_PNG")
    if rgb.size != (1080, 1920):
        raise ValueError("COVER_NOT_1080x1920")
    for xy in [(0, 0), (1079, 0), (0, 1919), (1079, 1919)]:
        px = rgb.getpixel(xy)
        if any(abs(px[i] - WARM_BLACK[i]) > 12 for i in range(3)):
            raise ValueError("COVER_BACKGROUND_NOT_WARM_BLACK")
    # Gold frame edges (lock v1: x 90-990, y 90-1270, 3px border).
    # Sample edge midpoints 1px inside: generators differ by 1px on the
    # outer corner (989/1269 vs 990/1270), midpoints are gold in both.
    for xy in [(540, 91), (540, 1269), (91, 600), (989, 600)]:
        r, g, b = rgb.getpixel(xy)
        if not (r > 120 and g > 90 and b < r - 30):
            raise ValueError("COVER_GOLD_FRAME_NOT_FOUND")
    receipt["cover_format"] = fmt
    return data, rgb


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video-id", default="")
    ap.add_argument("--post-id", default="",
                    help="Page post id (numeric or PAGE_POST); video resolved from attachment")
    ap.add_argument("--cover", required=True, help="path in repo, lock v1 1080x1920")
    ap.add_argument("--expected-sha256", default="")
    ap.add_argument("--title-contains", default="",
                    help="guard: substring required in video title/description")
    ap.add_argument("--apply", action="store_true",
                    help="perform the single thumbnail write (default: dry-run)")
    ap.add_argument("--allow-scheduled", action="store_true",
                    help="allow target whose post is not yet published (untested on Reels)")
    ap.add_argument("--receipt", default="stage/cover_receipt.json")
    a = ap.parse_args()
    receipt["dry_run"] = not a.apply

    try:
        cover_bytes, cover_img = validate_cover(a.cover, a.expected_sha256)
    except (OSError, ValueError) as e:
        fail(a.receipt, str(e) if str(e).startswith("COVER_") else "COVER_INVALID")

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    try:
        from meta_page_auth_v3 import resolve_page_token, MetaAuthError
    except ImportError:
        fail(a.receipt, "PRIMARY_AUTH_MODULE_MISSING")
    try:
        version, token, _auth = resolve_page_token()
    except MetaAuthError:
        fail(a.receipt, "PRIMARY_AUTH_BLOCKED")
    base = f"https://graph.facebook.com/{version}/"

    def graph(method, path, **kw):
        try:
            r = requests.request(method, base + path,
                                 headers={"Authorization": "Bearer " + token},
                                 timeout=35, allow_redirects=False, **kw)
            j = r.json()
        except (requests.RequestException, ValueError):
            return None, None
        if r.status_code != 200 or "error" in j:
            e = j.get("error", {}) if isinstance(j, dict) else {}
            print("GRAPH_ERROR", path, r.status_code,
                  e.get("code"), e.get("error_subcode"), flush=True)
            return None, r.status_code
        return j, r.status_code

    video_id = a.video_id.strip()
    if a.post_id.strip():
        pid = a.post_id.strip()
        if not re.fullmatch(r"\d+(_\d+)?", pid):
            fail(a.receipt, "POST_ID_INVALID")
        post, _ = graph("GET", pid, params={
            "fields": "id,is_published,scheduled_publish_time,"
                      "attachments{target,media_type,type}"})
        if not post:
            fail(a.receipt, "POST_NOT_READABLE")
        receipt["post_id"] = str(post.get("id", pid))
        receipt["post_is_published"] = post.get("is_published")
        if post.get("scheduled_publish_time"):
            receipt["scheduled_publish_time"] = post["scheduled_publish_time"]
        targets = [str((x.get("target") or {}).get("id", ""))
                   for x in post.get("attachments", {}).get("data", [])]
        targets = [t for t in targets if t.isdecimal()]
        if video_id and targets and video_id not in targets:
            fail(a.receipt, "POST_VIDEO_MISMATCH")
        if not video_id:
            if len(targets) != 1:
                fail(a.receipt, "VIDEO_NOT_RESOLVED_FROM_POST")
            video_id = targets[0]
        if post.get("is_published") is False and not a.allow_scheduled:
            fail(a.receipt, "POST_NOT_PUBLISHED_NO_ALLOW_SCHEDULED")
    if not video_id.isdecimal():
        fail(a.receipt, "VIDEO_ID_INVALID")
    receipt["video_id"] = video_id

    meta, _ = graph("GET", video_id,
                    params={"fields": "id,title,description,status,from"})
    if not meta or str(meta.get("id")) != video_id:
        fail(a.receipt, "VIDEO_NOT_VERIFIED")
    owner = str((meta.get("from") or {}).get("id", ""))
    if owner and owner != PAGE_ID:
        fail(a.receipt, "VIDEO_NOT_ON_PAGE")
    if a.title_contains:
        hay = (str(meta.get("title", "")) + " " +
               str(meta.get("description", ""))).lower()
        if a.title_contains.lower() not in hay:
            fail(a.receipt, "TITLE_GUARD_MISMATCH")
    status = meta.get("status", {}) or {}
    receipt["video_status"] = status.get("video_status")
    if status.get("video_status") != "ready":
        fail(a.receipt, "VIDEO_NOT_READY")

    def preferred_mae():
        j, _ = graph("GET", video_id + "/thumbnails",
                     params={"fields": "id,is_preferred,width,height,uri",
                             "limit": 100})
        if not j or "data" not in j:
            return None, None
        rows = [x for x in j["data"] if x.get("is_preferred")]
        if len(rows) != 1:
            return None, len(rows)
        uri = rows[0].get("uri", "")
        host = urlparse(uri).hostname or ""
        if urlparse(uri).scheme != "https" or not any(
                host == d or host.endswith("." + d)
                for d in ("fbcdn.net", "fbsbx.com", "facebook.com")):
            return None, 1
        try:
            r = requests.get(uri, timeout=20, allow_redirects=False)
            if r.status_code != 200 or len(r.content) > 10_000_000:
                return None, 1
            remote = Image.open(io.BytesIO(r.content)).convert("RGB")
            if abs(remote.width / remote.height - 9 / 16) > 0.08:
                return None, 1
            x = ImageOps.fit(cover_img, (108, 192))
            y = ImageOps.fit(remote, (108, 192))
            mae = round(sum(ImageStat.Stat(
                ImageChops.difference(x, y)).mean) / 3, 2)
            return mae, 1
        except (requests.RequestException, OSError, ValueError):
            return None, 1

    before, n_pref = preferred_mae()
    receipt["preferred_count_before"] = n_pref
    receipt["before_image_mae"] = before
    if n_pref is None:
        fail(a.receipt, "CANNOT_READ_THUMBNAILS")
    if before is not None and before <= MAE_MATCH:
        save(a.receipt, "ALREADY_VISUAL_MATCH_NO_WRITE")
        return
    if not a.apply:
        save(a.receipt, "DRY_RUN_OK_WOULD_WRITE")
        return

    save(a.receipt, "WRITE_REQUEST")
    receipt["writes"] = 1
    name = "cover.jpg" if receipt["cover_format"] == "JPEG" else "cover.png"
    mime = "image/jpeg" if name.endswith("jpg") else "image/png"
    r, _code = graph("POST", video_id + "/thumbnails",
                     data={"is_preferred": "true"},
                     files={"source": (name, cover_bytes, mime)})
    if not r or not (r.get("id") or r.get("success")):
        fail(a.receipt, "COVER_WRITE_NOT_CONFIRMED_NO_RETRY")
    receipt["thumbnail_return_id"] = str(r.get("id", ""))
    save(a.receipt, "COVER_WRITE_ACCEPTED")
    for _ in range(6):
        after, _n = preferred_mae()
        receipt["after_image_mae"] = after
        if after is not None and after <= MAE_MATCH:
            save(a.receipt, "PREFERRED_COVER_VISUAL_MATCH")
            return
        time.sleep(5)
    fail(a.receipt, "PREFERRED_RENDER_NOT_VERIFIED_NO_RETRY")


if __name__ == "__main__":
    main()
