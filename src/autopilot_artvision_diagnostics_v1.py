"""Bounded ArtVision diagnostic executor. Only allowlisted read operations.
No AI calls, generation, retries, social writes, or production mutation.
Evidence is metadata/checkpoint claims, not media QA. Run manually through
the isolated pilot CI; no recurring trigger.
"""
import base64
import hashlib
import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from autopilot_artvision_observer_v1 import get, blob, BATCH, SINGLE, RULE_PATHS, WORKFLOWS
from autopilot_cloudflare_advisor_v1 import digest

EXTRA = {
    ".github/workflows/meta-glaucus-published-audit-20261201.yml":"Glaucus post audit",
    ".github/workflows/artvision-audio-prepublication-tanner-reconcile-20261201.yml":"Tanner reconciliation",
    ".github/workflows/artmotion-fidelity-comparison-20261201.yml":"ArtMotion fidelity comparison",
}
ATTEMPTS = {
    ".github/workflows/artmotion-bank-q3-pilot-20261201.yml":
      "queue/vidu_api_attempts/CHAT_GATEWAY_V1_artmotion-bank-ae71229aaecc563e9a9456a5681b6039.json",
    ".github/workflows/artmotion-fidelity-comparison-20261201.yml":
      "queue/vidu_api_attempts/CHAT_GATEWAY_V1_artmotion-fidelity-22043ba1ab9154aebc4906c80c1c.json",
}
FIDELITY = "docs/ARTMOTION_FIDELITY_OVERRIDE_20261201.md"
ALLOWED = {**WORKFLOWS, **EXTRA}
MAX_ACTIONS=12

def verified_extra(path,ref,fetch=get):
    if path not in (*ATTEMPTS.values(),FIDELITY):
        raise ValueError("EXTRA_PATH_DENIED")
    x=fetch("/contents/"+path+"?ref="+ref)
    if x.get("encoding")!="base64":
        raise ValueError("ENCODING_INVALID")
    raw=base64.b64decode(x["content"])
    sha=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest()
    if sha!=x["sha"] or len(raw)>100000:
        raise ValueError("EXTRA_BLOB_INVALID")
    return raw

def latest(runs,path):
    rows=[r for r in runs if r.get("path")==path and r.get("head_branch")=="main"]
    return max(rows,key=lambda x:(x.get("created_at",""),x["id"])) if rows else None

def plan(runs):
    tasks=[]
    for path,role in ALLOWED.items():
        r=latest(runs,path)
        if not r: continue
        if r.get("status")!="completed":
            tasks.append({"path":path,"role":role,"run":r["id"],"action":"WAIT","priority":3})
            continue
        # Related successor workflows are not proof that earlier failures were repaired.
        if r.get("conclusion")=="failure":
            tasks.append({"path":path,"role":role,"run":r["id"],"action":"INSPECT_FAILURE","priority":0})
        elif r.get("conclusion")=="success":
            tasks.append({"path":path,"role":role,"run":r["id"],"action":"INSPECT_RECEIPTS","priority":1})
        else:
            tasks.append({"path":path,"role":role,"run":r["id"],"action":"HOLD","priority":2})
    return sorted(tasks,key=lambda x:(x["priority"],-x["run"]))[:MAX_ACTIONS]

def validate_task(t,runs):
    if t["path"] not in ALLOWED or type(t["run"]) is not int:
        raise ValueError("TASK_NOT_ALLOWLISTED")
    candidates=[r for r in runs if r["id"]==t["run"] and r.get("path")==t["path"] and r.get("head_branch")=="main"]
    if len(candidates)!=1 or latest(runs,t["path"])!=candidates[0]:
        raise ValueError("STALE_OR_UNKNOWN_RUN")
    expected=plan([candidates[0]])[0]
    if t!=expected:
        raise ValueError("ACTION_NOT_DERIVED")

