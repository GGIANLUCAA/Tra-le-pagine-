"""Conservative private R2 capacity planning. No network calls or writes."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

GB = 1_000_000_000
WARN = 50 * GB
REVIEW = 80 * GB
STOP = 100 * GB
PILOT_CAP = 1 * GB

def plan(snapshot, pending_bytes, now=None):
    if type(pending_bytes) is not int or pending_bytes < 0:
        raise ValueError("invalid pending bytes")
    now = now or datetime.now(timezone.utc)
    stamp = datetime.fromisoformat(snapshot["observed_at"].replace("Z","+00:00"))
    age = (now - stamp).total_seconds()
    if not 0 <= age <= 3600 or snapshot.get("inventory_complete") is not True:
        raise ValueError("complete inventory no more than one hour old required")
    total = snapshot["account_bytes"]
    art = snapshot["artdiscovery_bytes"]
    if any(type(x) is not int or x < 0 for x in (total,art)) or art > total:
        raise ValueError("invalid storage inventory")
    projected = total + pending_bytes
    projected_art = art + pending_bytes
    return {
        "account_bytes": total,
        "artdiscovery_bytes": art,
        "pending_bytes_conservative": pending_bytes,
        "projected_account_bytes": projected,
        "projected_artdiscovery_bytes": projected_art,
        "estimated_full_month_standard_storage_usd": round(max(0,projected-10*GB)/GB*0.015,4),
        "status": "HOLD" if projected >= STOP or projected_art > PILOT_CAP else
                  "REVIEW" if projected >= REVIEW else "WARN" if projected >= WARN else "OK",
        "pilot_cap_bytes": PILOT_CAP,
        "billing_verified": False,
        "note": "Planning only. Does not verify invoice, request fees, taxes or grant upload authorization."
    }

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--snapshot",type=Path,required=True)
    p.add_argument("--pending-bytes",type=int,required=True)
    a=p.parse_args()
    result=plan(json.loads(a.snapshot.read_text()),a.pending_bytes)
    print(json.dumps(result,indent=2))
    if result["status"] in ("HOLD","REVIEW"):
        raise SystemExit(2)

if __name__=="__main__":
    main()
