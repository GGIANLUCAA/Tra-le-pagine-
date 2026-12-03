"""Score-blind artistic review queue, using verified local previews only."""
import hashlib
from collections import defaultdict, deque

from private_gallery import entries


def _key(value):
    return hashlib.sha256(("artdiscovery-review-v1:" + value).encode()).hexdigest()


def sample(report, preview_dir, reviews=None, limit=30):
    """Return a deterministic, stratified, private queue; never grant approval."""
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("review limit must be 1..100")
    reviews = reviews or {}
    groups = defaultdict(list)
    rows = sorted(entries(report, preview_dir), key=lambda r:r["id"])
    reviewed = set()
    for row in rows:
        digest = row["preview_sha256"]
        review = reviews.get(row["id"], {})
        if (review.get("preview_sha256") == digest and review.get("reviewer")
                and review.get("decision") in ("approved", "rejected")
                and type(review.get("artistic_rating")) is int
                and 1 <= review["artistic_rating"] <= 5):
            reviewed.add(digest)
    seen = set(reviewed)
    for row in rows:
        digest = row["preview_sha256"]
        if digest in seen:
            continue
        seen.add(digest)
        for genre in row["corroborated"] or ["exploration"]:
            groups[genre].append(row)
    queues = {}
    for genre, cohort in sorted(groups.items()):
        ordered = sorted(cohort, key=lambda r:(r["aesthetic_raw"], r["id"]))
        bands = defaultdict(list)
        for i, row in enumerate(ordered):
            band = min(2, 3*i//len(ordered)) if len(ordered)>1 else 1
            bands[band].append(row)
        for band, records in bands.items():
            queues[(genre,band)] = deque(sorted(records,
                key=lambda r:_key(genre+r["preview_sha256"])))
    chosen = []
    used = set()
    while queues and len(chosen)<limit:
        for group in list(queues):
            queue = queues[group]
            while queue and queue[0]["preview_sha256"] in used:
                queue.popleft()
            if queue and len(chosen)<limit:
                row = queue.popleft()
                digest = row["preview_sha256"]
                used.add(digest)
                chosen.append({"id":row["id"],"preview_sha256":digest,
                               "preview_file":row["preview_file"],
                               "decision":"pending"})
            if not queue:
                del queues[group]
    return {"status":"UNCALIBRATED", "count":len(chosen),
            "items":sorted(chosen,key=lambda r:_key(r["preview_sha256"])),
            "upload_authorized":False}
