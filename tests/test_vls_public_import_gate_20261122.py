"""Offline regression tests for the public R2 importer fail-closed gate.

Run: python3 -m unittest tests/test_vls_public_import_gate_20261122.py -v
No network, R2 writes, or video re-encoding.
"""
import ast
import hashlib
import io
import json
import pathlib
import re
import textwrap
import unittest
import zipfile

WORKFLOW = pathlib.Path(__file__).resolve().parents[1] / ".github/workflows/video-library-r2-import.yml"
REVIEW_FIELDS = ("opening", "visual", "cover", "music", "rights", "full_watch", "replicability")


class SiteImportGateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = WORKFLOW.read_text(encoding="utf-8")
        # Extract the actual embedded Python: never test a copy of the gate.
        match = re.search(r"(?m)^\s*python3 - <<'PY'\s*\n(?P<body>[\s\S]*?)^\s*PY\s*$", source)
        assert match, "GitHub importer inline Python not found"
        body = textwrap.dedent(match.group("body"))
        tree = ast.parse(body, filename=str(WORKFLOW))
        names = {"contract_manifests", "publication_gate", "explicit_archive_block_reason"}
        funcs = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
        assert {n.name for n in funcs} == names, "Expected production gate functions missing"
        ns = {"hashlib": hashlib, "io": io, "zipfile": zipfile, "pathlib": pathlib, "json": json}
        exec(compile(ast.Module(body=funcs, type_ignores=[]), str(WORKFLOW), "exec"), ns)
        cls.publication_gate = staticmethod(ns["publication_gate"])
        cls.explicit_block = staticmethod(ns["explicit_archive_block_reason"])
        cls.source = source

    @staticmethod
    def archive(contract=None, extra=None):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("OWNER_FINAL.mp4", b"FINAL_MP4_SAMPLE_FOR_GATING_ONLY")
            if contract is not None:
                z.writestr("ARTVISION_CONTRACT_V25.json", json.dumps(contract))
            for name, content in (extra or {}).items():
                z.writestr(name, content)
        buf.seek(0)
        return zipfile.ZipFile(buf)

    @staticmethod
    def contract():
        return {
            "schema": "artvision-release-contract-v25",
            "review_video_sha256": hashlib.sha256(b"FINAL_MP4_SAMPLE_FOR_GATING_ONLY").hexdigest(),
            "reviews": {name: {"passed": True} for name in REVIEW_FIELDS},
            # No owner_approved field: owner accepts editorially by default after QA.
        }

    def test_recent_files_have_no_direct_publication_bypass(self):
        self.assertNotIn("DIRECT SITE IMPORT (ART REVIEW NOT REQUIRED)", self.source)
        self.assertIn("allowed,reason=publication_gate(z,videos)", self.source)
        self.assertIn("state':'private_review'", self.source)
        self.assertIn("SITE_QA_RIGHTS_CLEARED_IMPORT", self.source)

    def test_missing_contract_stays_private(self):
        with self.archive() as z:
            allowed, reason = self.publication_gate(z, ["OWNER_FINAL.mp4"])
        self.assertFalse(allowed)
        self.assertIn("missing", reason)

    def test_exact_sha_complete_qa_pass_without_per_video_owner_approval(self):
        with self.archive(self.contract()) as z:
            allowed, reason = self.publication_gate(z, ["OWNER_FINAL.mp4"])
        self.assertTrue(allowed, reason)

    def test_rights_qa_pending_stays_private(self):
        contract = self.contract()
        contract["reviews"]["rights"]["passed"] = False
        with self.archive(contract) as z:
            allowed, _ = self.publication_gate(z, ["OWNER_FINAL.mp4"])
        self.assertFalse(allowed)

    def test_sha_mismatch_stays_private(self):
        contract = self.contract()
        contract["review_video_sha256"] = "0" * 64
        with self.archive(contract) as z:
            allowed, _ = self.publication_gate(z, ["OWNER_FINAL.mp4"])
        self.assertFalse(allowed)

    def test_explicit_no_publication_stays_private(self):
        with self.archive(self.contract(), {
            "SOURCES_RIGHTS.json": json.dumps({"publication_authorized": False})
        }) as z:
            self.assertIsNotNone(self.explicit_block(z, "OWNER_FILM"))


if __name__ == "__main__":
    unittest.main()
