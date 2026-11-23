import hashlib
import io
import json
import unittest
import zipfile
from unittest.mock import patch

from scripts import video_library_social_recovery_runner_v1 as runner
from src.video_library_social_backfill_v1 import RecoveryBlocked

VIDEO=b"\x00\x00\x00\x18ftypisom"+b"Z"*140000
KEY="ARTVISION_EXACT_SOURCE.mp4"
SHA=hashlib.sha256(VIDEO).hexdigest()


class RestoreRunnerTests(unittest.TestCase):
    def proof(self):
        return {"verified":True,"verification":"R2_HEAD_AND_BYTE_LENGTH",
                "files":[{"key":KEY,"expected_size":len(VIDEO),"size_matches":True,
                          "source_sha256_claimed":SHA}]}

    def test_exact_original_proof(self):
        self.assertEqual(runner.source_proof(self.proof()),(KEY,SHA,len(VIDEO)))

    def test_no_sha_no_recovery(self):
        proof=self.proof()
        del proof["files"][0]["source_sha256_claimed"]
        with self.assertRaisesRegex(RecoveryBlocked,"SHA"):
            runner.source_proof(proof)

    def test_no_unauthorized_or_multi_video(self):
        for invalid in [
            {"verified":False,"verification":"R2_HEAD_AND_BYTE_LENGTH","files":[]},
            {"verified":True,"verification":"NOT_PROVEN","files":[]},
            {**self.proof(),"files":self.proof()["files"]*2},
        ]:
            with self.assertRaises(RecoveryBlocked):
                runner.source_proof(invalid)

    def test_dry_run_no_post_and_exact_bytes(self):
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,"w") as z:
            z.writestr(KEY,VIDEO)
            z.writestr("POST_FACEBOOK.txt","Un testo autentico.")
        class FakeCtx:
            def __init__(self,zipdata):self.zipdata=zipdata
            def __enter__(self):self.arch=zipfile.ZipFile(io.BytesIO(self.zipdata));return self.arch
            def __exit__(self,*a):self.arch.close()
        call=[]
        def fake_auth(_session,method,route,params=None,data=None):
            call.append((method,route))
            if route=="/artifact-proof":return self.proof()
            if route=="/production-file-status":return {"exists":False}
            raise AssertionError("No upload in dry-run mode")
        with patch.object(runner,"authenticated",fake_auth),patch.object(runner,"download_zip",
              lambda *_:iter([zipfile.ZipFile(io.BytesIO(buf.getvalue()))])):
            res=runner.restore_one(object(),{"id":12740000111,"size_in_bytes":len(buf.getvalue())},
                                    {KEY},apply=False)
        self.assertEqual(res["transferred"],0)
        self.assertEqual(res["result"],"NO_CHANGE_OR_DRY_RUN")
        self.assertNotIn(("POST","/production-file"),call)

    def test_hidden_key_not_eligible_even_if_marker_exists(self):
        with patch.object(runner,"authenticated",lambda *_:self.proof()):
            with self.assertRaisesRegex(RecoveryBlocked,"public catalog"):
                runner.restore_one(object(),{"id":12740000111},{},apply=False)


if __name__=="__main__":
    unittest.main()
