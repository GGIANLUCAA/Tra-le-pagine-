"""Private, content-addressed ArtDiscovery preview transfer. Dry-run by default."""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path

BUCKET="artvision-studio-private"
PREFIX="artdiscovery/v2/previews/"
HEX=re.compile(r"^[0-9a-f]{64}$")

def digest(data):
    return hashlib.sha256(data).hexdigest()

def candidates(report, directory):
    directory=directory.resolve()
    seen=set()
    for row in report.get("records",[]):
        if row.get("analysis_status")!="VISUAL_V2_UNCALIBRATED" or not row.get("download_allowed") or not row.get("rights_evidence"):
            continue
        if row.get("preview_available") is False:
            continue
        sha=row.get("preview_sha256","")
        filename=row.get("preview_file","")
        if not HEX.fullmatch(sha) or not re.fullmatch(r"[0-9a-f]{64}\.jpg",filename):
            raise ValueError("invalid preview integrity metadata")
        path=(directory/filename).resolve()
        if path.parent!=directory or not path.is_file():
            raise ValueError("preview missing or outside private directory")
        if path.stat().st_size>8_000_000:
            raise ValueError("preview exceeds 8 MB cap")
        data=path.read_bytes()
        if digest(data)!=sha or len(data)!=row.get("preview_bytes"):
            raise ValueError("preview digest or length mismatch")
        if sha not in seen:
            seen.add(sha)
            yield PREFIX+sha+".jpg",data

def transfer(client, objects, *, apply=False, max_items=20, max_bytes=20_000_000):
    if not 1<=max_items<=100 or not 1<=max_bytes<=100_000_000:
        raise ValueError("invalid transfer budget")
    receipts=[]
    total=0
    for key,data in objects:
        if len(receipts)>=max_items or total+len(data)>max_bytes:
            break
        total+=len(data)
        sha=digest(data)
        if key!=PREFIX+sha+".jpg":
            raise ValueError("invalid content address")
        if not apply:
            receipts.append({"key":key,"bytes":len(data),"sha256":sha,"status":"DRY_RUN"})
            continue
        try:
            current=client.get_object(Bucket=BUCKET,Key=key)
        except Exception as exc:
            status=getattr(exc,"response",{}).get("ResponseMetadata",{}).get("HTTPStatusCode")
            if status!=404:
                raise
            # Conditional write: never silently replace an existing object.
            client.put_object(Bucket=BUCKET,Key=key,Body=data,ContentType="image/jpeg",
                              Metadata={"sha256":sha},IfNoneMatch="*")
            current=client.get_object(Bucket=BUCKET,Key=key)
        stream=current["Body"]
        try:
            readback=stream.read(len(data)+1)
        finally:
            stream.close()
        if len(readback)!=len(data) or digest(readback)!=sha:
            raise ValueError("R2 readback integrity mismatch")
        receipts.append({"key":key,"bytes":len(data),"sha256":sha,"status":"R2_READBACK_VERIFIED"})
    return {"receipts":receipts,"bytes":total,"verified":sum(r["status"]=="R2_READBACK_VERIFIED" for r in receipts)}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--report",type=Path,required=True)
    p.add_argument("--preview-dir",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--max-items",type=int,default=20)
    p.add_argument("--max-bytes",type=int,default=20_000_000)
    p.add_argument("--ledger",type=Path,help="Private file of prior SHA-verified objects")
    p.add_argument("--budget-snapshot",type=Path,help="Fresh complete account inventory; mandatory for live transfer")
    p.add_argument("--apply",action="store_true")
    a=p.parse_args()
    if any(path and path.resolve().is_relative_to(Path(__file__).resolve().parents[2])
           for path in (a.out, a.ledger)):
        p.error("R2 receipts must be outside the repository")
    client=None
    ledger = {}
    if a.apply and a.ledger and a.ledger.exists():
        ledger = json.loads(a.ledger.read_text(encoding="utf-8"))
    if a.apply:
        from storage_budget import plan
        if not a.budget_snapshot:
            p.error("fresh account inventory required for live transfer")
        budget = plan(json.loads(a.budget_snapshot.read_text(encoding="utf-8")), a.max_bytes)
        if budget["status"] in ("HOLD", "REVIEW"):
            p.error("storage budget gate: " + budget["status"])
        print(json.dumps({"storage_budget": budget}))
        # Approval covers private storage, credentials and verified quota only.
        if os.environ.get("ARTDISCOVERY_R2_APPROVED")!="yes":
            p.error("private storage and quota preflight not approved")
        import boto3
        from botocore.config import Config
        account=os.environ["ARTDISCOVERY_R2_ACCOUNT"]
        if not re.fullmatch(r"[0-9a-f]{32}",account):
            p.error("invalid account")
        client=boto3.client("s3",endpoint_url=f"https://{account}.r2.cloudflarestorage.com",
            aws_access_key_id=os.environ["ARTDISCOVERY_R2_ACCESS_KEY"],
            aws_secret_access_key=os.environ["ARTDISCOVERY_R2_SECRET_KEY"],region_name="auto",
            config=Config(retries={"total_max_attempts":2},connect_timeout=10,read_timeout=30))
    report=json.loads(a.report.read_text(encoding="utf-8"))
    pending = ((key, data) for key, data in candidates(report, a.preview_dir)
               if ledger.get(key) != digest(data))
    data=transfer(client,pending,apply=a.apply,max_items=a.max_items,max_bytes=a.max_bytes)
    data["previously_verified"] = len(ledger)
    if a.apply and a.ledger:
        ledger.update({item["key"]: item["sha256"] for item in data["receipts"]})
        a.ledger.parent.mkdir(parents=True, exist_ok=True)
        checkpoint = a.ledger.with_suffix(".tmp")
        checkpoint.write_text(json.dumps(ledger, indent=2), encoding="utf-8")
        checkpoint.replace(a.ledger)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    tmp=a.out.with_suffix(".tmp")
    tmp.write_text(json.dumps(data,indent=2),encoding="utf-8")
    tmp.replace(a.out)
    print(json.dumps({"bytes":data["bytes"],"verified":data["verified"],"planned":len(data["receipts"])}))

if __name__=="__main__":
    main()
