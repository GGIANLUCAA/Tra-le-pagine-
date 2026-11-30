"""Private immutable staging only; never publish, import to the public site or call Meta."""
import argparse, hashlib, json, os, re, sys, urllib.parse, urllib.request, urllib.error
from pathlib import Path

BASE = "https://api.cloudflare.com/client/v4/accounts/f2d42f60b79600cec7a84a2238ddc509/r2/buckets/artvision-studio-private/"
MAX_BYTES = 90 * 1024 * 1024

class Hold(Exception):
    pass

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None

def require(condition,reason):
    if not condition: raise Hold(reason)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def validate(work, expected, size):
    require(bool(re.fullmatch(r"[a-z0-9][a-z0-9-]{0,79}",work)), "INVALID_WORK")
    require(bool(re.fullmatch(r"[a-f0-9]{64}",expected)), "INVALID_SHA")
    require(type(size) is int and 0<size<=MAX_BYTES, "INVALID_SIZE")

class API:
    def __init__(self, token):
        require(bool(token) and "\n" not in token,"EXISTING_SECRET_NOT_PRESENT")
        self.token=token
        self.opener=urllib.request.build_opener(NoRedirect())
    def request(self,path,method="GET",body=None,limit=1048576):
        headers={"Authorization":"Bearer "+self.token,"User-Agent":"ArtVision-Private-Stage/1.0","Accept":"*/*"}
        if body is not None: headers["Content-Type"]="application/octet-stream"
        req=urllib.request.Request(BASE+path,data=body,headers=headers,method=method)
        try:
            with self.opener.open(req,timeout=100) as r:
                return r.status,r.read(limit+1)
        except urllib.error.HTTPError as e:
            return e.code,b""
        except (OSError,ValueError):
            raise Hold("NETWORK_UNCONFIRMED_NO_RETRY") from None
    def metadata(self,path):
        status,raw=self.request(path)
        require(status==200,"R2_METADATA_HTTP_"+str(status))
        try: obj=json.loads(raw)
        except ValueError: raise Hold("R2_METADATA_INVALID") from None
        require(isinstance(obj,dict) and obj.get("success") is True and "result" in obj,"R2_METADATA_NOT_CONFIRMED")
        return obj["result"]

def stage(api,data,work,expected,size,allow_create=False,legacy_key=False):
    validate(work,expected,size)
    require(len(data)==size and sha(data)==expected,"SOURCE_INTEGRITY")
    managed=api.metadata("domains/managed")
    custom=api.metadata("domains/custom")
    require(managed.get("enabled") is False and custom.get("domains")==[],"BUCKET_PRIVACY_NOT_VERIFIED")
    key=("facebook-staging/20261130/cordelia-"+expected+".mp4") if legacy_key else ("facebook-staging/verified/"+work+"/"+expected+".mp4")
    require(not legacy_key or (work=="cordelia" and expected=="4550bec70fd3581ad22db367decb42eb448b0ef0770cf08806ce39bd78d9d5ef"),"LEGACY_IDENTITY_MISMATCH")
    status,existing=api.request("objects/"+key,limit=size)
    created=False
    if status==200:
        require(len(existing)==size and sha(existing)==expected,"EXISTING_OBJECT_MISMATCH")
    elif status==404:
        require(allow_create,"READBACK_ONLY_OBJECT_MISSING")
        listing=api.metadata("objects?"+urllib.parse.urlencode({"prefix":key,"per_page":20}))
        rows=listing if isinstance(listing,list) else listing.get("objects") if isinstance(listing,dict) else None
        require(isinstance(rows,list) and not rows,"OBJECT_EXISTENCE_AMBIGUOUS")
        # Content-addressed key; serialized GitHub workflow. REST PUT is not
        # an atomic conditional create against independent external writers.
        status,raw=api.request("objects/"+key,"PUT",data)
        require(status==200,"PUT_UNCONFIRMED_NO_RETRY")
        try: result=json.loads(raw)
        except ValueError: raise Hold("PUT_UNCONFIRMED_NO_RETRY") from None
        require(isinstance(result,dict) and result.get("success") is True,"PUT_UNCONFIRMED_NO_RETRY")
        created=True
    else: raise Hold("OBJECT_READ_HTTP_"+str(status))
    status,actual=api.request("objects/"+key,limit=size)
    require(status==200 and len(actual)==size and sha(actual)==expected,"READBACK_MISMATCH")
    return {"private_stage":"VERIFIED","work":work,"bytes":size,"sha256":expected,"new_upload":created,"bucket_public":False,"meta_writes":0,"release_eligible":False}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--file",type=Path,required=True)
    p.add_argument("--work",required=True)
    p.add_argument("--sha256",required=True)
    p.add_argument("--bytes",type=int,required=True)
    p.add_argument("--receipt",type=Path,required=True)
    p.add_argument("--allow-create",action="store_true")
    p.add_argument("--legacy-cordelia",action="store_true")
    a=p.parse_args()
    validate(a.work,a.sha256,a.bytes)
    require(a.file.is_file() and not a.file.is_symlink() and a.file.stat().st_size==a.bytes,"SOURCE_FILE_INVALID")
    token=os.environ.get("ARTVISION_CLOUDFLARE_API_TOKEN","").strip()
    require(bool(token) and "\n" not in token,"EXISTING_SECRET_NOT_PRESENT")
    print("::add-mask::"+token,flush=True)
    report=stage(API(token),a.file.read_bytes(),a.work,a.sha256,a.bytes,a.allow_create,a.legacy_cordelia)
    a.receipt.write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report),flush=True)

if __name__=="__main__":
    try: main()
    except Hold as exc:
        print("PRIVATE_STAGE_HOLD",str(exc),flush=True);sys.exit(1)
    except Exception as exc:
        print("PRIVATE_STAGE_HOLD",type(exc).__name__,flush=True);sys.exit(1)
