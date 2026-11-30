import unittest
from repair_triage_v1 import triage


def run(kind=None, stage='published', rights='cleared', evidence='documented'):
    issues=[] if kind is None else [dict(kind=kind,evidence_ref='test report',evidence_state=evidence)]
    return triage(stage=stage, issues=issues, rights_state=rights)


class TestTriage(unittest.TestCase):
    def test_published_audio_alert(self):
        self.assertEqual(run('audio_metric_alert')['tasks'][0]['action'],'REVIEW_ONLY_NO_REMAKE')
    def test_published_quarantine(self):
        r=run(rights='quarantine'); self.assertTrue(r['new_export_hold']); self.assertTrue(r['preserve_original'])
    def test_missing_audio(self):
        self.assertEqual(run('missing_audio',stage='trial')['tasks'][0]['action'],'PROPOSE_TARGETED_REPAIR')
    def test_approved_audio(self):
        self.assertEqual(run('missing_audio',stage='approved_master')['tasks'][0]['action'],'URGENT_TARGETED_REVIEW')
    def test_unverified(self):
        r=run('missing_audio',evidence='unverified'); self.assertTrue(r['new_export_hold']); self.assertEqual(r['tasks'][0]['action'],'VERIFY_BEFORE_REPAIR')
    def test_caption(self):
        self.assertEqual(run('caption_missing')['tasks'][0]['action'],'PROPOSE_METADATA_ONLY')
    def test_credits(self):
        self.assertTrue(run('required_credit_missing')['new_export_hold'])
    def test_low_views(self):
        self.assertEqual(run('low_views')['tasks'][0]['action'],'REVIEW_ONLY_NO_REMAKE')
    def test_artistic_feedback(self):
        self.assertFalse(run('artistic_feedback')['rules_changed'])
    def test_scheduled_rights(self):
        self.assertTrue(run(stage='scheduled',rights='unknown')['scheduled_review_required'])
    def test_unverified_quarantine(self):
        self.assertTrue(run("quarantine",evidence="unverified")["new_export_hold"])
    def test_violation(self):
        self.assertEqual(run(rights='violation')['tasks'][0]['action'],'URGENT_RIGHTS_REVIEW')
    def test_no_authority(self):
        for k in ('publication_authorized','repair_executed','evidence_authenticated','rules_changed'):
            self.assertIs(run()[k],False)
    def test_invalid_issue(self):
        with self.assertRaises(ValueError): run('too_slow_global')
    def test_invalid_archive(self):
        with self.assertRaises(ValueError): triage(stage='trial',issues={},rights_state='cleared')


if __name__ == '__main__': unittest.main()
