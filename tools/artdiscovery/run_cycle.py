"""One isolated ArtDiscovery cycle with persistent state and a private report."""
import argparse
import fcntl
import json
import subprocess
import sys
from pathlib import Path

import private_gallery
import review_queue
import review_form
import calibration_report
import cma_print_probe


HERE = Path(__file__).resolve().parent


def run(script, *args):
    subprocess.run([sys.executable, str(HERE / script), *map(str, args)], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state-dir", type=Path, required=True)
    parser.add_argument("--max-images", type=int, default=24, choices=range(1, 201), metavar="1..200")
    parser.add_argument("--apply-r2", action="store_true")
    parser.add_argument("--budget-snapshot", type=Path, help="Fresh account inventory required for live R2")
    parser.add_argument("--site-build", type=Path,
                        help="New static directory to build using independently approved previews")
    args = parser.parse_args()
    if args.apply_r2 and not args.budget_snapshot:
        parser.error("--apply-r2 requires --budget-snapshot")
    state = args.state_dir.resolve()
    repo = HERE.parents[1]
    if state.is_relative_to(repo) or (args.site_build and args.site_build.resolve().is_relative_to(repo)):
        parser.error("state and site build must be outside the repository")
    if args.site_build and args.site_build.exists():
        parser.error("--site-build must be a new directory")
    state.mkdir(mode=0o700, parents=True, exist_ok=True)
    db, report, previews = (state / name for name in ("catalog.db", "report.json", "previews"))
    with (state / "cycle.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            parser.exit(75, "An ArtDiscovery cycle is already running for this state directory.\n")
        run("archive_v2.py", "--db", db, "--out", report, "--preview-dir", previews,
            "--max-images", args.max_images, "--vision", "--resume",
            *(("--nga-cache",state / "nga-catalog") if (state / "nga-catalog" / "objects.csv").is_file() and (state / "nga-catalog" / "published_images.csv").is_file() else ()))
        report_data = json.loads(report.read_text(encoding="utf-8"))
        reviews_path = state / "reviews.json"
        reviews = json.loads(reviews_path.read_text(encoding="utf-8")) if reviews_path.exists() else {}
        # Retain high-resolution museum print JPEGs under the existing cycle lock.
        # These are private local files, not originals or verified cloud objects.
        try:
            if cma_print_probe.HOST in report_data.get("cycle", {}).get("image_hosts_on_cooldown", []):
                print_result = {"status": "HOST_COOLDOWN", "remote_writes": 0}
            else:
                print_result = cma_print_probe.acquire_catalog_prints(
                    report_data, state / "museum-prints", state / "museum-print-ledger.json", reviews=reviews)
        except (OSError, ValueError) as exc:
            print_result = {"status": "HOLD", "error": type(exc).__name__, "remote_writes": 0}
        print_tmp = state / "museum-print-report.json.tmp"
        print_tmp.write_text(json.dumps(print_result, ensure_ascii=False, indent=2), encoding="utf-8")
        print_tmp.replace(state / "museum-print-report.json")
        print("PRIVATE_MUSEUM_PRINTS", json.dumps({k:v for k,v in print_result.items() if k != "receipts"}), flush=True)
        # Private discovery includes permitted review-only previews and source references.
        ledger_path = state / "museum-print-ledger.json"
        try:
            print_ledger = json.loads(ledger_path.read_text(encoding="utf-8")) if ledger_path.exists() else {}
        except (OSError, ValueError):
            print_ledger = {}
        count = private_gallery.render(report_data, previews, state / "gallery.html", reviews, discovery=True,
                                       print_dir=state / "museum-prints", print_ledger=print_ledger)
        print("PRIVATE_GALLERY_IMAGES", count, flush=True)
        queue = review_queue.sample(report_data, previews, reviews)
        # Keep the blinded queue private; never include it in public site builds.
        queue_path = state / "review-queue.json"
        tmp = state / "review-queue.json.tmp"
        tmp.write_text(json.dumps(queue, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(queue_path)
        print("PRIVATE_BLIND_REVIEW_QUEUE", queue["count"], flush=True)
        review_form.render(queue, previews, state / "review.html")
        print("PRIVATE_REVIEW_FORM", queue["count"], flush=True)
        calibration = calibration_report.compare(report_data, previews, reviews)
        calibration_tmp = state / "calibration.json.tmp"
        calibration_tmp.write_text(json.dumps(calibration, ensure_ascii=False, indent=2), encoding="utf-8")
        calibration_tmp.replace(state / "calibration.json")
        print("PRIVATE_CALIBRATION", calibration["status"], flush=True)
        if args.site_build:
            count = private_gallery.build_site(report_data, previews, args.site_build, reviews)
            print("APPROVED_SITE_IMAGES", count, flush=True)
        benchmark = repo / "research/visionevideo-apify-crossplatform-engagement-recovery-20261130.json"
        allowlist = repo / "integrations/meta-reels-v3/learning-labels.json"
        owner = state / "owner-metrics.json"
        run("social.py", "--benchmark", benchmark, "--allowlist", allowlist, "--out", state / "social.json",
            *(("--owner-metrics", owner) if owner.exists() else ()))
        run("r2_archive.py", "--report", report, "--preview-dir", previews, "--out", state / "r2-plan.json",
            *(("--apply", "--ledger", state / "r2-verified.json", "--budget-snapshot", args.budget_snapshot) if args.apply_r2 else ()))


if __name__ == "__main__":
    main()
