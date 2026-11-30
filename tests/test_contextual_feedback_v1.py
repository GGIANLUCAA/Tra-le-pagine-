import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from contextual_feedback_v1 import evaluate, validate

def record(**changes):
    base = dict(id="r1", kind="local_correction", scope="video", state="accepted",
                observation="Questo video è troppo lento", source="feedback owner",
                recorded_on="2026-11-29", format="cinema_standard",
                video_id="a", version="v1", check_id=None, evidence=None,
                approval_ref=None, scope_explicit=False)
    return dict(base, **changes)

def run(r, **changes):
    return evaluate([r], **dict(dict(format="cinema_standard", video_id="a", version="v1"), **changes))

class TestContextMemory(unittest.TestCase):
    def test_exact_target(self):
        self.assertEqual(run(record())["local_feedback"], ["r1"])
    def test_other_video(self):
        self.assertEqual(run(record(), video_id="b")["local_feedback"], [])
    def test_other_version(self):
        self.assertEqual(run(record(), version="v2")["local_feedback"], [])
    def test_other_format(self):
        self.assertEqual(run(record(), format="critico_standard")["local_feedback"], [])
    def test_local_never_global(self):
        with self.assertRaises(ValueError):
            validate(record(scope="project", format=None, video_id=None, version=None))
    def test_broad_preference_not_approved(self):
        with self.assertRaises(ValueError):
            validate(record(kind="artistic_preference", scope="format", video_id=None, version=None))
    def test_approved_preference_advisory_only(self):
        r=record(kind="artistic_preference", scope="format", video_id=None, version=None,
                 scope_explicit=True, approval_ref="owner-decision")
        result=run(r)
        self.assertEqual(result["advisory"], ["r1"])
        self.assertFalse(result["rules_changed"])
        self.assertEqual(run(r, format="critico_standard")["advisory"], [])
    def test_pending_benchmark(self):
        r=record(kind="benchmark_hypothesis", scope="project", format=None, video_id=None,
                 version=None, state="pending")
        self.assertEqual(run(r)["pending_review"], ["r1"])
        self.assertFalse(run(r)["publication_authorized"])
    def test_subjective_not_technical(self):
        with self.assertRaises(ValueError):
            validate(record(kind="technical_defect", check_id="too_slow", evidence="opinion"))
    def test_technical_requires_evidence(self):
        with self.assertRaises(ValueError):
            validate(record(kind="technical_defect", check_id="decode_failed"))
    def test_technical_reference_not_qa(self):
        r=record(kind="technical_defect", check_id="audio_missing_when_required", evidence="report")
        result=run(r)
        self.assertEqual(result["qa_check_refs"][0]["check"], "audio_missing_when_required")
        self.assertFalse(result["qa_executed"])
    def test_directive_explicit(self):
        with self.assertRaises(ValueError):
            validate(record(kind="owner_directive"))
    def test_approved_directive_only_reference(self):
        r=record(kind="owner_directive", scope="project", format=None, video_id=None,
                 version=None, scope_explicit=True, approval_ref="owner-decision")
        result=run(r)
        self.assertEqual(result["directive_refs"], ["r1"])
        self.assertFalse(result["approval_evidence_verified"])
        self.assertFalse(result["rules_changed"])
    def test_superseded_ignored(self):
        self.assertEqual(run(record(state="superseded"))["local_feedback"], [])
    def test_duplicate_rejected(self):
        with self.assertRaises(ValueError):
            evaluate([record(),record()], format="cinema_standard", video_id="a", version="v1")

if __name__ == "__main__":
    unittest.main()
