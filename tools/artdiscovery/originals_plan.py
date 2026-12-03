"""Plan a private pilot with up to 100 high-resolution Met Open Access images."""
import argparse
import hashlib
import json
import math
import re
from pathlib import Path
from urllib.parse import urlsplit


def plan(report, limit):
    def score(row):
        value = row.get("aesthetic_raw")
        if (row.get("analysis_status") == "VISUAL_V2_UNCALIBRATED"
                and type(value) in (float, int) and math.isfinite(value)):
            return value
        return None

    def priority(row):
        value = score(row)
        return value is None, -(value or 0), row["id"]

    fields = ("id", "title", "artist", "source_url", "rights_evidence", "original_url")
    candidates = []
    for row in report["records"]:
        if (row.get("source") != "MET" or not re.fullmatch(r"met:[0-9]+", row.get("id", ""))
                or row.get("download_allowed") is not True
                or row.get("rights_evidence") != "MET Open Access isPublicDomain=true"
                or row.get("analysis_status") == "POSSIBLE_DUPLICATE"):
            continue
        url = urlsplit(row.get("original_url") or "")
        if (url.scheme != "https" or url.netloc != "images.metmuseum.org"
                or not url.path.lower().endswith((".jpg", ".jpeg")) or url.query or url.fragment):
            continue
        candidates.append(row)

    selected = []
    seen_ids, seen_urls = set(), set()
    for row in sorted(candidates, key=priority):
        url = row["original_url"]
        if row["id"] in seen_ids or url in seen_urls:
            continue
        seen_ids.add(row["id"])
        seen_urls.add(url)
        item = {key: row.get(key) for key in fields}
        item.update(aesthetic_raw=score(row), original_sha256=None)
        selected.append(item)

    items = selected[:limit]
    return {"schema": 1, "status": "PLAN_ONLY", "target": limit, "eligible": len(selected),
            "selected": len(items), "visually_analyzed": sum(row["aesthetic_raw"] is not None for row in items),
            "originals_verified": 0, "items": items}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--limit", type=int, default=100, choices=range(1, 101), metavar="1..100")
    args = parser.parse_args()
    if args.out.resolve().is_relative_to(Path(__file__).resolve().parents[2]):
        parser.error("pilot plan must be outside the repository")
    if args.report.resolve() == args.out.resolve():
        parser.error("use a distinct output file")
    raw = args.report.read_bytes()
    result = plan(json.loads(raw), args.limit)
    result["source_report_sha256"] = hashlib.sha256(raw).hexdigest()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    tmp = args.out.with_suffix(".tmp")
    tmp.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(args.out)
    print(json.dumps({key: value for key, value in result.items() if key != "items"}))


if __name__ == "__main__":
    main()
