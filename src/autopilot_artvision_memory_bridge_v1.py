"""Read-only cross-run ArtVision memory. Reuses signed-in GitHub artifact transport.
Prior reports are observations, never authorizations. Fresh diagnostics always run.
Only compact public metadata is retained; no raw chats/logs/secrets or action dispatch.
"""
import argparse
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from autopilot_artvision_observer_v1 import get
from autopilot_artvision_diagnostics_v1 import ALLOWED, main as diagnose
from autopilot_cloudflare_advisor_v1 import digest

BRANCH="feature/autopilot-free-pilot-20261128"
WORKFLOW="autopilot-artvision-memory-bridge-check.yml"
LEGACY_RUN=46743116391
LEGACY_PATH=".github/workflows/autopilot-artvision-diagnostics-check.yml"
LEGACY_ART="autopilot-artvision-diagnostic-receipts"
ART="autopilot-artvision-memory-snapshot"
MAX_SIZE=250000
MAX_ROWS=64
HEX=re.compile(r"^[0-9a-f]{40,64}$")
WORK_STATES={"POST_REVIEW_ONLY_NO_REUPLOAD","PRIVATE_HOLD_NO_RELEASE","VERIFY_NATIVE_READBACK_NO_SECOND_SEND","VERIFY_GATES_NO_RELEASE"}

def read_json(path):
    if not path.is_file() or path.is_symlink() or path.stat().st_size>MAX_SIZE:
        raise ValueError("MEMORY_FILE_INVALID")
    return json.loads(path.read_text(encoding="utf-8"))

def select(fetch=get):
    current=int(os.environ["GITHUB_RUN_ID"])
    me=fetch("/actions/runs/"+str(current))
    if me["head_branch"]!=BRANCH or me["path"]!=".github/workflows/"+WORKFLOW:
        raise ValueError("CURRENT_RUN_NOT_ALLOWED")
    data=fetch("/actions/workflows/"+WORKFLOW+"/runs?branch="+BRANCH+"&status=success&per_page=30")
    prior=[r for r in data["workflow_runs"] if r["id"]!=current and r["run_number"]<me["run_number"]]
    if prior:
        chosen=max(prior,key=lambda r:r["run_number"])
        ident=chosen["id"]; expected=".github/workflows/"+WORKFLOW; name=ART; kind="memory"
    elif me["run_number"]==1:
        ident=LEGACY_RUN;expected=LEGACY_PATH;name=LEGACY_ART;kind="diagnostic"
    else:
        raise ValueError("NO_PREDECESSOR_MEMORY")
    r=fetch("/actions/runs/"+str(ident))
    if r["id"]!=ident or r["head_branch"]!=BRANCH or r["path"]!=expected or r["status"]!="completed" or r["conclusion"]!="success":
        raise ValueError("PREDECESSOR_NOT_VERIFIED")
    artifacts=fetch("/actions/runs/"+str(ident)+"/artifacts?per_page=100")
    hits=[a for a in artifacts["artifacts"] if a["name"]==name and a.get("expired") is False]
    if len(hits)!=1 or hits[0]["size_in_bytes"]>2_000_000:
        raise ValueError("PREDECESSOR_ARTIFACT_MISSING")
    with open(os.environ["GITHUB_OUTPUT"],"a") as out:
        out.write(f"run_id={ident}\nname={name}\nkind={kind}\n")
    print(f"PREDECESSOR_VERIFIED: run={ident}; kind={kind}")

def safe_string(v,limit=300):
    if not isinstance(v,str) or not v or len(v)>limit or any(ord(c)<32 for c in v):
        raise ValueError("INVALID_MEMORY_STRING")
    return v

def normalize(report):
    if report.get("schema")!=1 or any(report.get(k)!=0 for k in ("new_ai_calls","paid_posts","dispatch","production_writes")):
        raise ValueError("REPORT_SCOPE_INVALID")
    source=report["source_commit"];rules=report["rules"]
    if not HEX.fullmatch(source) or not HEX.fullmatch(rules):
        raise ValueError("INVALID_PROVENANCE")
    tasks=report["tasks"];works=report["works"]
    if len(tasks)+len(works)>MAX_ROWS: raise ValueError("ROW_LIMIT")
    records={}
    for t in tasks:
        if t["path"] not in ALLOWED or type(t["run"]) is not int or t["run"]<1:
            raise ValueError("UNKNOWN_TASK")
        entry={"kind":"workflow","run":t["run"],"result":safe_string(t["result"]),
               "action":safe_string(t["action"]),"artifact_count":t.get("artifact_count"),
               "unexpired_artifacts":t.get("unexpired_artifacts")}
        if t.get("prior_provider_attempt"):
            p=t["prior_provider_attempt"]
            entry["provider"]={k:p.get(k) for k in ("status","task_id","paid_post_count","provider_reported_credits")}
        key="workflow:"+t["path"]
        if key in records: raise ValueError("DUPLICATE_TASK")
        records[key]=entry
    for w in works:
        title=safe_string(w["title"])
        if w["decision"] not in WORK_STATES: raise ValueError("UNKNOWN_WORK_STATE")
        key="work:"+title
        if key in records: raise ValueError("DUPLICATE_WORK")
        records[key]={"kind":"work","result":w["decision"],"recorded_state":safe_string(w["recorded_state"])}
    return {"source_commit":source,"rules":rules,"records":records}

