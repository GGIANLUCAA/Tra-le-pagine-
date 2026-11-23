#!/usr/bin/env python3
"""Bounded GitHub-to-private-R2 social-text rescue. No video upload, no publication.

On purpose this runner cannot operate unless the already-authenticated importer
provides its signed original SHA claim; it also needs explicit enablement for
writes. Conflicting or absent proofs always block, not guess.
"""
from __future__ import annotations
import argparse
import hashlib
import io
import json
import os
import pathlib
import tempfile
import time
import zipfile
from src.video_library_social_backfill_v1 import RecoveryBlocked, validate_bundle

REPO="GGIANLUCAA/Tra-le-pagine-"
ROOT="https://video-library-import.600led.workers.dev"
SITE="https://video-library-studio.600led.workers.dev"
AUD="vls-gh-import-2026"
GH=f"https://api.github.com/repos/{REPO}/actions/artifacts"
MAX_ZIP=400_000_000
token_cache=["",0.0]


def github_headers():
    token=os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        raise RuntimeError("Missing GitHub Actions read-only token")
    return {"Authorization":"Bearer "+token,
            "Accept":"application/vnd.github+json",
            "X-GitHub-Api-Version":"2022-11-28"}


def oidc_token(session):
    if token_cache[0] and time.time()-token_cache[1]<150:
        return token_cache[0]
    url=os.environ["ACTIONS_ID_TOKEN_REQUEST_URL"]
    secret=os.environ["ACTIONS_ID_TOKEN_REQUEST_TOKEN"]
    r=session.get(url,params={"audience":AUD},
       headers={"Authorization":"Bearer "+secret},timeout=20)
    r.raise_for_status()
    token_cache[:]=[r.json()["value"],time.time()]
    return token_cache[0]


def authenticated(session,method,route,params=None,data=None):
    r=session.request(method,ROOT+route,params=params,data=data,
         headers={"Authorization":"Bearer "+oidc_token(session)},timeout=70)
    r.raise_for_status()
    return r.json()


