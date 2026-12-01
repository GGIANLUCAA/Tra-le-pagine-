"""AutoPilot ArtVision observation bridge. No inference, dispatch, publication or writes
to production. Only fixed public GitHub paths; no raw source/log/credential export.
The checkpoint records are evidence of recorded claims, not independent media QA.
"""
import base64
import hashlib
import json
import os
import sqlite3
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import Mock
from autopilot_cloudflare_advisor_v1 import advise, connect, digest

REPO = "GGIANLUCAA/Tra-le-pagine-"
BASE = "https://api.github.com/repos/" + REPO
RULE_PATHS = ("AGENTS.md", "docs/REGOLE_ATTIVE.md")
BATCH = "queue/artvision_social_new_batch_20261130_1542_preflight_checkpoint.json"
SINGLE = "queue/artvision_vibert_night_class_20261201_checkpoint.json"
WORKFLOWS = {
    ".github/workflows/artmotion-bank-scout-20261201.yml": "ArtMotion research",
    ".github/workflows/artmotion-bank-q3-pilot-20261201.yml": "ArtMotion Q3 pilot",
    ".github/workflows/artvision-audio-private-stage-batch2-20261201.yml": "Audio private staging",
    ".github/workflows/artvision-audio-prepublication-batch2-20261201.yml": "Audio prepublication batch",
    ".github/workflows/artvision-audio-prepublication-tanner-recovery-20261201.yml": "Tanner audio recovery",
    ".github/workflows/meta-boecklin-private-scan-20261201.yml": "Meta private copyright check",
    ".github/workflows/video-library-r2-import.yml": "Library R2 import",
    ".github/workflows/vidu-oval-scene-a-collect.yml": "Vidu existing clip collection",
}
RUN_STATES = {"queued","in_progress","waiting","pending","requested"}

def get(path):
    if not path.startswith("/"):
        raise ValueError("PATH_INVALID")
    req = urllib.request.Request(BASE + path, headers={
        "Accept":"application/vnd.github+json",
        "Authorization":"Bearer "+os.environ["GH_TOKEN"],
        "X-GitHub-Api-Version":"2022-11-28"})
    with urllib.request.urlopen(req,timeout=25) as r:
        return json.load(r)

def blob(path,ref,fetch=get):
    if path not in (*RULE_PATHS,BATCH,SINGLE):
        raise ValueError("PATH_NOT_ALLOWED")
    x=fetch("/contents/"+path+"?ref="+ref)
    raw=base64.b64decode(x["content"],validate=False)
    if x.get("encoding")!="base64" or len(raw)>2_000_000:
        raise ValueError("BLOB_INVALID")
    calculated=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest()
    if x["sha"]!=calculated:
        raise ValueError("BLOB_HASH_MISMATCH")
    return x["sha"],raw

def status_signals(w,now):
    # No checkpoint or workflow success independently establishes media QA.
    post=w.get("post_publication_audit") or {}
    if post.get("published") is True or w.get("published") is True:
        return {"evidence_missing":True}, "POST_PUBLICATION_REVIEW_ONLY; NO_REUPLOAD"
    schedule=w.get("native_schedule") or {}
    if schedule.get("status")=="SCHEDULE_CONFIRMED" or w.get("status")=="NATIVE_SCHEDULE_CONFIRMED":
        try:
            due=datetime.fromisoformat(schedule["when"])
            if due.tzinfo is None:
                raise ValueError("naive time")
            if now<due:
                return {"pending":True}, "WAIT_FOR_SCHEDULE; NO_SECOND_SEND"
        except (KeyError,ValueError,TypeError):
            pass
        return {"evidence_missing":True}, "VERIFY_NATIVE_POST_READBACK; NO_SECOND_SEND"
    if w.get("release_eligible") is False:
        return {"evidence_missing":True}, "PRIVATE_REVIEW_HOLD; NO_RELEASE"
    return {"evidence_missing":True}, "VERIFY_REQUIRED_GATES; NO_RELEASE"

