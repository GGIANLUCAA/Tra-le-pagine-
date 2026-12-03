import hashlib
import tempfile
import unittest
from pathlib import Path
from review_queue import sample


class ReviewQueueTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.rows=[]
        for n in range(9):
            data=("preview"+str(n)).encode()
            sha=hashlib.sha256(data).hexdigest()
            filename=sha+".jpg"
            (self.root/filename).write_bytes(data)
            self.rows.append(dict(id=str(n),preview_file=filename,preview_sha256=sha,
                preview_bytes=len(data),aesthetic_raw=n,download_allowed=True,
                rights_evidence="fixture",analysis_status="VISUAL_V2_UNCALIBRATED",
                discovery_queries=[{"genre":"surreale"}],mood_tags=["surreale"]))

    def test_strata_and_blind_payload(self):
        result=sample({"records":self.rows},self.root,limit=3)
        self.assertEqual(result["count"],3)
        self.assertEqual({int(r["id"])//3 for r in result["items"]},{0,1,2})
        for row in result["items"]:
            self.assertEqual(set(row),{"id","preview_sha256","preview_file","decision"})
            self.assertEqual(row["decision"],"pending")
        self.assertFalse(result["upload_authorized"])

    def test_deterministic_order(self):
        self.assertEqual(sample({"records":self.rows},self.root),
                         sample({"records":list(reversed(self.rows))},self.root))

    def test_corruption_and_rights(self):
        (self.root/self.rows[0]["preview_file"]).write_bytes(b"corrupt")
        self.rows[1]["download_allowed"]=False
        self.assertEqual(sample({"records":self.rows},self.root)["count"],7)

    def test_review_and_duplicate_sha(self):
        row=self.rows[0]
        duplicate=dict(row,id="duplicate")
        review={"duplicate":dict(preview_sha256=row["preview_sha256"],reviewer="fixture",
                                 decision="rejected",artistic_rating=1)}
        result=sample({"records":self.rows+[duplicate]},self.root,review)
        self.assertEqual(result["count"],8)
        self.assertNotIn(row["preview_sha256"],[r["preview_sha256"] for r in result["items"]])

    def test_invalid_cap(self):
        for limit in (0,101,True):
            with self.assertRaises(ValueError):
                sample({"records":self.rows},self.root,limit=limit)

    def test_empty(self):
        self.assertEqual(sample({"records":[]},self.root)["items"],[])


if __name__=="__main__":
    unittest.main()
