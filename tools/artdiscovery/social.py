"""Read-only benchmarks and observed, comparable owner cohorts."""
from collections import defaultdict
from datetime import datetime
from statistics import median


def label_matches(label, platform, fmt):
    if platform == "facebook" and fmt == "reel" and "platform" not in label:
        return label.get("format") in {"cinema", "critico", "storico", "documentario"}
    return label.get("platform") == platform and label.get("content_format") == fmt


def competitor_summary(benchmark):
    seen = set()
    groups = defaultdict(list)
    for section in benchmark.get("sections", []):
        for row in section["records"]:
            data = row["data"]
            if row["tag"] == "IG_REEL":
                platform, key, views = "instagram", data["shortCode"], data.get("videoPlayCount")
            elif row["tag"] == "ENGAGEMENT":
                platform, key, views = "facebook", data["id"], None
            else:
                continue
            if (platform, key) in seen:
                continue
            seen.add((platform, key))
            groups[platform].append(views)
    return {platform: {"reels": len(rows),
                       "plays_observed": sum(type(value) is int for value in rows),
                       "median_observed_plays": median([value for value in rows if type(value) is int])
                       if any(type(value) is int for value in rows) else None}
            for platform, rows in groups.items()}


def age_days(post):
    def parse(value):
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    return (parse(post["observed_at"]) - parse(post["published_at"])).total_seconds() / 86400


def owner_summary(posts, allowlist):
    cohorts = defaultdict(dict)
    for post in posts:
        platform, fmt = post["platform"], post["format"]
        native_id = str(post["id"])
        label = allowlist.get(native_id, {})
        if (platform not in {"facebook", "instagram"} or fmt not in {"static", "reel"}
                or post.get("legacy") is not False or post.get("promoted") is not False
                or not label_matches(label, platform, fmt)
                or not label.get("evidence_ref") or not 6 <= age_days(post) <= 8):
            continue
        counts = [post.get(k) for k in ("reach", "shares", "saves")]
        if type(counts[0]) is not int or counts[0] <= 0:
            continue
        if not any(type(value) is int and value >= 0 for value in counts[1:]):
            continue
        metrics = {name: 1000 * value / counts[0] for name, value in zip(("shares", "saves"), counts[1:])
                   if type(value) is int and value >= 0}
        key = f"{platform}/{fmt}/{label.get('format', 'unspecified')}"
        previous = cohorts[key].get(native_id)
        if previous is None or abs(age_days(post) - 7) < previous[0]:
            cohorts[key][native_id] = abs(age_days(post) - 7), metrics
    return {key: {"eligible_posts": len(group),
                  "status": "OBSERVATIONAL" if len(group) >= 30 else "EXPLORATORY",
                  "metrics": {metric: {"sample": len(values),
                                       "median_per_1000_reach": round(median(values), 2)}
                              for metric in ("shares", "saves")
                              if (values := [m[metric] for _, m in group.values() if metric in m])}}
            for key, group in cohorts.items()}


def main():
    import argparse
    import json
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--benchmark", type=Path, required=True)
    parser.add_argument("--allowlist", type=Path, required=True)
    parser.add_argument("--owner-metrics", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.resolve().is_relative_to(Path(__file__).resolve().parents[2]):
        parser.error("social report must be outside repository")
    data = {
        "historical_competitors": competitor_summary(json.loads(args.benchmark.read_text(encoding="utf-8"))),
        "owner_cohorts": owner_summary(
            json.loads(args.owner_metrics.read_text(encoding="utf-8")) if args.owner_metrics else [],
            json.loads(args.allowlist.read_text(encoding="utf-8"))),
        "automatic_rule_changes": False,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    temp = args.out.with_suffix(".tmp")
    temp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    temp.replace(args.out)


if __name__ == "__main__":
    main()
