#!/usr/bin/env python3
"""Private Linux supervisor. No new hosting, cron or deployment.
Starts only when an operator runs it in an authorized environment.
"""
import argparse, fcntl, json, os, subprocess, sys, time, signal, tempfile
from datetime import datetime, timezone
from pathlib import Path
HERE=Path(__file__).resolve().parent

def run(args,timeout,stage):
    # Kill the entire child process group on timeout, including flock/Node.
    # Only the read-only export child receives the storage credential.
    allowed={"PATH","HOME","LANG","LC_ALL","TMPDIR","ARTVISION_MODEL","SYSTEMROOT"}
    if stage=="export": allowed.add("ARTVISION_CLOUDFLARE_API_TOKEN")
    env={k:v for k,v in os.environ.items() if k in allowed}
    child=subprocess.Popen(args,cwd=HERE,env=env,start_new_session=True)
    try: return child.wait(timeout=timeout)
    except BaseException:
        try: os.killpg(child.pid,signal.SIGKILL)
        except ProcessLookupError: pass
        child.wait()
        raise

def heartbeat(state, outcomes, stage, running):
    # Only operational status, never image bytes, keys or credentials.
    status = {"schema": "artvision-nonstop-health-v1",
              "updated_at": datetime.now(timezone.utc).isoformat(),
              "stage": stage, "running": running, "outcomes": outcomes,
              "gallery_updated": False, "publication": False}
    fd, tmp = tempfile.mkstemp(dir=state)
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(status, f); f.flush(); os.fsync(f.fileno())
        os.replace(tmp, state/"health.json")
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("private_root",type=Path)
    p.add_argument("--once",action="store_true")
    p.add_argument("--offline",action="store_true",help="only analyze existing cache, never access R2")
    p.add_argument("--interval",type=int,default=300)
    p.add_argument("--limit",type=int,default=200)
    a=p.parse_args()
    if a.interval<60 or a.limit<0:p.error("invalid limits")
    os.umask(0o077)
    root=a.private_root.resolve()
    repo=HERE.parent
    if root==repo or repo in root.parents: p.error("private state must stay outside repository")
    root.mkdir(parents=True,exist_ok=True)
    cache=root/"images";cache.mkdir(exist_ok=True)
    state=root/"state";state.mkdir(exist_ok=True)
    lock=(root/".supervisor.lock").open("a")
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:sys.exit("another supervisor running")
    while True:
        jobs=[]
        if not a.offline:jobs.append(("export",[sys.executable,str(HERE/"artvision_nonstop_private_export.py"),str(cache),"--limit",str(a.limit)],3600))
        jobs.extend([
          ("visual",[ "node",str(HERE/"artvision_nonstop_pilot.mjs"),str(cache),str(state/"visual"),"--max-new=80"],21600),
          ("similarity",[sys.executable,str(HERE/"artvision_nonstop_similarity.py"),str(cache),str(state/"similarity")],3600),
          ("pair_review",["node",str(HERE/"artvision_nonstop_pair_review.mjs"),str(cache),str(state/"similarity"/"similarity-candidates.json"),str(state/"pairs"),"40"],21600)])
        outcomes={}
        for name,cmd,timeout in jobs:
            heartbeat(state, outcomes, name, True)
            if name=="pair_review" and outcomes.get("similarity")!=0:
                outcomes[name]="HOLD_SIMILARITY";continue
            try:outcomes[name]=run(cmd,timeout,name)
            except (OSError,subprocess.TimeoutExpired):outcomes[name]="HOLD"
        heartbeat(state, outcomes, "idle" if not a.once else "finished", False)
        print(json.dumps({"cycle":outcomes,"gallery_updated":False,"publication":False}),flush=True)
        if a.once: return 0 if all(x==0 for x in outcomes.values()) else 1
        time.sleep(a.interval)
if __name__=="__main__":sys.exit(main())
