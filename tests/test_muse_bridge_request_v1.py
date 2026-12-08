import json
import tempfile
import unittest
from pathlib import Path
from tools.muse_bridge_request_v1 import validate, load_request

def request(**changes):
    d=dict(request_id="muse-test-001",operation="bridge_ping",dry_run=True,
           approved_by_gianluca=False,approval_reference="",params={})
    d.update(changes)
    return json.dumps(d).encode()

class BridgeTests(unittest.TestCase):
    def test_allowed(self):
        for op in ("bridge_ping","meta_auth_check"):
            self.assertEqual(validate(request(operation=op)),("muse-test-001",op))
    def test_fail_closed(self):
        for changes in (dict(operation="publish"),dict(operation="shell"),dict(operation=[]),
                        dict(dry_run=False),dict(dry_run=1),dict(approved_by_gianluca=True),
                        dict(approval_reference="claimed"),dict(params={"cmd":"ls"}),
                        dict(request_id="../escape"),dict(request_id="x\ny"),dict(extra=1)):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                validate(request(**changes))
    def test_duplicate_keys(self):
        with self.assertRaises(ValueError):
            validate(request()[:-1]+b',"dry_run":false}')
    def test_bad_json(self):
        for raw in (b"[]",b"{}",b"{" , b" "*4097):
            with self.assertRaises(ValueError):
                validate(raw)
    def test_idempotence_and_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); q=root/"queue"; r=q/"muse_requests"; r.mkdir(parents=True)
            p=r/"current.json"; p.write_bytes(request())
            self.assertTrue(load_request(root)[2])
            receipts=q/"muse_receipts"; receipts.mkdir()
            (receipts/"muse-test-001.json").write_text("{}")
            self.assertFalse(load_request(root)[2])
            p.unlink(); p.symlink_to(receipts/"muse-test-001.json")
            with self.assertRaises(ValueError):
                load_request(root)

if __name__=="__main__":
    unittest.main()
