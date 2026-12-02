"""CAS regression tests; never call Vidu or remote GitHub."""
import base64
import json
import pathlib
import sys
import subprocess
import unittest
import tempfile
from unittest import mock
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"src"))
import vidu_project_gateway_v1 as g

RID="vidu-cas-test-20261202"
BASE={"status":"reserved_before_paid_post","paid_post_count":0,"source_sha256":"a"*64,"max_credits":16}
ACCEPTED={**BASE,"status":"accepted","paid_post_count":1,"task_id":"1025488040677621760","provider_reported_credits":16}
COLLECTED={**ACCEPTED,"status":"video_collected","original_sha256":"b"*64}

class CasChecks(unittest.TestCase):
    def test_accept_and_preserve_unknown_fields(self):
        self.assertEqual(g.ledger_merge({**BASE,"other_receipt":True},ACCEPTED),{**ACCEPTED,"other_receipt":True})
    def test_stale_status_never_downgrades(self):
        self.assertEqual(g.ledger_merge(COLLECTED,ACCEPTED),COLLECTED)
        self.assertEqual(g.ledger_merge(ACCEPTED,BASE),ACCEPTED)
    def test_current_artmotion_bank_two_stage_collection(self):
        raw={**COLLECTED,"technical_decode":"PASS","artistic_qa":"PENDING"}
        preview={**raw,"artistic_qa":"PENDING_MANUAL_OR_VISION_REVIEW",
                 "preview_sha256":"d"*64,"first_frame_mae":4.3,"artifact_name":"ARTMOTION_BANK_123"}
        self.assertEqual(g.ledger_merge(raw,preview),preview)
        self.assertEqual(g.ledger_merge(preview,raw),preview)
    def test_unapproved_qa_change_holds(self):
        raw={**COLLECTED,"artistic_qa":"PENDING"}
        with self.assertRaisesRegex(g.GateError,"artistic_qa"):
            g.ledger_merge(raw,{**raw,"artistic_qa":"APPROVED"})
    def test_owner_approval_not_overwritten(self):
        approved={**COLLECTED,"artistic_qa":"OWNER_APPROVED"}
        with self.assertRaisesRegex(g.GateError,"artistic_qa"):
            g.ledger_merge(approved,{**COLLECTED,"artistic_qa":"PENDING"})
    def test_submission_receipt_survives_ledger_failure(self):
        for ambiguous in (False, True):
            with self.subTest(ambiguous=ambiguous), tempfile.TemporaryDirectory() as temp:
                root=pathlib.Path(temp)
                source=root/"source.jpg"
                source.write_bytes(b"mock source")
                data={"request_id":RID,"clip":{"model":"viduq2-pro-fast","seconds":5,
                       "prompt":"mock prompt must not be stored in receipt","color_reveal_first_second":False},
                      "spend":{"approved_max_credits":16,"approved_plan_code":"MOCKCODE",
                               "authorization_phrase":"AUTORIZZO_16_CREDITI_VIDU",
                               "user_approved_this_exact_scene":True}}
                response=TimeoutError("mock ambiguous provider") if ambiguous else None
                with mock.patch.object(g,"quote",return_value=16), mock.patch.object(g,"fingerprint",return_value="MOCKCODE"), mock.patch.object(g,"source_image",return_value=source), mock.patch.object(g,"credit_rows",return_value=[{"remaining":100}]), mock.patch.object(g,"ledger_create"), mock.patch.object(g,"provider",return_value={"task_id":ACCEPTED["task_id"],"credits":16,"url":"private-provider-url"},side_effect=response) as provider, mock.patch.object(g,"ledger_update",side_effect=g.GateError("HTTP 409")) as update:
                    with self.assertRaisesRegex(g.GateError,"409"):
                        g.generate(data,root)
                    provider.assert_called_once()
                    update.assert_called_once()
                receipt=json.loads((root/"SUBMISSION_RECEIPT.json").read_text())
                self.assertEqual(receipt["paid_post_count"],1)
                self.assertIs(receipt["no_paid_retry"],True)
                if ambiguous:
                    self.assertEqual(receipt["status"],"submission_unknown_NO_PAID_RETRY")
                    self.assertNotIn("task_id",receipt)
                else:
                    self.assertEqual(receipt["task_id"],ACCEPTED["task_id"])
                self.assertNotIn("prompt",receipt)
                self.assertNotIn("url",receipt)
                self.assertNotIn("balance_before",receipt)
    def test_conflicting_task(self):
        with self.assertRaisesRegex(g.GateError,"task_id"):
            g.ledger_merge(ACCEPTED,{**ACCEPTED,"task_id":"1025488040677621761"})
    def test_conflicting_source(self):
        with self.assertRaisesRegex(g.GateError,"source_sha256"):
            g.ledger_merge(BASE,{**ACCEPTED,"source_sha256":"c"*64})
    def test_terminal_conflict(self):
        with self.assertRaisesRegex(g.GateError,"TERMINAL_CONFLICT"):
            g.ledger_merge(COLLECTED,{**ACCEPTED,"status":"failed"})
    def test_invalid_paid_count(self):
        with self.assertRaisesRegex(g.GateError,"COUNT_INVALID"):
            g.ledger_merge(BASE,{**ACCEPTED,"paid_post_count":2})
    def test_missing_task(self):
        with self.assertRaisesRegex(g.GateError,"TASK_ID_REQUIRED"):
            g.ledger_merge(BASE,{**ACCEPTED,"task_id":""})
    def test_409_retry_fresh_sha_preserves_fields(self):
        with mock.patch.object(g,"ledger_read",side_effect=[(BASE,"sha1"),({**BASE,"receipt":"new"},"sha2")]), mock.patch.object(g,"cmd",side_effect=[g.GateError("HTTP 409 Conflict"),""]) as cmd, mock.patch.object(g,"provider") as provider:
            g.ledger_update(RID,ACCEPTED)
            self.assertEqual(cmd.call_count,2)
            args=cmd.call_args.args[0]
            self.assertIn("sha=sha2",args)
            body=json.loads(base64.b64decode(next(x[8:] for x in args if x.startswith("content="))))
            self.assertEqual(body["receipt"],"new")
            self.assertEqual(body["task_id"],ACCEPTED["task_id"])
            provider.assert_not_called()
    def test_timeout_readback_no_second_write(self):
        with mock.patch.object(g,"ledger_read",side_effect=[(BASE,"sha1"),(ACCEPTED,"sha2")]), mock.patch.object(g,"cmd",side_effect=subprocess.TimeoutExpired("gh",65)) as cmd, mock.patch.object(g,"provider") as provider:
            g.ledger_update(RID,ACCEPTED)
            cmd.assert_called_once()
            provider.assert_not_called()
    def test_conflict_after_first_attempt_holds(self):
        with mock.patch.object(g,"ledger_read",side_effect=[(BASE,"sha1"),({**ACCEPTED,"task_id":"1025488040677621761"},"sha2")]), mock.patch.object(g,"cmd",side_effect=g.GateError("HTTP 409")) as cmd:
            with self.assertRaisesRegex(g.GateError,"task_id"):
                g.ledger_update(RID,ACCEPTED)
            cmd.assert_called_once()
    def test_bounded_exhaustion(self):
        with mock.patch.object(g,"ledger_read",return_value=(BASE,"sha")), mock.patch.object(g,"cmd",side_effect=g.GateError("HTTP 409")) as cmd, mock.patch.object(g,"provider") as provider:
            with self.assertRaisesRegex(g.GateError,"CAS_EXHAUSTED"):
                g.ledger_update(RID,ACCEPTED)
            self.assertEqual(cmd.call_count,3)
            provider.assert_not_called()
    def test_403_not_retried(self):
        with mock.patch.object(g,"ledger_read",return_value=(BASE,"sha")), mock.patch.object(g,"cmd",side_effect=g.GateError("HTTP 403")) as cmd:
            with self.assertRaisesRegex(g.GateError,"403"):
                g.ledger_update(RID,ACCEPTED)
            cmd.assert_called_once()

if __name__=="__main__":
    unittest.main()
