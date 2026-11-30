"""Read-only V4 shadow report. No gate authority, no file writes, no network."""
import argparse
import hashlib
import json
from pathlib import Path
from contextual_feedback_v1 import evaluate
from benchmark_context_v1 import context


def verify_index(index, root):
    if index.get("schema") != "visionevideo-policy-index-v4-pilot" or index.get("status") != "shadow_only":
        raise ValueError("Invalid policy index")
    for key in ("rules_changed", "production_integrated", "publication_authorized"):
        if index.get("flags", {}).get(key) is not False:
            raise ValueError("Invalid authority flag")
    root = Path(root).resolve()
    sources = index["source_blobs"]
    if not sources:
        raise ValueError("Missing sources")
    changed = []
    for path, expected in sources.items():
        p = (root / path).resolve()
        if Path(path).is_absolute() or not p.is_relative_to(root) or not p.is_file():
            changed.append(path)
            continue
        b = p.read_bytes()
        digest = hashlib.sha1(b"blob " + str(len(b)).encode() + b"\0" + b).hexdigest()
        if digest != expected:
            changed.append(path)
    return changed


def shadow(index, cache, records, root, *, format, video_id, version):
    changed = verify_index(index, root)
    return {
        "schema": "visionevideo-v4-shadow-v1",
        "status": "SOURCE_REVIEW_REQUIRED" if changed else "SHADOW_CONTEXT_ONLY",
        "changed_or_missing_sources": changed,
        "policy_review_required": [r["id"] for r in index["resolutions"] if r["status"] == "review_required"],
        "benchmark": context(cache, format),
        "memory": evaluate(records, format=format, video_id=video_id, version=version),
        "production_authorized": False, "publication_authorized": False,
        "rules_changed": False, "qa_executed": False
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=Path("."))
    p.add_argument("--ledger", type=Path, required=True)
    p.add_argument("--format", required=True)
    p.add_argument("--video-id", required=True)
    p.add_argument("--version", required=True)
    a = p.parse_args()
    def load(path):
        return json.loads(path.read_text(encoding="utf-8"))
    report = shadow(load(a.root / "config/visionevideo_policy_index_v4_pilot.json"),
                    load(a.root / "research/visionevideo_benchmark_cache_v1.json"),
                    load(a.ledger), a.root, format=a.format,
                    video_id=a.video_id, version=a.version)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