def workflow_signals(r):
    if r is not None and r.get("status") in RUN_STATES:
        return {"pending":True}, "WAIT_ACTIVE_RUN; NO_DUPLICATE"
    if r is None:
        return {"evidence_missing":True}, "NOT_OBSERVED_IN_SAMPLE"
    if r.get("conclusion")=="failure":
        return {"evidence_missing":True}, "DIAGNOSE_FAILURE_AND_PARTIAL_OUTPUT; NO_BLIND_RETRY"
    return {"evidence_missing":True}, "CHECK_RECEIPTS; SUCCESS_IS_NOT_QA"

def observation(c,rules,task,identity,signals,reason,details,now):
    event={"id":digest({"task":task,"identity":identity,"rules":rules,"signals":signals}),
           "task":task,"rules_sha":rules,"signals":signals,"summary":reason}
    result=advise(c,event,rules,live=False,now=now)
    return {**details,"decision":result["decision"],"reason":reason,
            "event":event["id"],"replayed":result["replayed"],"inference_called":result["called"]}

def evaluate(c,ref,rules,batch,single,runs,now):
    if batch.get("schema")!="artvision-social-production-batch-v1":
        raise ValueError("BATCH_SCHEMA")
    if single.get("schema")!="artvision-new-work-private-production-checkpoint-v1":
        raise ValueError("SINGLE_SCHEMA")
    if not isinstance(batch.get("works"),list) or not 1<=len(batch["works"])<=20:
        raise ValueError("BATCH_SIZE")
    rows=[]
    for w in [*batch["works"],single]:
        signals,reason=status_signals(w,now)
        # Exact identity includes variant and checkpoint content digest.
        task="work:"+str(w["object_id"])+":"+str(w["variant"])
        if len(task)>128:
            raise ValueError("TASK_LIMIT")
        rows.append(observation(c,rules,task,digest(w),signals,reason,
          {"kind":"checkpoint","title":w["title"],"object_id":w["object_id"],
           "variant":w["variant"],"recorded_status":w.get("status"),
           "recorded_next_gate":w.get("next_gate"),"source":SINGLE if w is single else BATCH},now))
    for path,role in WORKFLOWS.items():
        matches=[r for r in runs if r.get("path")==path]
        r=max(matches,key=lambda x:(x.get("created_at",""),x["id"])) if matches else None
        signals,reason=workflow_signals(r)
        rows.append(observation(c,rules,"run:"+hashlib.sha256(path.encode()).hexdigest(),
          digest([r.get(k) for k in ("id","status","conclusion","updated_at")] if r else [None]),
          signals,reason,{"kind":"workflow","role":role,"path":path,"run":r["id"] if r else None,
             "recorded_status":r.get("status") if r else "NOT_OBSERVED",
             "conclusion":r.get("conclusion") if r else None},now))
    return {"schema":1,"scope":"advisory; recorded public checkpoint claims and bounded workflow metadata only",
            "source_commit":ref,"rules_digest":rules,"observed_utc":now.isoformat(),
            "run_sample_size":len(runs),"observations":rows,"dispatch_enabled":False,
            "live_inference_enabled":False,"media_qa_verified_by_this_run":False}

