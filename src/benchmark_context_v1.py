"""Read cached benchmark evidence without network access or rule changes."""
import argparse
import json
from pathlib import Path

FORMATS = {"cinema_standard", "cinema_museum", "critico_standard", "critico_museum"}
FLAGS = ("automatic_requests", "automatic_rule_promotion", "publication_authority", "rights_override")


def context(data, format_id):
    if format_id not in FORMATS:
        raise ValueError("Unknown format")
    if data.get("schema") != "artvision-benchmark-cache-v1":
        raise ValueError("Invalid cache schema")
    if any(data.get("policy", {}).get(k) is not False for k in FLAGS):
        raise ValueError("Unsafe or incomplete cache policy")
    if not isinstance(data.get("observations"), list):
        raise ValueError("Observations must be a list")
    seen, hints = set(), []
    for row in data["observations"]:
        if row["id"] in seen or row["type"] != "descriptive":
            raise ValueError("Duplicate or non-descriptive observation")
        seen.add(row["id"])
        if not row["runs"] or not row["limits"] or not row["formats"] or not set(row["formats"]) <= FORMATS:
            raise ValueError("Incomplete evidence or invalid format")
        if format_id in row["formats"]:
            hints.append({k: row[k] for k in ("id", "finding", "hypothesis", "limits", "runs")})
    return {"format": format_id, "snapshot_date": data["snapshot_date"],
            "advisory_only": True, "hints": hints, "source": data["source"],
            "network_calls": 0, "rules_changed": False,
            "publication_authorized": False, "qa_executed": False}


# Compare actual, explicitly observed feature labels within matched cohorts.
# This is a research helper, not a causal model or a publication gate.
def compare_feature(rows, feature, metric="views", minimum=5):
    from collections import defaultdict
    from statistics import median
    import math
    if not isinstance(rows, list) or not isinstance(feature, str) or not feature.strip():
        raise ValueError("Invalid comparison input")
    if metric not in ("views", "shares_per_reach", "follows_per_reach"):
        raise ValueError("Unsupported metric")
    if type(minimum) is not int or minimum < 5:
        raise ValueError("Minimum cohort size is five per group")
    cohorts = defaultdict(lambda: {True: [], False: []})
    seen = set()
    excluded = defaultdict(int)
    def count(value):
        return type(value) is int and value >= 0
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Invalid record")
        uid = row.get("post_id")
        if not isinstance(uid, str) or not uid.strip() or uid in seen:
            raise ValueError("Missing or duplicate post ID")
        seen.add(uid)
        fields = ("page_id", "platform", "format", "source_ref", "period_id")
        if any(not isinstance(row.get(k), str) or not row[k].strip() for k in fields):
            excluded["missing_provenance"] += 1
            continue
        hours = row.get("window_hours")
        if type(hours) is not int or hours <= 0 or row.get("fixed_window_verified") is not True:
            excluded["unmatched_window"] += 1
            continue
        # Unknown promotion is a separate cohort, never called organic.
        promotion = row.get("promotion")
        if promotion not in ("organic_verified", "paid", "unknown"):
            excluded["unknown_promotion_status"] += 1
            continue
        labels = row.get("features")
        if not isinstance(labels, dict) or type(labels.get(feature)) is not bool:
            excluded["feature_not_observed"] += 1
            continue
        if metric == "views":
            value = row.get("views")
            if not count(value):
                excluded["metric_unavailable"] += 1
                continue
        else:
            numerator = row.get("shares" if metric == "shares_per_reach" else "follows")
            denominator = row.get("reach")
            if not count(numerator) or not count(denominator) or denominator == 0:
                excluded["metric_unavailable"] += 1
                continue
            value = numerator / denominator
            if not math.isfinite(value):
                excluded["metric_unavailable"] += 1
                continue
        key = (row["page_id"], row["platform"], row["format"], hours,
               row["period_id"], promotion)
        cohorts[key][labels[feature]].append((value, uid, row["source_ref"]))
    comparisons = []
    insufficient = 0
    for key, groups in sorted(cohorts.items()):
        yes, no = groups[True], groups[False]
        if len(yes) < minimum or len(no) < minimum:
            insufficient += 1
            continue
        a, b = median(x[0] for x in yes), median(x[0] for x in no)
        comparisons.append({
            "cohort": dict(zip(("page_id", "platform", "format", "window_hours",
                                "period_id", "promotion"), key)),
            "with_n": len(yes), "without_n": len(no),
            "with_median": a, "without_median": b,
            "ratio": a / b if b > 0 else None,
            "direction": "higher" if a > b else "lower" if a < b else "equal",
            "evidence": [{"post_id": x[1], "source_ref": x[2]} for x in yes + no],
        })
    # Repeated windows on the same page do not count as independent pages.
    page_sets = defaultdict(set)
    for result in comparisons:
        page_sets[(result["cohort"]["platform"], result["cohort"]["format"],
                   result["cohort"]["promotion"])].add(result["cohort"]["page_id"])
    # Do not pool incompatible platforms, formats or promotion classes.
    signals = []
    for key, pages in sorted(page_sets.items()):
        if len(pages) < 2:
            continue
        matched = [r for r in comparisons if
                   (r["cohort"]["platform"], r["cohort"]["format"], r["cohort"]["promotion"]) == key]
        directions = {r["direction"] for r in matched}
        if len(directions) == 1 and "equal" not in directions:
            signals.append({"platform": key[0], "format": key[1], "promotion": key[2],
                            "pages": len(pages), "direction": next(iter(directions))})
    return {"feature": feature, "metric": metric, "input_count": len(rows),
            "status": "REPLICATED_ASSOCIATION" if signals else
                      "EXPLORATORY_ONLY" if comparisons else "INSUFFICIENT_DATA",
            "comparisons": comparisons, "signals": signals,
            "insufficient_cohorts": insufficient, "excluded": dict(excluded),
            "causal": False, "rules_changed": False, "publication_authorized": False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cache", type=Path)
    p.add_argument("--format", required=True, choices=sorted(FORMATS))
    args = p.parse_args()
    print(json.dumps(context(json.loads(args.cache.read_text(encoding="utf-8")), args.format), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
