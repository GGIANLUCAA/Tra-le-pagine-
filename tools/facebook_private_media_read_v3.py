"""Read exact private Facebook media. No public URL, writes, or credentials in logs."""
import hashlib, json, os
from pathlib import Path
import urllib.request

ACCOUNT="f2d42f60b79600cec7a84a2238ddc509"
BUCKET="artvision-studio-private"
PREFIX="facebook-staging/20261125/"
FILES={
 "02_Simberg_Facebook.mp4":(22139644,"571514c40f7a7c67d76634b1cd1ffefa85b7787ab1811ae7dba9084f500a7071"),
 "02_Simberg_cover.jpg":(1009717,"15f1b48a363f003105fdc93fa8e7d814592a4e7dafa0034729b8a53177216515"),
 "03_Le_Sidaner_cover.jpg":(845489,"4fa8a9eb2efa3ccf6f767c06f642ddb41ebd7f4a97f0f744550b9e1c0007dc1b"),
}
def read_verified(name):
    size,digest=FILES[name]
    raw=os.environ.get("ARTVISION_R2_READ_CREDENTIALS","").strip()
    token=os.environ.get("CLOUDFLARE_API_TOKEN","").strip()
    methods=[]
    if raw:
        def s3():
            import boto3
            from botocore.config import Config
            c=json.loads(raw)
            for key in ("access_key_id","secret_access_key"):
                if not isinstance(c.get(key),str) or not c[key].strip():
                    raise ValueError("Credential missing")
                print("::add-mask::"+c[key],flush=True)
            cli=boto3.client("s3",endpoint_url=f"https://{ACCOUNT}.r2.cloudflarestorage.com",region_name="auto",
                aws_access_key_id=c["access_key_id"],aws_secret_access_key=c["secret_access_key"],
                config=Config(connect_timeout=10,read_timeout=90,retries={"max_attempts":2},s3={"addressing_style":"path"}))
            res=cli.get_object(Bucket=BUCKET,Key=PREFIX+name)
            with res["Body"] as body:
                return body.read(size+1)
        methods.append(("BUCKET_SCOPED_S3",s3))
    if token:
        def rest():
            url=f"https://api.cloudflare.com/client/v4/accounts/{ACCOUNT}/r2/buckets/{BUCKET}/objects/{PREFIX}{name}"
            req=urllib.request.Request(url,headers={"Authorization":"Bearer "+token})
            with urllib.request.urlopen(req,timeout=90) as res:
                return res.read(size+1)
        methods.append(("LEGACY_REST",rest))
    if not methods:
        raise RuntimeError("BLOCKED_MEDIA_ACCESS: no configured read credential")
    for label,method in methods:
        try:
            b=method()
            if len(b)!=size or hashlib.sha256(b).hexdigest()!=digest:
                raise ValueError("Integrity mismatch")
            print("VERIFIED",label,name,size,digest,flush=True)
            return b
        except Exception as exc:
            print("SOURCE_FAILED",label,name,type(exc).__name__,flush=True)
    raise RuntimeError("BLOCKED_MEDIA_ACCESS: no authorized source passed integrity check")
if __name__=="__main__":
    import sys
    if sys.argv[1:]==["preflight"]:
        for name in FILES:
            read_verified(name)
        print("PREFLIGHT_PASS; NO META WRITE")
    elif sys.argv[1:]==["simberg"]:
        stage=Path("stage")
        stage.mkdir(exist_ok=True)
        for source,dest in (("02_Simberg_Facebook.mp4","reel.mp4"),("02_Simberg_cover.jpg","cover.jpg")):
            (stage/dest).write_bytes(read_verified(source))
    else:
        raise SystemExit("Unknown mode")