def selftest():
    from tempfile import TemporaryDirectory
    now=datetime(2026,12,1,20,tzinfo=timezone.utc)
    assert status_signals({"published":True},now)[1].startswith("POST_PUBLICATION")
    assert status_signals({"native_schedule":{"status":"SCHEDULE_CONFIRMED","when":"2026-12-01T22:00:00+01:00"}},now)[0]=={"pending":True}
    assert status_signals({"native_schedule":{"status":"SCHEDULE_CONFIRMED","when":"2026-12-01T19:45:00+01:00"}},now)[1].startswith("VERIFY_NATIVE")
    assert status_signals({"release_eligible":False},now)[1].startswith("PRIVATE")
    assert status_signals({"release_eligible":True},now)[0]=={"evidence_missing":True}
    assert workflow_signals({"status":"in_progress"})[0]=={"pending":True}
    assert workflow_signals({"status":"completed","conclusion":"success"})[0]=={"evidence_missing":True}
    assert workflow_signals({"status":"completed","conclusion":"failure"})[1].startswith("DIAGNOSE")
    assert workflow_signals(None)[1]=="NOT_OBSERVED_IN_SAMPLE"
    raw=b"{}"
    good={"content":base64.b64encode(raw).decode(),"encoding":"base64",
          "sha":hashlib.sha1(b"blob 2\x00"+raw).hexdigest()}
    assert blob(BATCH,"test",lambda _:good)[1]==raw
    try:
        blob(BATCH,"test",lambda _:{**good,"sha":"bad"})
        raise AssertionError("invalid blob accepted")
    except ValueError as ex:
        assert str(ex)=="BLOB_HASH_MISMATCH"
    batch={"schema":"artvision-social-production-batch-v1","works":[{"object_id":"1","variant":"c","title":"Test","release_eligible":False}]}
    single={"schema":"artvision-new-work-private-production-checkpoint-v1","object_id":"2","variant":"c","title":"Test 2","published":True}
    with TemporaryDirectory() as td:
        db=Path(td)/"test.db"
        rules="a"*64
        c=connect(db)
        a=evaluate(c,"test",rules,batch,single,[],now)
        assert len(a["observations"])==2+len(WORKFLOWS)
        assert all(not x["inference_called"] and not x["replayed"] for x in a["observations"])
        c.close();c=connect(db)
        b=evaluate(c,"test",rules,batch,single,[],now)
        assert all(x["replayed"] for x in b["observations"])
        assert c.execute("SELECT SUM(reserved) FROM events").fetchone()[0]==0
        assert all(not x["inference_called"] for x in b["observations"])
        c.close()
    print("OBSERVATION_BRIDGE_OFFLINE_OK: 16 checks")

def main():
    selftest()
    now=datetime.now(timezone.utc)
    ref=get("/commits/main")["sha"]
    hashes={p:blob(p,ref)[0] for p in RULE_PATHS}
    rules=digest(hashes)
    batch=json.loads(blob(BATCH,ref)[1])
    single=json.loads(blob(SINGLE,ref)[1])
    runs=get("/actions/runs?branch=main&per_page=100")["workflow_runs"]
    out=Path("autopilot-observation-output")
    out.mkdir(exist_ok=True)
    c=connect(out/"ledger.sqlite3")
    report=evaluate(c,ref,rules,batch,single,runs,now)
    # Verify a second read of identical event data does not use any API inference.
    replay=evaluate(c,ref,rules,batch,single,runs,now)
    assert all(x["replayed"] and not x["inference_called"] for x in replay["observations"])
    assert c.execute("SELECT COALESCE(SUM(reserved),0) FROM events").fetchone()[0]==0
    c.close()
    report["persistent_replay_verified"]=True
    report["rule_blob_sha"]=hashes
    (out/"report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
    for x in report["observations"]:
        print("OBSERVATION "+json.dumps(x,ensure_ascii=False))
    with open(os.environ["GITHUB_STEP_SUMMARY"],"a") as f:
        f.write("## AutoPilot ArtVision read-only observations\n\n")
        f.write("| Item | Recorded state | Decision | Reason |\n|---|---|---|---|\n")
        for x in report["observations"]:
            vals=[x.get("title",x.get("role")),x["recorded_status"],x["decision"],x["reason"]]
            f.write("| "+" | ".join(str(v).replace("|","/").replace("\n"," ") for v in vals)+" |\n")
        f.write("\nNo inference, dispatch, media QA certification, or publication. Replay deduplication verified.\n")
    print("REAL_OBSERVATIONS_OK: "+str(len(report["observations"]))+"; replay_verified=true; inference=0; dispatch=0")

if __name__=="__main__":
    main()
