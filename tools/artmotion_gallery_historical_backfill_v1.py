"""One-off recovery of exact, already-collected bank artifacts; no Vidu calls."""
import hashlib, json, os, re, subprocess, sys, urllib.parse, zipfile, io
from pathlib import Path
from tools.artmotion_private_archive_v1 import archive, private, verify
from tools.artvision_private_r2_stage_v1 import API, Hold

PREFIX="CHAT_GATEWAY_V1_artmotion-bank-"
REJECTED={"hooch-leisure-v1","tissot-tea-v1"}
MAX_BYTES=192*1024*1024
MAX_ONE=24*1024*1024
REPO=os.environ["GITHUB_REPOSITORY"]
REPORT=Path("artmotion-gallery-backfill-report.json")
def gh(path, raw=False):
    p=subprocess.run(["gh","api","--method","GET",f"repos/{REPO}/{path}"],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=100)
    if p.returncode: raise Hold("GITHUB_READ_UNAVAILABLE")
    return p.stdout if raw else json.loads(p.stdout)
def must(x, reason):
    if not x: raise Hold(reason)
def main():
    token=os.environ.get("ARTVISION_CLOUDFLARE_API_TOKEN","").strip()
    if not token: raise Hold("EXISTING_SECRET_NOT_PRESENT")
    print("::add-mask::"+token,flush=True)
    api=API(token); private(api)
    existing=api.metadata("objects?"+urllib.parse.urlencode({"prefix":"artmotion/archive/","per_page":1000}))
    must(isinstance(existing,list) and len(existing)<1000,"LIST_UNCONFIRMED")
    keys={x["key"].split("/")[2] for x in existing if isinstance(x.get("key"),str) and re.fullmatch(r"artmotion/archive/[a-z0-9-]+/[a-f0-9]{64}\.zip",x["key"])}
    entries=[]
    for f in Path("queue/vidu_api_attempts").glob(PREFIX+"*.json"):
        key=f.stem[len(PREFIX):]
        if key in REJECTED or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,59}",key): continue
        j=json.loads(f.read_text())
        if j.get("status")=="video_collected" and j.get("technical_decode")=="PASS" and j.get("paid_post_count")==1:
            entries.append((key,j))
    # Owner just reviewed this clip: recover it first; then stable key order.
    entries.sort(key=lambda t:(t[0]!="chase-10470-v1",t[0]))
    rows=[]; used=0
    def save():
        REPORT.write_text(json.dumps({"eligible_ledgers":len(entries),"existing_at_start":len(keys),"new_bytes":used,"rows":rows},indent=2)+"\n")
    save()
    for key,j in entries:
        row={"key":key};rows.append(row)
        try:
            if key in keys:
                row["status"]="ALREADY_ARCHIVED";continue
            run=str(j.get("run_id",""))
            must(re.fullmatch(r"[0-9]+",run) is not None,"NO_EXACT_RUN")
            must(j.get("artifact_name")=="ARTMOTION_BANK_"+run,"ARTIFACT_IDENTITY")
            r=gh("actions/runs/"+run)
            must(r.get("name")=="ArtMotion - half-hour clip bank" and r.get("path")==".github/workflows/artmotion-half-hour-bank-20261202.yml" and r.get("head_branch")=="main" and r.get("conclusion")=="success" and r.get("head_repository",{}).get("full_name","").lower()==REPO.lower(),"UNTRUSTED_PRODUCER")
            a=gh("actions/runs/"+run+"/artifacts?name=ARTMOTION_BANK_"+run+"&per_page=100")
            must(a.get("total_count")==1,"NO_UNIQUE_ARTIFACT")
            aid=a["artifacts"][0]["id"]
            meta=gh("actions/artifacts/"+str(aid))
            size=meta.get("size_in_bytes",0)
            must(meta.get("expired") is False and 0<size<=MAX_ONE,"EXPIRED_OR_SIZE_GATE")
            must(used+size<=MAX_BYTES,"BACKFILL_BYTE_CAP")
            data=gh("actions/artifacts/"+str(aid)+"/zip",True)
            must(verify(data,meta,int(run))==key,"KEY_MISMATCH")
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                rec=json.loads(z.read("RECEIPT.json"))
            for k in ("task_id","original_sha256","source_sha256","preview_sha256","plan_sha256"):
                must(rec.get(k)==j.get(k),"LEDGER_MISMATCH_"+k)
            # Same verified, content-addressed R2 archive already authorized by the owner.
            result=archive(api,data,meta,int(run),allow_create=True)
            row.update(result)
            if result.get("created"): used+=size
        except Hold as exc:
            row.update(status="HOLD",reason=str(exc))
            if any(x in str(exc) for x in ("PUT_UNCONFIRMED","READBACK_MISMATCH","NETWORK_UNCONFIRMED","BUCKET_PRIVACY")):
                save(); print("STOP_AMBIGUOUS_ARCHIVE",flush=True);break
        except (ValueError,KeyError,subprocess.TimeoutExpired):
            row.update(status="HOLD",reason="READ_OR_FORMAT_UNCONFIRMED")
        finally:
            save();print(key,row.get("status"),row.get("reason",""),flush=True)
    private(api)
    print("BACKFILL_SUMMARY",json.dumps({"new":sum(x.get("created") is True for x in rows),"new_bytes":used,"holds":sum(x.get("status")=="HOLD" for x in rows),"existing":sum(x.get("status")=="ALREADY_ARCHIVED" for x in rows)}),flush=True)
if __name__=="__main__":
    try: main()
    except Hold as exc: print("BACKFILL_HOLD",str(exc),flush=True);sys.exit(1)
