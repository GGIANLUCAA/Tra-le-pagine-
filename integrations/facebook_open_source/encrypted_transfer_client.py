"""One-run proof-of-possession transfer; never writes to Meta or exports plaintext."""
import base64, hashlib, json, os, re, subprocess, time
from pathlib import Path
import requests
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
BASE="https://artvision-fb-encrypted-transfer-test.600led.workers.dev"
CHUNK=1048576
FILES={"video":("reel.mp4",22139644,"571514c40f7a7c67d76634b1cd1ffefa85b7787ab1811ae7dba9084f500a7071"),"cover":("cover.jpg",1009717,"15f1b48a363f003105fdc93fa8e7d814592a4e7dafa0034729b8a53177216515")}
def b64(b): return base64.urlsafe_b64encode(b).decode().rstrip("=")
def unb64(s): return base64.urlsafe_b64decode(s+"="*((4-len(s)%4)%4))
def jwk(k):
    p=k.public_key().public_numbers()
    return {"kty":"RSA","n":b64(p.n.to_bytes((p.n.bit_length()+7)//8,"big")),"e":b64(p.e.to_bytes((p.e.bit_length()+7)//8,"big"))}
def run():
    rid=os.environ["GITHUB_RUN_ID"]; sha=os.environ["GITHUB_SHA"]
    assert re.fullmatch(r"[0-9]+",rid) and re.fullmatch(r"[0-9a-f]{40}",sha)
    assert os.environ["GITHUB_REPOSITORY"]=="GGIANLUCAA/Tra-le-pagine-"
    assert os.environ["GITHUB_REF"]=="refs/heads/feature/facebook-graphpost-mcp-v1"
    s=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    e=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    p=Path("requests/facebook-transfer")/(rid+".json")
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps({"run_id":rid,"head_sha":sha,"scope":"simberg-v218-transfer-only","expires":int(time.time())+480,"signing":jwk(s),"encryption":jwk(e)}))
    for args in [["git","config","user.name","github-actions[bot]"],["git","config","user.email","41898282+github-actions[bot]@users.noreply.github.com"],["git","add",str(p)],["git","commit","-m","Temporary public key for encrypted media transfer"],["git","push","origin","HEAD:refs/heads/feature/facebook-graphpost-mcp-v1"]]:
        subprocess.run(args,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    print("PUBLIC_KEY_REGISTERED",flush=True)
    q=requests.get(BASE+"/v1/"+rid+"/cover/0",timeout=20,allow_redirects=False)
    if q.status_code!=401: raise RuntimeError("Anonymous proof check failed: "+str(q.status_code))
    print("ANONYMOUS_DENIED",flush=True)
    stage=Path("stage");stage.mkdir(exist_ok=True)
    for asset,(name,size,expected) in FILES.items():
        with (stage/name).open("wb") as out:
            for i in range((size+CHUNK-1)//CHUNK):
                path=f"/v1/{rid}/{asset}/{i}"
                # Only reads; a retry cannot create a post.
                for attempt in range(45):
                    stamp=str(int(time.time()));aad=("GET|"+path+"|"+stamp).encode()
                    sig=s.sign(aad,padding.PSS(mgf=padding.MGF1(hashes.SHA256()),salt_length=32),hashes.SHA256())
                    r=requests.get(BASE+path,headers={"X-Transfer-Time":stamp,"X-Transfer-Signature":b64(sig)},timeout=30,allow_redirects=False)
                    if r.status_code==200: break
                    print("TRANSFER_HTTP",r.status_code,r.headers.get("X-Artvision-Transfer-Status","no-diagnostic"),flush=True)
                    if r.status_code not in (403,429,503):break
                    time.sleep(5)
                if r.status_code!=200 or r.headers.get("X-Artvision-Transfer-Status")!="encrypted":raise RuntimeError("Encrypted transfer blocked")
                key=e.decrypt(unb64(r.headers["X-Wrapped-Key"]),padding.OAEP(mgf=padding.MGF1(hashes.SHA256()),algorithm=hashes.SHA256(),label=None))
                data=AESGCM(key).decrypt(unb64(r.headers["X-Transfer-IV"]),r.content,aad)
                if len(data)!=min(CHUNK,size-i*CHUNK): raise RuntimeError("Chunk length mismatch")
                out.write(data)
        with (stage/name).open("rb") as fh: digest=hashlib.file_digest(fh,"sha256").hexdigest()
        if (stage/name).stat().st_size!=size or digest!=expected:raise RuntimeError("File integrity mismatch")
        print("TRANSFER_SHA256_OK",name,size,flush=True)
    print("PRIVATE_TRANSFER_PASS_NO_META_WRITE",flush=True)
if __name__=="__main__":run()
