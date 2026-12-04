"""Validate a bounded public WebAction request and execute the existing pilot."""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ID = re.compile(r"[a-z0-9][a-z0-9-]{0,62}")
TARGETS = {"iana", "met", "example", "met_image"}
ROOT = Path(__file__).resolve().parents[2]

def validate(data):
    if not isinstance(data, dict) or set(data) != {"version", "request_id", "action", "target"}:
        raise ValueError("unexpected request fields")
    if type(data["version"]) is not int or data["version"] != 1:
        raise ValueError("unsupported version")
    if not isinstance(data["request_id"], str) or not ID.fullmatch(data["request_id"]):
        raise ValueError("invalid request id")
    if data["action"] != "public_probe" or not isinstance(data["target"], str) or data["target"] not in TARGETS:
        raise ValueError("unsupported action or target")
    return data

def from_event(event):
    if not isinstance(event, dict) or event.get("ref") != "refs/heads/main":
        raise ValueError("only main push allowed")
    commits = event.get("commits", [])
    head = event.get("head_commit") or {}
    if len(commits) != 1 or head.get("id") != event.get("after"):
        raise ValueError("exactly one new request commit required")
    before, after = event.get("before"), event.get("after")
    if not all(isinstance(v, str) and re.fullmatch(r"[0-9a-f]{40}", v) for v in (before, after)):
        raise ValueError("invalid event SHAs")
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=ROOT, timeout=15)
    if git("rev-parse", "HEAD").decode().strip() != after:
        raise ValueError("checkout does not match request commit")
    parents = git("rev-list", "--parents", "-n", "1", after).decode().split()
    if parents != [after, before]:
        raise ValueError("request commit must have exactly the previous head as parent")
    fields = git("diff", "--no-renames", "--name-status", "-z", before, after, "--").decode().split("\0")
    if len(fields) != 3 or fields[0] != "A" or fields[2] != "":
        raise ValueError("request commit must only add one file")
    path = fields[1]
    if not isinstance(path, str) or not re.fullmatch(r"requests/webaction/[a-z0-9][a-z0-9-]{0,62}\.json", path):
        raise ValueError("invalid request path")
    f = ROOT / path
    if f.is_symlink() or not f.is_file() or f.stat().st_size > 2048 or not f.resolve().is_relative_to(ROOT / "requests/webaction"):
        raise ValueError("invalid request file")
    data = validate(json.loads(f.read_text()))
    if f.stem != data["request_id"]:
        raise ValueError("request id must match filename")
    return data

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--event", type=Path)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test == bool(args.event):
        parser.error("choose event or self-test")
    out = ROOT / "evidence"
    out.mkdir(exist_ok=True)
    receipt = {"status": "HOLD", "request_id": None}
    try:
        if args.self_test:
            data = validate({"version": 1, "request_id": "gateway-self-test", "action": "public_probe", "target": "met_image"})
        else:
            data = from_event(json.loads(args.event.read_text()))
        receipt.update(data)
        proc = subprocess.run([sys.executable, str(ROOT / "tools/webaction/pilot.py"), "--target", data["target"]], cwd=ROOT, timeout=100, check=False)
        report = json.loads((out / "report.json").read_text())
        passed = proc.returncode == 0 and report.get("external", {}).get(data["target"], {}).get("status") == "PASSED"
        receipt["status"] = "PASSED" if passed else "HOLD_TARGET"
    except Exception as exc:
        receipt["error_type"] = type(exc).__name__
        receipt["error"] = str(exc)[:300]
    finally:
        (out / "receipt.json").write_text(json.dumps(receipt, indent=2))
        print(json.dumps(receipt, indent=2))
    return 0 if receipt["status"] == "PASSED" else 1

if __name__ == "__main__":
    raise SystemExit(main())
