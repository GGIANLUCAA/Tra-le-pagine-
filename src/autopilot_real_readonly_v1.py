"""Read-only pilot for actual public GitHub Actions metadata. No inference or dispatch."""
import json
import os
import urllib.request
from urllib.parse import urlencode
from pathlib import Path
import hashlib

REPO = "GGIANLUCAA/Tra-le-pagine-"
PATHS = {
    ".github/workflows/artvision-owner-source-research-v4.yml": "source research",
    ".github/workflows/video-library-enrich.yml": "library metadata",
    ".github/workflows/video-library-r2-import.yml": "library import",
    ".github/workflows/wow-lab-isolated-v1.yml": "isolated visual lab",
    ".github/workflows/artvision-aman-jean-portrait-cinema-review-v1.yml": "private cinema candidate",
}
BASE = "https://api.github.com/repos/" + REPO

def get(path, **params):
    req = urllib.request.Request(BASE + path + ("?" + urlencode(params) if params else ""),
        headers={"Authorization": "Bearer " + os.environ["GH_TOKEN"],
                 "Accept": "application/vnd.github+json",
                 "X-GitHub-Api-Version": "2022-11-28"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.load(resp)

def decision(run, jobs, artifacts, rules_ok=True):
    if not rules_ok:
        return "VERIFY", "Current rules could not be established"
    if run["status"] != "completed":
        return "WAIT", "Workflow still active"
    conclusion = run.get("conclusion")
    if conclusion == "success":
        return "VERIFY", "Workflow success is not proof of video QA, rights or playable media"
    if conclusion == "failure":
        return "VERIFY", "Inspect failure and determine recoverability before any repair"
    if conclusion in {"skipped", "cancelled", "neutral"}:
        return "VERIFY", "Check condition, intentional cancellation or superseding run; do not rerun blindly"
    return "VERIFY", "Unknown or incomplete result"

def main():
    assert decision({"status":"in_progress"}, [], [])[0] == "WAIT"
    assert decision({"status":"completed","conclusion":"success"}, [], [])[0] == "VERIFY"
    assert decision({"status":"completed","conclusion":"failure"}, [], [])[0] == "VERIFY"
    assert decision({"status":"completed","conclusion":"skipped"}, [], [])[0] == "VERIFY"
    rules = {}
    for p in ("AGENTS.md", "docs/REGOLE_ATTIVE.md"):
        meta = get("/contents/" + p, ref="main")
        if not meta.get("sha"):
            raise ValueError("RULES_SHA_MISSING")
        rules[p] = meta["sha"]
    runs = get("/actions/runs", branch="main", per_page=50)["workflow_runs"]
    selected = {}
    for r in runs:
        if r.get("path") in PATHS and r["path"] not in selected:
            selected[r["path"]] = r
    rows = []
    for path, role in PATHS.items():
        if path not in selected:
            rows.append({"role":role, "decision":"VERIFY", "reason":"No run in latest 50", "run_id":None})
            continue
        r = selected[path]
        base = "/actions/runs/" + str(r["id"])
        j = get(base + "/jobs", per_page=100)
        a = get(base + "/artifacts", per_page=100)
        jobs = j.get("jobs", [])
        artifacts = a.get("artifacts", [])
        d, why = decision(r, jobs, artifacts)
        row = {"role": role, "run_id":r["id"], "status":r["status"],
               "conclusion":r.get("conclusion"), "decision":d, "reason":why,
               "jobs_count":j.get("total_count"), "artifacts_count":a.get("total_count"),
               "failed_steps":sum(1 for job in jobs for step in job.get("steps", []) if step.get("conclusion")=="failure"),
               "unexpired_artifacts":sum(not x.get("expired", True) for x in artifacts),
               "metadata_truncated":j.get("total_count",0)>len(jobs) or a.get("total_count",0)>len(artifacts),
               "head_sha":r["head_sha"], "updated_at":r["updated_at"]}
        rows.append(row)
        print("OBSERVATION=" + json.dumps(row, sort_keys=True))
    report = {"scope":"read-only public GitHub metadata; no video or log content inspected",
              "rules_blob_sha":rules,"observations":rows,"dispatch_enabled":False,"inference_calls":0}
    out = Path("autopilot-readonly-report.json")
    out.write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
        f.write("## AutoPilot — read-only real workflow audit\n\n")
        f.write("| Process | Run | Conclusion | Recommendation | Artifacts |\n|---|---|---|---|---|\n")
        for r in rows:
            rid = r.get("run_id")
            link = "[%s](https://github.com/%s/actions/runs/%s)" % (rid, REPO, rid) if rid else "Unavailable"
            f.write("| %s | %s | %s | %s | %s |\n" % (r["role"], link, r.get("conclusion"), r["decision"],r.get("artifacts_count","?")))
        f.write("\nNo reruns, publication, paid APIs or video approval. Artifacts listed, not downloaded or validated.\n")
    print("READONLY_OK; observed=" + str(len(selected)) + "; dispatch=0; inference=0; report_sha256=" + hashlib.sha256(out.read_bytes()).hexdigest())

if __name__ == "__main__":
    main()
