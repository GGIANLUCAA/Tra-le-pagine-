"""Hourly bounded publication coordinator; never infer or manufacture approvals."""
import argparse,json,os,re,subprocess,sys,tempfile,time
from pathlib import Path
from tools.meta_reels_worker_v3 import Hold
from tools.meta_reels_gate_v3 import timestamp
from tools.meta_reels_run_v3 import load_client
from tools.meta_reels_d1_ledger_v3 import D1Ledger
from tools.meta_reels_native_read_v3 import NativeRead

QUEUE=Path(__file__).resolve().parents[1]/"integrations/meta-reels-v3/approved-queue.json"
SHA=re.compile(r"^[0-9a-f]{64}$")
WORK=re.compile(r"^[a-z0-9][a-z0-9-]{0,159}$")
FIELDS={"work_id","bundle_run_id","manifest_sha256","scheduled_at","authorization_ref"}

def validate_entry(e):
    if not isinstance(e,dict) or set(e)!=FIELDS:raise Hold("QUEUE_ENTRY_FIELDS")
    if not WORK.fullmatch(str(e["work_id"])) or not SHA.fullmatch(str(e["manifest_sha256"])) or not re.fullmatch(r"[1-9][0-9]{0,19}",str(e["bundle_run_id"])):raise Hold("QUEUE_ENTRY_IDENTITY")
    if not isinstance(e["authorization_ref"],str) or not re.fullmatch(r"owner-dispatch:[1-9][0-9]{0,19}",e["authorization_ref"]):raise Hold("QUEUE_APPROVAL_REF")
    timestamp(e["scheduled_at"])
    return e

def read_queue(path=QUEUE):
    q=json.loads(Path(path).read_text())
    if not isinstance(q,dict) or q.get("schema")!=1 or type(q.get("enabled")) is not bool or not isinstance(q.get("entries"),list):raise Hold("QUEUE_SCHEMA")
    seen=set()
    for e in q["entries"]:
        validate_entry(e)
        if e["work_id"] in seen:raise Hold("QUEUE_DUPLICATE_WORK")
        seen.add(e["work_id"])
    return q

def approved_entry(m,sha,run_id,path=QUEUE):
    q=read_queue(path)
    if not q["enabled"]:raise Hold("QUEUE_DISABLED")
    match=[e for e in q["entries"] if e["work_id"]==m.get("work_id") and e["manifest_sha256"]==sha and str(e["bundle_run_id"])==run_id and timestamp(e["scheduled_at"])==timestamp(m["scheduled_at"])]
    if len(match)!=1:raise Hold("EXACT_QUEUE_APPROVAL_REQUIRED")
    return match[0]

def choose(entries,ledger,now):
    # First reconcile an already attempted write. Never open a second
    # operation while an earlier uncertain session is unresolved.
    active=[];fresh=[];expired=[];review=[]
    for e in entries:
        row=ledger.load(e["work_id"])
        if row:
            st=row["state"]
            if st in ("HOLD","START_INTENT","SESSION_CREATED","UPLOAD_INTENT"):
                raise Hold("UNRESOLVED_PRIOR_SESSION")
            if st in ("PUBLISHED_VERIFIED","POST_REVIEW_PENDING"):continue
            if st=="SCHEDULE_CONFIRMED":
                if timestamp(e["scheduled_at"])<=now:review.append(e)
                continue
            if st=="NEW" and timestamp(e["scheduled_at"])<now+900:
                raise Hold("EXPIRED_REGISTERED_SLOT")
            active.append(e)
        elif timestamp(e["scheduled_at"])<now+900:expired.append(e["work_id"])
        elif timestamp(e["scheduled_at"])<=now+86400:fresh.append(e)
    if len(active)>1:raise Hold("MULTIPLE_ACTIVE_JOBS")
    # Prioritize the existing intent, then the earliest upcoming approval.
    # A scheduled-but-not-yet-visible post is checked after new eligible work.
    eligible=active or sorted(fresh,key=lambda e:timestamp(e["scheduled_at"])) or sorted(review,key=lambda e:timestamp(e["scheduled_at"]))
    return (eligible[0] if eligible else None),expired

