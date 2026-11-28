"""Synthetic persistent supervisor ledger. Advisory only; no API or job dispatch."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile
from autopilot_free_pilot_v1 import decide

SCHEMA = 1
RULES = "synthetic-rules-v1"
LIMIT = 3

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

def fresh():
    return {"schema": SCHEMA, "rules": RULES, "tasks": {}, "events": {}}

def load(path):
    if not path.exists():
        raise ValueError("CHECKPOINT_MISSING")
    state = json.loads(path.read_text())
    if state.get("schema") != SCHEMA or state.get("rules") != RULES:
        raise ValueError("CHECKPOINT_SCHEMA_OR_RULES_CHANGED")
    if not isinstance(state.get("tasks"), dict) or not isinstance(state.get("events"), dict):
        raise ValueError("CHECKPOINT_INVALID")
    return state

def save(path, state):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent, prefix=".checkpoint-")
    try:
        with os.fdopen(fd, "w") as out:
            json.dump(state, out, sort_keys=True, indent=2)
            out.write("\n")
            out.flush()
            os.fsync(out.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)

def apply(state, event):
    task_id, event_id = event["task"], event["id"]
    event_hash = digest(event)
    if event_id in state["events"]:
        old = state["events"][event_id]
        if old["digest"] != event_hash:
            raise ValueError("EVENT_ID_CONFLICT")
        return {"decision": old["decision"], "replayed": True}
    task = state["tasks"].setdefault(task_id, {
        "fingerprints": [], "strategies": [], "no_progress": 0,
        "terminal": False, "decision": "VERIFY"})
    if task["terminal"]:
        decision = "STOP"
    else:
        signals = dict(event["signals"])
        if signals.get("rules_missing") or event["rules"] != state["rules"]:
            signals["rules_missing"] = True
        fingerprint = event["evidence"]
        # Count only distinct reported attempts without new verified evidence.
        if event["attempted"]:
            if event["verified_progress"] and fingerprint and fingerprint not in task["fingerprints"]:
                task["fingerprints"].append(fingerprint)
                task["no_progress"] = 0
            else:
                task["no_progress"] += 1
            if event["strategy"] and event["strategy"] not in task["strategies"]:
                task["strategies"].append(event["strategy"])
        signals["attempts"] = task["no_progress"]
        # A completion claim without a fresh, verified receipt cannot advance.
        if signals.get("done") and not (event["verified_progress"] and fingerprint in task["fingerprints"]):
            signals["verified"] = False
        decision = decide(signals)
        if decision == "STOP" or (decision == "NEXT" and signals.get("done") and signals.get("verified")):
            task["terminal"] = True
        task["decision"] = decision
    state["events"][event_id] = {"digest": event_hash, "decision": decision, "task": task_id}
    return {"decision": decision, "replayed": False}

def event(i, task="demo-a", evidence="proof-1", progress=False, strategy="source-a", attempted=True, **signals):
    return {"id": "synthetic-" + str(i), "task": task, "rules": RULES,
            "evidence": evidence, "verified_progress": progress,
            "strategy": strategy, "attempted": attempted, "signals": signals}

def phase1(path):
    state = fresh()
    assert apply(state, event(1, progress=True))["decision"] == "VERIFY"
    assert apply(state, event(2, recoverable=True))["decision"] == "REPAIR"
    assert apply(state, event(3, recoverable=True, strategy="source-b"))["decision"] == "REPAIR"
    assert state["tasks"]["demo-a"]["no_progress"] == 2
    save(path, state)
    print("PHASE1_SAVED; no_progress=2; strategies=2")

def phase2(path):
    state = load(path)
    assert state["tasks"]["demo-a"]["no_progress"] == 2
    assert len(state["events"]) == 3
    assert apply(state, event(3, recoverable=True, strategy="source-b"))["replayed"]
    assert state["tasks"]["demo-a"]["no_progress"] == 2
    try:
        apply(state, event(3, recoverable=True, strategy="changed"))
        raise AssertionError("Conflicting replay allowed")
    except ValueError as exc:
        assert str(exc) == "EVENT_ID_CONFLICT"
    assert apply(state, event(4, recoverable=True))["decision"] == "STOP"
    assert apply(state, event(5, progress=True, evidence="proof-2"))["decision"] == "STOP"
    assert apply(state, event(6, task="demo-b", progress=False, done=True, verified=True))["decision"] == "VERIFY"
    assert apply(state, event(7, task="demo-b", progress=True, evidence="proof-b", done=True, more=True, **{"verified": True}))["decision"] == "NEXT"
    assert apply(state, event(8, task="demo-b", progress=True, evidence="proof-c"))["decision"] == "STOP"
    assert apply(state, event(9, task="demo-c", publication=True))["decision"] == "ASK"
    assert state["tasks"]["demo-a"]["strategies"] == ["source-a", "source-b"]
    save(path, state)
    assert load(path) == state
    print("PHASE2_RESUME_OK; replay ignored; conflict rejected; stop sticky; completion verified; publication held")
    print("CHECKPOINT_JSON=" + json.dumps(state, sort_keys=True, separators=(",", ":")))

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("phase", choices=["seed", "resume", "inspect"])
    p.add_argument("path", type=Path)
    a = p.parse_args()
    if a.phase == "seed":
        phase1(a.path)
    elif a.phase == "resume":
        phase2(a.path)
    else:
        s = load(a.path)
        print("PERSISTED_CHECKPOINT_OK; tasks=" + str(len(s["tasks"])) + "; events=" + str(len(s["events"])))