def inspect(t,runs,ref,fetch=get):
    validate_task(t,runs)
    if t["action"] in {"WAIT","HOLD"}:
        return {"result":t["action"],"jobs_read":0,"artifact_count":0}
    endpoint="/actions/runs/"+str(t["run"])
    expected=latest(runs,t["path"])
    before=fetch(endpoint)
    fields=("id","path","head_branch","status","conclusion","run_attempt","updated_at","head_sha")
    if any(before.get(k)!=expected.get(k) for k in fields):
        return {"result":"HOLD_RUN_CHANGED_BEFORE_READ","jobs_read":0,"artifact_count":0}
    jobs=fetch(endpoint+"/jobs?per_page=100")
    artifacts=fetch(endpoint+"/artifacts?per_page=100")
    after=fetch(endpoint)
    if any(after.get(k)!=before.get(k) for k in fields):
        return {"result":"HOLD_RUN_CHANGED_DURING_READ","jobs_read":0,"artifact_count":0}
    j=jobs["jobs"]; a=artifacts["artifacts"]
    if jobs["total_count"]!=len(j) or artifacts["total_count"]!=len(a):
        return {"result":"HOLD_TRUNCATED_METADATA","jobs_read":len(j),"artifact_count":len(a)}
    result={"jobs_read":len(j),"artifact_count":len(a),"unexpired_artifacts":sum(x.get("expired") is False for x in a),
            "failed_steps":[s["name"] for job in j for s in (job.get("steps") or []) if s.get("conclusion")=="failure"],
            "result":"RECEIPTS_LISTED_NOT_MEDIA_VERIFIED" if t["action"]=="INSPECT_RECEIPTS" else "HOLD_DIAGNOSIS_REQUIRED"}
    if t["path"] in ATTEMPTS:
        attempt=json.loads(verified_extra(ATTEMPTS[t["path"]],ref,fetch))
        result["prior_provider_attempt"]={k:attempt.get(k) for k in ("status","task_id","paid_post_count","provider_reported_credits")}
        if attempt.get("paid_post_count",0)>0:
            result["result"]="HOLD_EXISTING_PROVIDER_ATTEMPT_NO_REISSUE"
        if t["path"].endswith("artmotion-bank-q3-pilot-20261201.yml"):
            note=verified_extra(FIDELITY,ref,fetch).decode()
            if "STYLE_NOT_APPROVED" in note and str(attempt["task_id"]) in note:
                result["result"]="HOLD_STYLE_REJECTED_PRESERVE_NO_PROMOTION"
    return result

def work_state(w):
    if (w.get("post_publication_audit") or {}).get("published") is True or w.get("published") is True:
        return "POST_REVIEW_ONLY_NO_REUPLOAD"
    if w.get("status")=="NATIVE_SCHEDULE_CONFIRMED":
        return "VERIFY_NATIVE_READBACK_NO_SECOND_SEND"
    if w.get("release_eligible") is False:
        return "PRIVATE_HOLD_NO_RELEASE"
    return "VERIFY_GATES_NO_RELEASE"

def dbopen(path):
    c=sqlite3.connect(path)
    c.execute("CREATE TABLE IF NOT EXISTS receipt(id TEXT PRIMARY KEY, payload TEXT NOT NULL)")
    c.commit()
    return c

def execute(c,t,runs,ref,rules,fetch=get):
    validate_task(t,runs)
    # A changed source commit can change attempt/quality evidence; never reuse stale receipt.
    run=latest(runs,t["path"])
    identity={k:run.get(k) for k in ("id","status","conclusion","run_attempt","updated_at","head_sha")}
    key=digest({"task":t,"run_identity":identity,"source":ref,"rules":rules})
    row=c.execute("SELECT payload FROM receipt WHERE id=?",(key,)).fetchone()
    if row:
        return {**json.loads(row[0]),"replayed":True}
    try:
        out={**t,**inspect(t,runs,ref,fetch)}
    except (OSError,ValueError,TypeError,KeyError) as exc:
        return {**t,"result":"HOLD_DIAGNOSTIC_ERROR","error_type":type(exc).__name__,"replayed":False}
    if out["result"] in {"HOLD_RUN_CHANGED_BEFORE_READ","HOLD_RUN_CHANGED_DURING_READ","HOLD_TRUNCATED_METADATA"}:
        return {**out,"replayed":False}
    c.execute("INSERT INTO receipt VALUES(?,?)",(key,json.dumps(out,sort_keys=True)))
    c.commit()
    return {**out,"replayed":False}

