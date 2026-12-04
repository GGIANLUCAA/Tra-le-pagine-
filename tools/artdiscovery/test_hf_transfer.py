import hashlib
import io
import tempfile
import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
from types import SimpleNamespace
from PIL import Image
from hf_transfer import transfer, BUCKET

class Denied(Exception):
    response=SimpleNamespace(status_code=403)

class PrivateApi:
    def __init__(self):
        self.files={}
        self.writes=[]
        self.private=True
        self.corrupt=False
    def bucket_info(self, bucket_id):
        return SimpleNamespace(id=bucket_id,private=self.private,size=sum(map(len,self.files.values())))
    def list_bucket_tree(self, bucket, recursive):
        return [SimpleNamespace(type="file",path=k,size=len(v)) for k,v in self.files.items()]
    def batch_bucket_files(self,bucket,add):
        for body,key in add:
            self.writes.append(key)
            self.files[key]=body
    def download_bucket_files(self,bucket,files):
        for key,dest in files:
            raw=self.files[key]
            Path(dest).write_bytes((b"x"+raw[1:]) if self.corrupt else raw)

class AnonymousApi:
    def bucket_info(self,**kwargs): raise Denied()
    def download_bucket_files(self,*args,**kwargs): raise Denied()

class TransferTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.now=datetime(2026,12,4,5,40,tzinfo=timezone.utc)
        self.snapshot=dict(account="gian00",bucket=BUCKET,inventory_complete=True,
            free_tier_verified=True,zero_cost_verified=True,scoped_bucket_write_verified=True,
            private_bucket_verified=True,terms_verified=True,evidence_ref="synthetic test",
            observed_at=self.now.isoformat(),account_bytes=1_000_000,free_limit_bytes=100_000_000_000)
        self.rows=[]
        for n in range(100):
            f=io.BytesIO()
            Image.new("RGB",(32,32),(n,255-n,n*2)).save(f,"JPEG",quality=100)
            data=f.getvalue()
            sha=hashlib.sha256(data).hexdigest()
            (self.root/(sha+".jpg")).write_bytes(data)
            self.rows.append(dict(id=f"met:{n}",sha256=sha,bytes=len(data),asset_kind="original",
                object_key="originals/sha256/"+sha+".jpg",source_url=f"https://www.metmuseum.org/art/collection/search/{n}",
                original_url=f"https://images.metmuseum.org/test/{n}.jpg",
                rights_evidence="MET Open Access isPublicDomain=true",status="ORIGINAL_LOCAL_VERIFIED"))
        self.api=PrivateApi()
    def run_transfer(self,**kwargs):
        return transfer(kwargs.pop("snapshot",self.snapshot),{"receipts":kwargs.pop("rows",self.rows)},
            self.root,api=self.api,anonymous_api=AnonymousApi(),clock=lambda:self.now,**kwargs)
    def test_dry_run_never_writes(self):
        self.assertEqual(self.run_transfer()["status"],"DRY_RUN")
        self.assertEqual(self.api.writes,[])
    def test_full_transfer_and_idempotent_readback(self):
        r=self.run_transfer(apply=True)
        self.assertEqual(r["status"],"PILOT_REMOTE_VERIFIED",r)
        self.assertEqual(r["new_verified"],100)
        self.assertFalse(r["publication_authorized"])
        again=self.run_transfer(apply=True)
        self.assertEqual(again["existing_verified"],100)
        self.assertEqual(again["new_verified"],0)
        self.assertEqual(len(self.api.writes),100)
    def test_bad_privacy_and_stale_quota_never_write(self):
        self.api.private=False
        self.assertEqual(self.run_transfer(apply=True)["status"],"HOLD")
        self.api.private=True
        self.assertEqual(self.run_transfer(apply=True,snapshot=dict(self.snapshot,
            observed_at=(self.now-timedelta(hours=2)).isoformat()))["status"],"HOLD")
        self.assertEqual(self.api.writes,[])
    def test_partial_write_not_reported_verified(self):
        self.api.corrupt=True
        r=self.run_transfer(apply=True)
        self.assertEqual(r["status"],"PARTIAL_HOLD")
        self.assertEqual(r["attempted_new"],1)
        self.assertEqual(r["verified"],0)
    def test_wrong_existing_bytes_not_overwritten(self):
        first=min(self.rows,key=lambda x:x["object_key"])
        self.api.files["artdiscovery/"+first["object_key"]]=b"bad"
        r=self.run_transfer(apply=True)
        self.assertEqual(r["status"],"HOLD")
        self.assertEqual(self.api.writes,[])
    def test_incomplete_pilot_and_bad_local_file_hold(self):
        self.assertEqual(self.run_transfer(apply=True,rows=self.rows[:99])["status"],"HOLD")
        (self.root/(self.rows[0]["sha256"]+".jpg")).write_bytes(b"corrupt")
        self.assertEqual(self.run_transfer(apply=True)["status"],"HOLD")
        self.assertEqual(self.api.writes,[])

if __name__=="__main__":
    unittest.main()
