import hashlib
import tempfile
import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
from hf_preflight import preflight, GB, BUCKET


class HFPreflightTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.now=datetime(2026,12,3,19,tzinfo=timezone.utc)
        self.snapshot=dict(account="gian00",bucket=BUCKET,inventory_complete=True,
                           free_tier_verified=True,zero_cost_verified=True,
                           scoped_bucket_write_verified=True,private_bucket_verified=True,
                           terms_verified=True,evidence_ref="synthetic fixture",
                           observed_at=self.now.isoformat(),account_bytes=20*GB,
                           free_limit_bytes=100*GB)
        self.receipts=[]
        for n in range(100):
            # Synthetic bytes only: exercise hash and quota logic, not JPEG decoding.
            data=f"fixture-{n}".encode()
            sha=hashlib.sha256(data).hexdigest()
            (self.root/(sha+".jpg")).write_bytes(data)
            self.receipts.append(dict(id=f"met:{n}",sha256=sha,bytes=len(data),
                asset_kind="original",object_key="originals/sha256/"+sha+".jpg",
                source_url=f"https://www.metmuseum.org/art/collection/search/{n}",
                original_url=f"https://images.metmuseum.org/test/{n}.jpg",
                rights_evidence="MET Open Access isPublicDomain=true",
                status="ORIGINAL_LOCAL_VERIFIED"))

    def check(self, snapshot=None, rows=None):
        return preflight(self.snapshot if snapshot is None else snapshot,
                         {"receipts":self.receipts if rows is None else rows},
                         self.root,self.now)

    def test_ready_is_not_authorization(self):
        r=self.check()
        self.assertEqual(r["status"],"OFFLINE_PLAN_READY_NOT_AUTHORIZED")
        self.assertEqual(r["distinct_local_originals"],100)
        self.assertFalse(r["upload_authorized"])
        self.assertEqual(r["cloud_written"],0)

    def test_manifest_is_deterministic_and_preserves_original_evidence(self):
        r=self.check()
        manifest=r["manifest"]
        self.assertEqual(len(manifest),100)
        self.assertEqual(sum(row["bytes"] for row in manifest),r["pending_bytes_conservative"])
        self.assertEqual(manifest,self.check(rows=list(reversed(self.receipts)))["manifest"])
        for row in manifest:
            self.assertEqual(row["object_key"],"artdiscovery/originals/sha256/"+row["sha256"]+".jpg")
            self.assertEqual(row["asset_kind"],"original")
            self.assertEqual(row["rights_evidence"],"MET Open Access isPublicDomain=true")
            self.assertTrue(row["source_url"].startswith("https://www.metmuseum.org/"))
            self.assertTrue(row["original_url"].startswith("https://images.metmuseum.org/"))

    def test_unknown_permissions_and_quota_hold(self):
        r=self.check(dict(self.snapshot,scoped_bucket_write_verified=False,account_bytes=None))
        self.assertEqual(r["status"],"HOLD")
        self.assertIn("SCOPED_BUCKET_WRITE_VERIFIED",r["reasons"])
        self.assertIn("QUOTA_UNKNOWN",r["reasons"])

    def test_warn_and_strict_cap(self):
        size=self.check()["pending_bytes_conservative"]
        self.assertTrue(self.check(dict(self.snapshot,account_bytes=80*GB-size))["warning_80gb"])
        self.assertIn("FREE_CAPACITY_HOLD",self.check(dict(self.snapshot,account_bytes=95*GB-size))["reasons"])
        self.assertIn("FREE_CAPACITY_HOLD",self.check(dict(self.snapshot,free_limit_bytes=20*GB+size))["reasons"])

    def test_stale_snapshot(self):
        r=self.check(dict(self.snapshot,observed_at=(self.now-timedelta(hours=2)).isoformat()))
        self.assertIn("STALE_INVENTORY",r["reasons"])

    def test_corrupt_bytes(self):
        (self.root/(self.receipts[0]["sha256"]+".jpg")).write_bytes(b"corrupt")
        r=self.check()
        self.assertIn("LOCAL_BYTES_MISMATCH",r["reasons"])
        self.assertEqual(r["distinct_local_originals"],99)

    def test_preview_and_duplicate_fail(self):
        rows=[dict(self.receipts[0],asset_kind="preview")]+self.receipts[1:]
        self.assertIn("INVALID_ORIGINAL_RECEIPT",self.check(rows=rows)["reasons"])
        self.assertIn("DUPLICATE_WORK_ID",self.check(rows=self.receipts+[self.receipts[0]])["reasons"])
        self.assertIn("PILOT_REQUIRES_100_DISTINCT_ORIGINALS",self.check(rows=self.receipts[:5])["reasons"])

    def test_owner_created_bucket_exact_case(self):
        self.assertEqual(BUCKET, "gian00/Gianluca")
        for old in ("gian00/artdiscovery-photos", "gian00/gianluca"):
            self.assertIn("ACCOUNT_OR_BUCKET_UNVERIFIED", self.check(dict(self.snapshot,bucket=old))["reasons"])

    def test_wrong_bucket_and_public_flag(self):
        r=self.check(dict(self.snapshot,bucket="someone/other",private_bucket_verified=False))
        self.assertIn("ACCOUNT_OR_BUCKET_UNVERIFIED",r["reasons"])
        self.assertIn("PRIVATE_BUCKET_VERIFIED",r["reasons"])


if __name__=="__main__":
    unittest.main()
