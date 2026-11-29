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


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cache", type=Path)
    p.add_argument("--format", required=True, choices=sorted(FORMATS))
    args = p.parse_args()
    print(json.dumps(context(json.loads(args.cache.read_text(encoding="utf-8")), args.format), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