def selftest():
    path=next(iter(ALLOWED))
    runs=[{"path":path,"head_branch":"main","id":1,"status":"completed","conclusion":"failure","created_at":"2026-11-30"},
          {"path":path,"head_branch":"main","id":2,"status":"completed","conclusion":"success","created_at":"2026-12-01"},
          {"path":path,"head_branch":"other","id":3,"status":"completed","conclusion":"failure","created_at":"2026-12-02"}]
    t=plan(runs)[0]
    assert t["run"]==2 and t["action"]=="INSPECT_RECEIPTS"
    calls=[]
    def f(p):
        calls.append(p)
        if "/jobs?" in p: return {"jobs":[],"total_count":0}
        if "/artifacts?" in p: return {"artifacts":[],"total_count":0}
        return runs[1]
    with TemporaryDirectory() as td:
        file=Path(td)/"test.db"
        c=dbopen(file)
        a=execute(c,t,runs,"commit","rules",f)
        assert a["result"]=="RECEIPTS_LISTED_NOT_MEDIA_VERIFIED" and len(calls)==4
        c.close(); c=dbopen(file)
        b=execute(c,t,runs,"commit","rules",f)
        assert b["replayed"] and len(calls)==4
        assert not execute(c,t,runs,"newcommit","rules",f)["replayed"] and len(calls)==8
        changed=[{**x,"run_attempt":2} if x["id"]==2 else x for x in runs]
        hold=execute(c,t,changed,"newcommit","rules",f)
        assert hold["result"]=="HOLD_RUN_CHANGED_BEFORE_READ" and not hold["replayed"]
        assert not execute(c,t,changed,"newcommit","rules",f)["replayed"]
        def unstable(p):
            if "/jobs?" in p or "/artifacts?" in p: return f(p)
            if unstable.first:
                unstable.first=False;return runs[1]
            return {**runs[1],"run_attempt":2}
        unstable.first=True
        assert execute(c,t,runs,"unstable","rules",unstable)["result"]=="HOLD_RUN_CHANGED_DURING_READ"
        assert execute(c,t,runs,"error","rules",lambda _: (_ for _ in ()).throw(TimeoutError()))["result"]=="HOLD_DIAGNOSTIC_ERROR"
        try:
            execute(c,{**t,"run":1},runs,"commit","rules",f)
            raise AssertionError("stale run accepted")
        except ValueError as e:
            assert str(e)=="STALE_OR_UNKNOWN_RUN"
        try:
            execute(c,{**t,"action":"PUBLISH"},runs,"commit","rules",f)
            raise AssertionError("unsafe action accepted")
        except ValueError as e:
            assert str(e)=="ACTION_NOT_DERIVED"
        c.close()
    assert work_state({"post_publication_audit":{"published":True}})=="POST_REVIEW_ONLY_NO_REUPLOAD"
    assert work_state({"status":"NATIVE_SCHEDULE_CONFIRMED"})=="VERIFY_NATIVE_READBACK_NO_SECOND_SEND"
    assert work_state({"release_eligible":False})=="PRIVATE_HOLD_NO_RELEASE"
    assert work_state({"release_eligible":True})=="VERIFY_GATES_NO_RELEASE"
    print("DIAGNOSTIC_EXECUTOR_OFFLINE_OK: 14 assertions/scenarios")

def main():
    selftest()
    ref=get("/commits/main")["sha"]
    rules=digest({p:blob(p,ref)[0] for p in RULE_PATHS})
    batch=json.loads(blob(BATCH,ref)[1])
    single=json.loads(blob(SINGLE,ref)[1])
    runs=get("/actions/runs?branch=main&per_page=100")["workflow_runs"]
    tasks=plan(runs)
    out=Path("autopilot-diagnostic-output");out.mkdir(exist_ok=True)
    file=out/"receipts.sqlite3"
    c=dbopen(file)
    results=[execute(c,t,runs,ref,rules) for t in tasks]
    c.close();c=dbopen(file)
    again=[execute(c,t,runs,ref,rules) for t in tasks]
    stable=[x for x in results if x["result"] not in {"HOLD_RUN_CHANGED_BEFORE_READ","HOLD_RUN_CHANGED_DURING_READ","HOLD_TRUNCATED_METADATA","HOLD_DIAGNOSTIC_ERROR"}]
    stable_ids={x["run"] for x in stable}
    assert all(x["replayed"] for x in again if x["run"] in stable_ids)
    c.close()
    works=[{"title":w["title"],"recorded_state":w.get("status"),"decision":work_state(w)} for w in [*batch["works"],single]]
    report={"schema":1,"source_commit":ref,"rules":rules,"observed_utc":datetime.now(timezone.utc).isoformat(),
      "scope":"read-only jobs/artifact metadata and recorded checkpoints; no independent media QA",
      "tasks":results,"works":works,"stable_receipts_replayed_without_remote_diagnostics":True,
      "new_ai_calls":0,"paid_posts":0,"dispatch":0,"production_writes":0}
    (out/"report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
    for x in results: print("DIAGNOSTIC "+json.dumps(x,ensure_ascii=False))
    for x in works: print("WORK "+json.dumps(x,ensure_ascii=False))
    print("DIAGNOSTIC_REAL_OK: "+str(len(results))+"; work_records="+str(len(works))+"; replay="+str(sum(x["replayed"] for x in again))+"; dispatch=0")
if __name__=="__main__":
    main()