def prior_snapshot(raw,run):
    if raw.get("schema")!=1 or raw.get("run_id")!=run or any(raw.get(k)!=0 for k in ("dispatch","paid_posts","production_writes","new_ai_calls")):
        raise ValueError("PRIOR_MEMORY_INVALID")
    current=raw["current"]
    if digest(current)!=raw["current_sha256"]:
        raise ValueError("PRIOR_MEMORY_HASH_MISMATCH")
    if not isinstance(current["records"],dict) or len(current["records"])>MAX_ROWS or not HEX.fullmatch(current["rules"]) or not HEX.fullmatch(current["source_commit"]):
        raise ValueError("PRIOR_MEMORY_LIMIT")
    for key,entry in current["records"].items():
        safe_string(key)
        if not isinstance(entry,dict) or entry.get("kind") not in {"work","workflow"}:
            raise ValueError("PRIOR_ENTRY_INVALID")
        safe_string(entry.get("result"))
        if entry["kind"]=="workflow" and (not key.startswith("workflow:") or key[9:] not in ALLOWED or type(entry.get("run")) is not int):
            raise ValueError("PRIOR_WORKFLOW_INVALID")
        if entry["kind"]=="work" and (not key.startswith("work:") or entry["result"] not in WORK_STATES):
            raise ValueError("PRIOR_WORK_INVALID")
    return current

def compare(old,new):
    a=old["records"];b=new["records"]
    rules_changed=old["rules"]!=new["rules"]
    result=[]
    for key in sorted(set(a)|set(b)):
        if key not in b: state="NOT_OBSERVED_NOW"
        elif key not in a: state="NEW"
        elif rules_changed: state="RULES_CHANGED_REVIEW"
        elif a[key]==b[key]: state="UNCHANGED"
        else: state="CHANGED"
        result.append({"key":key,"transition":state,"previous":a.get(key,{}).get("result"),"current":b.get(key,{}).get("result")})
    return result

def selftest():
    old={"source_commit":"a"*40,"rules":"b"*64,"records":{"a":{"result":"HOLD"},"b":{"result":"WAIT"},"c":{"result":"X"}}}
    new={"source_commit":"c"*40,"rules":"b"*64,"records":{"a":{"result":"HOLD"},"b":{"result":"VERIFY"},"d":{"result":"NEW"}}}
    by={x["key"]:x["transition"] for x in compare(old,new)}
    assert by=={"a":"UNCHANGED","b":"CHANGED","c":"NOT_OBSERVED_NOW","d":"NEW"}
    assert compare(old,{**new,"rules":"d"*64})[0]["transition"]=="RULES_CHANGED_REVIEW"
    verified={"source_commit":"a"*40,"rules":"b"*64,"records":{"work:Test":{"kind":"work","result":"PRIVATE_HOLD_NO_RELEASE"}}}
    p={"schema":1,"run_id":42,"dispatch":0,"paid_posts":0,"production_writes":0,"new_ai_calls":0,"current":verified,"current_sha256":digest(verified)}
    assert prior_snapshot(p,42)==verified
    invalid={**verified,"records":{"workflow:unknown":{"kind":"workflow","run":1,"result":"WAIT"}}}
    for bad in [{**p,"current_sha256":"bad"},{**p,"run_id":43},{**p,"dispatch":1},{**p,"production_writes":1},{**p,"current":invalid,"current_sha256":digest(invalid)}]:
        try:
            prior_snapshot(bad,42);raise AssertionError("invalid memory accepted")
        except ValueError:pass
    try:
        normalize({"schema":1,"dispatch":1});raise AssertionError("unsafe report accepted")
    except ValueError:pass
    print("CROSS_RUN_MEMORY_OFFLINE_OK: 9 checks")

def run(kind,previous):
    selftest()
    oldpath=Path("autopilot-prior")
    if kind=="diagnostic":
        old=normalize(read_json(oldpath/"report.json"))
    else:
        old=prior_snapshot(read_json(oldpath/"state.json"),previous)
    diagnose()
    current=normalize(read_json(Path("autopilot-diagnostic-output/report.json")))
    delta=compare(old,current)
    state={"schema":1,"run_id":int(os.environ["GITHUB_RUN_ID"]),"previous_run":previous,
           "previous_kind":kind,"created_utc":datetime.now(timezone.utc).isoformat(),
           "current":current,"current_sha256":digest(current),"changes":delta,
           "new_ai_calls":0,"paid_posts":0,"dispatch":0,"production_writes":0,
           "scope":"read-only observations; no authorization, no media verification, no automatic retry"}
    out=Path("autopilot-memory-output");out.mkdir(exist_ok=True)
    (out/"state.json").write_text(json.dumps(state,indent=2,ensure_ascii=False)+"\n")
    counts={name:sum(x["transition"]==name for x in delta) for name in ("UNCHANGED","CHANGED","NEW","NOT_OBSERVED_NOW","RULES_CHANGED_REVIEW")}
    with open(os.environ["GITHUB_STEP_SUMMARY"],"a") as f:
        f.write("## Cross-run ArtVision memory\n\n")
        f.write("Previous run: "+str(previous)+"; "+kind+"\n\n")
        f.write("Transitions: "+json.dumps(counts)+"\n\n")
        f.write("Fresh read-only diagnostics executed. Repeated observations suppressed in the change summary; no action dispatch.\n")
    print("CROSS_RUN_MEMORY_REAL_OK: "+json.dumps({"previous_run":previous,"kind":kind,"records":len(current["records"]),"transitions":counts,"dispatch":0,"paid_posts":0}))

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("phase",choices=["select","run"])
    p.add_argument("--kind",choices=["diagnostic","memory"])
    p.add_argument("--previous",type=int)
    args=p.parse_args()
    if args.phase=="select":select()
    else:
        if args.kind is None or args.previous is None:raise ValueError("PREDECESSOR_REQUIRED")
        run(args.kind,args.previous)
