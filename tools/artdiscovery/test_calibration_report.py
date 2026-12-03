"""Synthetic tests: identical image samples, no social or publication inference."""
import hashlib
import tempfile
import unittest
from pathlib import Path
from calibration_report import compare


class CalibrationReportTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.rows=[]
        self.reviews={}
        for n in range(5):
            data=("fixture-"+str(n)).encode()
            sha=hashlib.sha256(data).hexdigest()
            (self.root/(sha+".jpg")).write_bytes(data)
            self.rows.append(dict(id=str(n),preview_file=sha+".jpg",preview_sha256=sha,
                preview_bytes=len(data),aesthetic_raw=n,composition=4-n,originality=4-n,
                emotion_proxy=4-n,download_allowed=True,rights_evidence="fixture",
                analysis_status="VISUAL_V2_UNCALIBRATED",
                discovery_queries=[{"genre":"surreale"}],mood_tags=["surreale"]))
            self.reviews[str(n)]=dict(preview_sha256=sha,reviewer="fixture",
                decision="rejected" if n<2 else "approved",artistic_rating=5-n)

    def evaluate(self):
        return compare({"records":self.rows},self.root,self.reviews)

    def test_same_sample_models(self):
        result=self.evaluate()
        cohort=result["genres"]["surreale"]
        self.assertEqual(cohort["reviewed_distinct"],5)
        self.assertEqual(cohort["comparable_pairs"],10)
        self.assertEqual(cohort["raw_agreement"],0.0)
        self.assertEqual(cohort["blended_agreement"],1.0)
        self.assertEqual(cohort["status"],"DESCRIPTIVE_ONLY")
        self.assertFalse(result["automatic_weight_changes"])
        self.assertFalse(result["social_prediction"])

    def test_insufficient_ratings(self):
        self.reviews.pop("0")
        cohort=self.evaluate()["genres"]["surreale"]
        self.assertEqual(cohort["reviewed_distinct"],4)
        self.assertIsNone(cohort["raw_agreement"])
        self.assertEqual(cohort["status"],"INSUFFICIENT_EVIDENCE")

    def test_stale_digest_and_boolean_rating(self):
        self.reviews["0"]["preview_sha256"]="0"*64
        self.reviews["1"]["artistic_rating"]=True
        self.assertEqual(self.evaluate()["genres"]["surreale"]["reviewed_distinct"],3)

    def test_human_ties_excluded_from_both_models(self):
        self.reviews["0"]["artistic_rating"]=4
        cohort=self.evaluate()["genres"]["surreale"]
        self.assertEqual(cohort["comparable_pairs"],9)
        self.assertEqual(cohort["raw_agreement"],0.0)
        self.assertEqual(cohort["blended_agreement"],1.0)

    def test_corrupted_preview_not_counted(self):
        (self.root/self.rows[0]["preview_file"]).write_bytes(b"corrupt")
        cohort=self.evaluate()["genres"]["surreale"]
        self.assertEqual(cohort["cohort"],4)
        self.assertEqual(cohort["status"],"INSUFFICIENT_EVIDENCE")

    def test_no_reviews_no_claim(self):
        self.reviews={}
        self.assertEqual(self.evaluate()["genres"]["surreale"]["status"],"INSUFFICIENT_EVIDENCE")


if __name__=="__main__":
    unittest.main()
