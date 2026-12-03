"""Measure 1,000 verified ArtDiscovery previews on an isolated runner."""
import argparse
import hashlib
import json
import time
from pathlib import Path

from PIL import Image

import archive_v2
import pilot


def verified(catalog, directory, digests):
    added = {}
    for row in catalog.all():
        digest = row.get("preview_sha256")
        if (row.get("analysis_status") != "VISUAL_V2_UNCALIBRATED" or not digest
                or digest in digests or digest in added):
            continue
        path = directory / row["preview_file"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Preview SHA256 mismatch for {row['id']}")
        with Image.open(path) as image:
            image.verify()
        added[digest] = {"source": row["source"], "bytes": path.stat().st_size,
                         "source_sha256": row["sha256"]}
    return added


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state-dir", type=Path, required=True)
    parser.add_argument("--target", type=int, default=1000, choices=range(1, 1001), metavar="1..1000")
    parser.add_argument("--cycles", type=int, default=8, choices=range(1, 9), metavar="1..8")
    args = parser.parse_args()
    state = args.state_dir.resolve()
    if state.is_relative_to(Path(__file__).resolve().parents[2]):
        parser.error("benchmark state must be outside repository")
    directory = state / "previews"
    started = time.monotonic()
    evidence = {}
    cycles = []
    vision = archive_v2.AestheticVision()
    for _ in range(args.cycles):
        catalog = archive_v2.Catalog(state / "catalog.db")
        try:
            errors = archive_v2.collect_resume(catalog, list(pilot.GENRES), ["cma", "commons"], 16)
            stats = archive_v2.run_analysis(catalog, vision, 180, directory)
            evidence.update(verified(catalog, directory, evidence))
        finally:
            catalog.close()
        cycles.append({**stats, "source_errors": errors, "verified_cumulative": len(evidence)})
        print("BENCHMARK_PROGRESS", json.dumps(cycles[-1]), flush=True)
        if len(evidence) >= args.target:
            break
    result = {"target": args.target, "verified": len(evidence), "elapsed_seconds": round(time.monotonic() - started, 2),
              "preview_bytes": sum(item["bytes"] for item in evidence.values()),
              "cycles": cycles, "unique_preview_sha256": sorted(evidence)}
    (state / "benchmark.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    if len(evidence) < args.target:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
