"""Contextual feedback policy. Offline, read-only evaluation; never edits rules or publishes.
Records are proposed/classified externally; this module does not infer owner intent.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path

KINDS = {"technical_defect", "local_correction", "artistic_preference",
         "success", "benchmark_hypothesis", "owner_directive"}
SCOPES = {"video", "format", "project"}
STATES = {"pending", "accepted", "superseded", "rejected"}
FORMATS = {"cinema_standard", "cinema_museum", "critico_standard",
           "critico_museum"}
CHECKS = {"audio_missing_when_required", "decode_failed", "wrong_work_identity",
          "required_metadata_missing", "rights_unverified"}
REQUIRED = {"id", "kind", "scope", "state", "observation", "source",
            "recorded_on", "format", "video_id", "version", "check_id",
            "evidence", "approval_ref", "scope_explicit"}

def nonempty(x):
    return isinstance(x, str) and bool(x.strip())

def validate(r):
    if not isinstance(r, dict) or set(r) != REQUIRED:
        raise ValueError("Invalid record schema")
    for k in ("id", "observation", "source", "recorded_on"):
        if not nonempty(r[k]):
            raise ValueError("Missing " + k)
    if r["kind"] not in KINDS or r["scope"] not in SCOPES or r["state"] not in STATES:
        raise ValueError("Unknown classification")
    if type(r["scope_explicit"]) is not bool:
        raise ValueError("Invalid scope_explicit")
    for k in ("format", "video_id", "version", "check_id", "evidence", "approval_ref"):
        if r[k] is not None and not nonempty(r[k]):
            raise ValueError("Invalid " + k)
    if r["format"] is not None and r["format"] not in FORMATS:
        raise ValueError("Unknown format")
    scope, kind = r["scope"], r["kind"]
    if scope == "video":
        if not all(nonempty(r[k]) for k in ("format", "video_id", "version")):
            raise ValueError("Local feedback needs exact format, video and version")
    elif scope == "format":
        if not r["format"] or r["video_id"] is not None or r["version"] is not None:
            raise ValueError("Invalid format scope")
    elif any(r[k] is not None for k in ("format", "video_id", "version")):
        raise ValueError("Invalid project scope")
    if kind == "local_correction" and scope != "video":
        raise ValueError("Local corrections cannot be generalized")
    if kind == "technical_defect":
        if r["check_id"] not in CHECKS or not nonempty(r["evidence"]):
            raise ValueError("Technical defect requires objective check and evidence")
    elif r["check_id"] is not None:
        raise ValueError("Only technical defects may name objective checks")
    if r["state"] == "accepted" and scope != "video":
        if not r["scope_explicit"] or not nonempty(r["approval_ref"]):
            raise ValueError("Broad accepted feedback requires explicit scoped approval")
    if kind == "owner_directive" and r["state"] == "accepted":
        if not r["scope_explicit"] or not nonempty(r["approval_ref"]):
            raise ValueError("Owner directive needs explicit approval evidence")
    return r

def evaluate(records, *, format, video_id, version):
    if not isinstance(records, list):
        raise ValueError("Ledger must be a list")
    if format not in FORMATS or not nonempty(video_id) or not nonempty(version):
        raise ValueError("Unknown or incomplete target")
    seen = set()
    out = {"local_feedback": [], "success_refs": [], "advisory": [], "directive_refs": [],
           "qa_check_refs": [], "pending_review": []}
    for r in records:
        validate(r)
        if r["id"] in seen:
            raise ValueError("Duplicate record ID")
        seen.add(r["id"])
        if r["state"] in {"superseded", "rejected"}:
            continue
        if r["scope"] == "video" and (r["format"], r["video_id"], r["version"]) != (format, video_id, version):
            continue
        if r["scope"] == "format" and r["format"] != format:
            continue
        if r["state"] == "pending":
            out["pending_review"].append(r["id"])
        elif r["kind"] == "owner_directive":
            out["directive_refs"].append(r["id"])
        elif r["kind"] == "technical_defect":
            out["qa_check_refs"].append({"id": r["id"], "check": r["check_id"]})
        elif r["kind"] == "success":
            out["success_refs"].append(r["id"])
        elif r["kind"] == "local_correction":
            out["local_feedback"].append(r["id"])
        else:
            out["advisory"].append(r["id"])
    # References only: never convert memory into an executable rule or QA PASS.
    return {"schema": "context-memory-v1", **out,
            "rules_changed": False, "publication_authorized": False,
            "qa_executed": False, "approval_evidence_verified": False}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("ledger", type=Path)
    p.add_argument("--format", required=True, choices=sorted(FORMATS))
    p.add_argument("--video-id", required=True)
    p.add_argument("--version", required=True)
    a = p.parse_args()
    records = json.loads(a.ledger.read_text(encoding="utf-8"))
    if not isinstance(records, list):
        raise ValueError("Ledger must be a list")
    print(json.dumps(evaluate(records, format=a.format, video_id=a.video_id,
                              version=a.version), ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