def gh(args):
    p=subprocess.run(["gh",*args],capture_output=True,timeout=120)
    if p.returncode:raise Hold("APPROVED_ARTIFACT_UNAVAILABLE")
    return p.stdout

def main():
    q=read_queue()
    reader=NativeRead.connect();inv=reader.inventory()
    print("PERIODIC_INVENTORY",json.dumps({k:len(v) for k,v in inv.items()}),flush=True)
    if not q["enabled"]:
        print("PERIODIC_PAUSED",flush=True);return
    if not q["entries"]:
        print("PERIODIC_READY_EMPTY_APPROVED_QUEUE",flush=True)
        print("DEDICATED_D1_PRESENT",bool(os.environ.get("REELS_D1_API_TOKEN")),flush=True);return
    if not os.environ.get("REELS_D1_API_TOKEN"):
        raise Hold("DEDICATED_D1_TOKEN_MISSING")
    ledger=D1Ledger(load_client())
    e,expired=choose(q["entries"],ledger,int(time.time()))
    if expired:print("EXPIRED_APPROVAL_COUNT",len(expired),flush=True)
    if e is None:
        print("PERIODIC_NO_ELIGIBLE_WORK",flush=True);return
    if os.environ.get("GITHUB_EVENT_NAME")!="schedule":
        print("PERIODIC_MANUAL_HEALTH_ONLY",flush=True);return
    # Revalidate provenance before downloading, then the runner checks
    # exact manifest and media digests and all native gates.
    run_id=str(e["bundle_run_id"])
    info=json.loads(gh(["run","view",run_id,"--json","conclusion,headBranch"]))
    if info.get("conclusion")!="success" or info.get("headBranch")!="main":raise Hold("APPROVED_RUN_PROVENANCE")
    approval_id=e["authorization_ref"].split(":")[1]
    repo=os.environ["GITHUB_REPOSITORY"]
    approval=json.loads(gh(["api","repos/"+repo+"/actions/runs/"+approval_id]))
    if (approval.get("event")!="workflow_dispatch" or approval.get("conclusion")!="success"
        or approval.get("head_branch")!="main" or approval.get("path")!=".github/workflows/meta-reels-v3-approve-queue.yml"
        or approval.get("actor",{}).get("login","").casefold()!=repo.split("/")[0].casefold()):
        raise Hold("OWNER_APPROVAL_PROVENANCE")
    with tempfile.TemporaryDirectory() as receipt:
        gh(["run","download",approval_id,"--name","REELS_V3_QUEUE_APPROVAL","--dir",receipt])
        if json.loads((Path(receipt)/"approved-entry.json").read_text())!=e:raise Hold("OWNER_APPROVAL_RECEIPT_MISMATCH")
    with tempfile.TemporaryDirectory() as d:
        gh(["run","download",run_id,"--name","REELS_V3_APPROVED_BUNDLE","--dir",d])
        env=dict(os.environ,REELS_BUNDLE_RUN_ID=run_id)
        # GitHub token is not needed by the publication subprocess.
        env.pop("GH_TOKEN",None)
        result=subprocess.run([sys.executable,"-m","tools.meta_reels_run_v3","--bundle",d,"--manifest-sha",e["manifest_sha256"],"--mode","queued"],env=env,timeout=850)
        if result.returncode:raise Hold("APPROVED_JOB_HELD")
if __name__=="__main__":
    try:main()
    except Hold as exc:
        msg=str(exc)
        print("PERIODIC_HOLD",msg if re.fullmatch(r"[A-Z0-9_:,]+",msg) else "UNCLASSIFIED",flush=True)
        sys.exit(1)
    except Exception as exc:
        print("PERIODIC_HOLD",type(exc).__name__,flush=True);sys.exit(1)
