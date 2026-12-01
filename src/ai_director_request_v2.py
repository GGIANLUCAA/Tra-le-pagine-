#!/usr/bin/env python3
"""Parse a single GitHub-committed, explicitly free AI Director V2 review request.

No GitHub API dispatch, no shell execution, no media generation.
A push event can only select the exact JSON added/changed in that commit.
"""
from __future__ import annotations
import argparse
import json
import os
import re
import subprocess
from pathlib import Path

FORMATS = {"giuliano", "artvision_4x1", "storia_rivive", "wow_lab", "documentario"}
PATH = re.compile(r"requests/ai_director_v2/[a-z0-9][a-z0-9_-]{0,69}\.json\Z")
ARTIFACT = re.compile(r"[A-Za-z0-9_.-]{1,160}\Z")


def validate_request(obj):
    required = {"schema", "producer_run_id", "video_format", "artifact_name",
                "publish", "external_paid_calls"}
    if not isinstance(obj, dict) or set(obj) not in (required, required | {"private_stage"}):
        raise ValueError("Invalid request fields")
    if obj["schema"] != "ai-director-review-request-v1":
        raise ValueError("Wrong schema")
    if type(obj["producer_run_id"]) is not int or not 1 <= obj["producer_run_id"] <= 999999999999:
        raise ValueError("Invalid producer run id")
    if obj["video_format"] not in FORMATS:
        raise ValueError("Unknown review format")
    if not isinstance(obj["artifact_name"], str) or not ARTIFACT.fullmatch(obj["artifact_name"]):
        raise ValueError("Exact artifact name required for requested replay")
    if obj["publish"] is not False or obj["external_paid_calls"] is not False:
        raise ValueError("Publication and paid calls forbidden")
    if "private_stage" in obj:
        s = obj["private_stage"]
        if not isinstance(s, dict) or set(s) != {"filename", "work", "sha256", "bytes", "allow_create", "legacy_cordelia"}:
            raise ValueError("Invalid private staging contract")
        if not isinstance(s["filename"], str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,150}\.mp4", s["filename"]):
            raise ValueError("Invalid private filename")
        if not isinstance(s["work"], str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,79}", s["work"]):
            raise ValueError("Invalid private work")
        if not isinstance(s["sha256"], str) or not re.fullmatch(r"[a-f0-9]{64}", s["sha256"]):
            raise ValueError("Invalid private hash")
        if type(s["bytes"]) is not int or not 1 <= s["bytes"] <= 90*1024*1024:
            raise ValueError("Invalid private size")
        if type(s["allow_create"]) is not bool or type(s["legacy_cordelia"]) is not bool:
            raise ValueError("Invalid staging flags")
        if s["legacy_cordelia"] and (s["allow_create"] or s["work"] != "cordelia" or s["sha256"] != "4550bec70fd3581ad22db367decb42eb448b0ef0770cf08806ce39bd78d9d5ef"):
            raise ValueError("Legacy object is read-only and exact")
    return obj


def changed_request(root, head="HEAD", *, git=subprocess.run):
    root = Path(root).resolve()
    result = git(["git", "diff-tree", "--no-commit-id", "--name-only", "-r", head,
                  "--", "requests/ai_director_v2"],
                 cwd=root, capture_output=True, text=True, timeout=15, check=True)
    changed = result.stdout.splitlines()
    if len(changed) != 1 or not PATH.fullmatch(changed[0]):
        raise ValueError("Exactly one safe changed AI Director review request required")
    path = (root / changed[0]).resolve()
    if not path.is_relative_to(root) or not path.is_file() or path.stat().st_size > 4096:
        raise ValueError("Request missing/unsafe")
    data = json.loads(path.read_text(encoding="utf-8"))
    return validate_request(data)


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--repo", type=Path, default=Path("."))
    p.add_argument("--env-output", type=Path, required=True)
    o = p.parse_args(argv)
    r = changed_request(o.repo)
    with o.env_output.open("a", encoding="utf-8") as out:
        out.write("SAFE_RUN_ID=" + str(r["producer_run_id"]) + "\n")
        out.write("DIRECTOR_FORMAT=" + r["video_format"] + "\n")
        out.write("SAFE_ARTIFACT_NAME=" + r["artifact_name"] + "\n")
        if "private_stage" in r:
            s = r["private_stage"]
            for key, value in {
                "PRIVATE_STAGE_REQUESTED": "true", "PRIVATE_STAGE_FILENAME": s["filename"],
                "PRIVATE_STAGE_WORK": s["work"], "PRIVATE_STAGE_SHA": s["sha256"],
                "PRIVATE_STAGE_BYTES": str(s["bytes"]),
                "PRIVATE_STAGE_CREATE": str(s["allow_create"]).lower(),
                "PRIVATE_STAGE_LEGACY": str(s["legacy_cordelia"]).lower(),
            }.items():
                out.write(key + "=" + value + "\n")
    print("AI_DIRECTOR_EXPLICIT_SAFE_REQUEST", r["producer_run_id"], r["video_format"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