def list_artifacts(session,maximum=300):
    out=[]
    for page in range(1, min(12,(maximum+99)//100+1)):
        r=session.get(GH,headers=github_headers(),
            params={"per_page":100,"page":page},timeout=45)
        r.raise_for_status()
        block=r.json().get("artifacts",[])
        out.extend(a for a in block if not a.get("expired"))
        if len(block)<100:break
    out.sort(key=lambda a:(a.get("created_at") or "",a.get("id") or 0),reverse=True)
    seen=set();result=[]
    for a in out:
        if a.get("name") in seen:continue
        seen.add(a.get("name"))
        result.append(a)
    return result


def source_proof(proof):
    """Return R2 public-key + original SHA *claim* from signed import marker."""
    if proof.get("verified") is not True or proof.get("verification")!="R2_HEAD_AND_BYTE_LENGTH":
        raise RecoveryBlocked("No verified original GitHub-to-R2 marker")
    rows=proof.get("files")
    if not isinstance(rows,list) or len(rows)!=1:
        raise RecoveryBlocked("Multi-video or missing marker")
    f=rows[0]
    key=f.get("key");size=f.get("expected_size")
    sha=f.get("source_sha256_claimed")
    if not f.get("size_matches") or not sha:
        raise RecoveryBlocked("R2 size or source SHA claim unavailable")
    return key,sha,size


def guest_public_keys(session):
    """Never expose or alter texts for a hidden-only or guest-inaccessible key."""
    r=session.get(SITE+"/api/catalog",timeout=60)
    r.raise_for_status()
    data=r.json()
    return {x.get("key") for x in data.get("items",[])
            if x.get("available") is not False and isinstance(x.get("key"),str)}


def download_zip(session,artifact_id,package_size):
    if package_size is None or int(package_size)>MAX_ZIP:
        raise RecoveryBlocked("Artifact exceeds bounded network budget")
    with tempfile.TemporaryDirectory() as tmp:
        fp=pathlib.Path(tmp)/"package.zip"
        with session.get(f"{GH}/{artifact_id}/zip",headers=github_headers(),
                         timeout=180,stream=True) as r:
            r.raise_for_status()
            amount=0
            with fp.open("wb") as f:
                for block in r.iter_content(1024*1024):
                    if not block:continue
                    amount+=len(block)
                    if amount>MAX_ZIP:raise RecoveryBlocked("ZIP budget exceeded")
                    f.write(block)
        with zipfile.ZipFile(fp) as archive:
            yield archive


def restore_one(session,artifact,public_keys,apply=False):
    aid=artifact["id"]
    proof=authenticated(session,"GET","/artifact-proof",{"artifact":aid})
    key,sha,size=source_proof(proof)
    if key not in public_keys:
        raise RecoveryBlocked("MP4 not independently present in public catalog")
    # Never transfer an MP4; source hash proves the archive is the same original
    # asserted by the signed ledger. R2 hash independently remains unverified.
    from contextlib import contextmanager
    @contextmanager
    def archive_context():
        yield from download_zip(session,aid,artifact.get("size_in_bytes"))
    with archive_context() as archive:
        originals=validate_bundle(key,sha,size,archive)
    if not originals:
        return {"artifact":aid,"result":"NO_ORIGINAL_POSTS","transferred":0}
    transferred=skipped=0
    for name,data in sorted(originals.items()):
        q={"video":key,"name":name}
        state=authenticated(session,"GET","/production-file-status",q)
        if state.get("exists"):
            skipped+=1
            continue
        if not apply:
            skipped+=1
            continue
        digest=hashlib.sha256(data).hexdigest()
        ack=authenticated(session,"POST","/production-file",
                          {**q,"sha256":digest},data)
        check=authenticated(session,"GET","/production-file-status",q)
        if not ack.get("ok") or ack.get("sha256")!=digest or not check.get("exists") or check.get("size")!=len(data):
            raise RecoveryBlocked("Private attachment save not read-back verified")
        transferred+=1
    return {"artifact":aid,"result":"PRIVATE_DOCS_IMPORTED" if transferred else "NO_CHANGE_OR_DRY_RUN",
            "transferred":transferred,"already_or_dry_run":skipped}


def main():
    import requests
    p=argparse.ArgumentParser()
    p.add_argument("--apply",action="store_true",help="Explicitly enable limited text-only import")
    p.add_argument("--max-artifacts",type=int,default=2)
    p.add_argument("--max-probes",type=int,default=35)
    opts=p.parse_args()
    if os.getenv("GITHUB_REPOSITORY")!=REPO:
        raise SystemExit("BLOCKED: repository identity mismatch")
    if opts.apply and os.getenv("VLS_SOCIAL_RESTORE_ENABLED")!="true":
        raise SystemExit("BLOCKED: live private text restore gate disabled")
    if not 1<=opts.max_artifacts<=5 or not 1<=opts.max_probes<=100:
        raise SystemExit("BLOCKED: bounded limits required")
    s=requests.Session()
    keys=guest_public_keys(s)
    attempted=processed=0
    for a in list_artifacts(s,maximum=max(100,opts.max_probes)):
        if attempted>=opts.max_probes or processed>=opts.max_artifacts:break
        attempted+=1
        try:
            result=restore_one(s,a,keys,apply=opts.apply)
        except (RecoveryBlocked,requests.RequestException,KeyError,ValueError,zipfile.BadZipFile) as e:
            print(json.dumps({"artifact":a.get("id"),"status":"BLOCKED_OR_SKIP","reason":str(e)[:150]}),flush=True)
            continue
        if result["result"]!="NO_ORIGINAL_POSTS":
            processed+=1
        print(json.dumps(result),flush=True)
    print(json.dumps({"status":"COMPLETE","probed":attempted,"selected":processed,
          "mode":"TEXT_ONLY_APPLY" if opts.apply else "DRY_RUN_NO_WRITES",
          "publication_actions":0,"media_uploads":0}),flush=True)


if __name__=="__main__":
    main()
