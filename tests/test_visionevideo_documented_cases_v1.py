import json
import unittest
from pathlib import Path
from contextual_feedback_v1 import evaluate

FIXTURE = Path(__file__).parent / 'fixtures' / 'visionevideo_documented_cases_v1.json'


class TestDocumentedCases(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(FIXTURE.read_text(encoding='utf-8'))

    def test_documented_scopes_and_successes(self):
        for c in self.data['cases']:
            with self.subTest(format=c['format'], video=c['video_id'], version=c['version']):
                report = evaluate(self.data['records'], **{k: c[k] for k in ('format', 'video_id', 'version')})
                self.assertEqual(report['local_feedback'], c['local'])
                self.assertEqual(report['success_refs'], c['success'])
                self.assertEqual(report['pending_review'], c['pending'])
                for key in ('rules_changed', 'publication_authorized', 'qa_executed', 'approval_evidence_verified'):
                    self.assertIs(report[key], False)

    def test_impact_not_silently_mapped(self):
        with self.assertRaises(ValueError):
            evaluate(self.data['records'], format='cinema_impact', video_id='cma:2022.140', version='V3')

    def test_local_preference_is_advisory(self):
        row = dict(self.data['records'][0], kind='artistic_preference')
        result = evaluate([row], format=row['format'], video_id=row['video_id'], version=row['version'])
        self.assertEqual(result['advisory'], [row['id']])
        self.assertEqual(result['local_feedback'], [])


if __name__ == '__main__':
    unittest.main()
