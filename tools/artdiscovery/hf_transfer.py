"""Private HF original pilot transfer. No implicit upload, no deletion.

Call only from the existing authorized runner with a freshly verified account
snapshot and a scoped client. The offline preflight remains authoritative.
A content-addressed key is not a substitute for byte-exact remote readback.
"""
from datetime import datetime, timezone
from pathlib import Path
import tempfile
import hashlib
from hf_preflight import preflight, BUCKET
from originals_verify import verify

MAX_PILOT_BYTES = 500_000_000

def _readback(api, key, expected, size):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "readback.jpg"
        api.download_bucket_files(BUCKET, files=[(key, str(path))])
        if path.is_symlink() or not path.is_file() or path.stat().st_size != size:
            raise ValueError("remote length mismatch")
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError("remote SHA256 mismatch")

def transfer(snapshot, receipts, directory, *, api=None, anonymous_api=None,
             apply=False, clock=None):
    """Return explicit evidence; interrupted uploads are not reported as verified."""
    clock = clock or (lambda: datetime.now(timezone.utc))
    plan = preflight(snapshot, receipts, directory, clock())
    result = {"status":"HOLD", "bucket":BUCKET, "reasons":list(plan["reasons"]),
              "planned":plan["distinct_local_originals"],"verified":0,
              "new_verified":0,"existing_verified":0,"attempted_new":0,
              "attempted_new_bytes":0,"receipts":[],"publication_authorized":False}
    if plan["status"] != "OFFLINE_PLAN_READY_NOT_AUTHORIZED":
        return result
    if plan["pending_bytes_conservative"] > MAX_PILOT_BYTES:
        result["reasons"].append("PILOT_BYTE_CAP")
        return result
    if not apply:
        result["status"]="DRY_RUN"
        return result
    if api is None or anonymous_api is None:
        result["reasons"].append("SCOPED_CLIENTS_REQUIRED")
        return result
    stage="local_jpeg_validation"
    try:
        # Validate all bytes before the first network write; do not retain all files in RAM.
        root=Path(directory).resolve()
        for item in plan["manifest"]:
            path=root/(item["sha256"]+".jpg")
            if path.is_symlink() or path.stat().st_size!=item["bytes"]:
                raise ValueError("local file changed")
            meta=verify(path.read_bytes())
            if meta["sha256"]!=item["sha256"] or meta["bytes"]!=item["bytes"]:
                raise ValueError("local JPEG changed")
        stage="private_bucket"
        info=api.bucket_info(bucket_id=BUCKET)
        if info.id!=BUCKET or info.private is not True:
            raise ValueError("wrong bucket or privacy")
        if type(info.size) is not int or info.size<0 or info.size>snapshot["account_bytes"]:
            raise ValueError("live bucket size not covered by account inventory")
        for field in ("cdn_regions","prewarmed_regions","pre_warming_regions"):
            if getattr(info,field,None):
                raise ValueError("prewarming enabled")
        stage="anonymous_privacy"
        try:
            anonymous_api.bucket_info(bucket_id=BUCKET)
        except Exception as exc:
            code=getattr(getattr(exc,"response",None),"status_code",None)
            if code not in (401,403,404):
                raise
        else:
            raise ValueError("anonymous bucket access allowed")
        stage="inventory"
        existing={}
        for n,item in enumerate(api.list_bucket_tree(BUCKET,recursive=True)):
            if n>=10000:
                raise ValueError("bounded inventory exceeded")
            if item.type=="file":
                if item.path in existing:
                    raise ValueError("duplicate remote inventory key")
                existing[item.path]=item.size
        stamp=datetime.fromisoformat(snapshot["observed_at"].replace("Z","+00:00"))
        for item in plan["manifest"]:
            stage="freshness"
            if not 0 <= (clock()-stamp).total_seconds() <= 3600:
                raise ValueError("account inventory expired")
            key=item["object_key"]
            stage="local_recheck"
            path=root/(item["sha256"]+".jpg")
            if path.is_symlink() or path.stat().st_size!=item["bytes"]:
                raise ValueError("local file changed")
            body=path.read_bytes()
            if hashlib.sha256(body).hexdigest()!=item["sha256"]:
                raise ValueError("local file changed")
            present=key in existing
            if present:
                stage="existing_integrity"
                if existing[key]!=item["bytes"]:
                    raise ValueError("existing remote length mismatch; never overwrite")
            else:
                stage="upload"
                result["attempted_new"]+=1
                result["attempted_new_bytes"]+=len(body)
                api.batch_bucket_files(BUCKET,add=[(body,key)])
            stage="remote_readback"
            _readback(api,key,item["sha256"],item["bytes"])
            result["receipts"].append({**item,"status":"REMOTE_VERIFIED",
                "new":not present})
            result["verified"]+=1
            result["existing_verified" if present else "new_verified"]+=1
        # The initial canary separately proves anonymous file denial.
        # Check it again on a real archived photo without exposing credentials.
        stage="anonymous_asset_denial"
        with tempfile.TemporaryDirectory() as tmp:
            try:
                anonymous_api.download_bucket_files(BUCKET,files=[
                    (plan["manifest"][0]["object_key"],str(Path(tmp)/"anonymous.jpg"))])
            except Exception as exc:
                code=getattr(getattr(exc,"response",None),"status_code",None)
                if code not in (401,403,404):
                    raise
            else:
                raise ValueError("anonymous image access allowed")
        result["status"]="PILOT_REMOTE_VERIFIED"
    except Exception as exc:
        # Do not log provider exception text: it may contain a signed URL.
        result["status"]="PARTIAL_HOLD" if result["attempted_new"] or result["verified"] else "HOLD"
        result["reasons"].append(stage+":"+type(exc).__name__)
        result["http_status"]=getattr(getattr(exc,"response",None),"status_code",None)
    return result
