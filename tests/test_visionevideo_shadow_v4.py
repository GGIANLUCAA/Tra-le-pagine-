import hashlib
import tempfile
import unittest
from pathlib import Path
from visionevideo_shadow_v4 import shadow


class TestShadow(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / 'rules.md').write_bytes(b'current rules')
        b = b'current rules'
        self.index = {'schema': 'visionevideo-policy-index-v4-pilot', 'status': 'shadow_only',
                      'flags': dict.fromkeys(('rules_changed', 'production_integrated', 'publication_authorized'), False),
                      'source_blobs': {'rules.md': hashlib.sha1(b'blob ' + str(len(b)).encode() + b'\0' + b).hexdigest()},
                      'resolutions': [{'id': 'P09', 'status': 'review_required'}]}
        self.cache = {'schema': 'artvision-benchmark-cache-v1', 'snapshot_date': '2026-11-27', 'source': {},
                      'policy': dict.fromkeys(('automatic_requests', 'automatic_rule_promotion', 'publication_authority', 'rights_override'), False),
                      'observations': [{'id': 'a', 'type': 'descriptive', 'formats': ['critico_standard'], 'finding': 'Observed', 'hypothesis': 'Test only', 'limits': ['No causal proof'], 'runs': ['1']}]}
        self.record = dict(id='r1', kind='local_correction', scope='video', state='accepted',
                           observation='Questo video è troppo lento', source='synthetic test', recorded_on='2026-11-29',
                           format='cinema_standard', video_id='a', version='v1', check_id=None, evidence=None,
                           approval_ref=None, scope_explicit=False)

    def run_shadow(self, **target):
        args = dict(format='cinema_standard', video_id='a', version='v1')
        args.update(target)
        return shadow(self.index, self.cache, [self.record], self.root, **args)

    def test_exact_target(self):
        r = self.run_shadow()
        self.assertEqual(r['status'], 'SHADOW_CONTEXT_ONLY')
        self.assertEqual(r['memory']['local_feedback'], ['r1'])
        self.assertEqual(r['policy_review_required'], ['P09'])

    def test_other_video(self):
        self.assertEqual(self.run_shadow(video_id='b')['memory']['local_feedback'], [])

    def test_other_version(self):
        self.assertEqual(self.run_shadow(version='v2')['memory']['local_feedback'], [])

    def test_other_format(self):
        r = self.run_shadow(format='critico_standard')
        self.assertEqual(r['memory']['local_feedback'], [])
        self.assertEqual(len(r['benchmark']['hints']), 1)

    def test_changed_source(self):
        (self.root / 'rules.md').write_text('new rules')
        r = self.run_shadow()
        self.assertEqual(r['status'], 'SOURCE_REVIEW_REQUIRED')
        self.assertEqual(r['changed_or_missing_sources'], ['rules.md'])

    def test_missing_source(self):
        (self.root / 'rules.md').unlink()
        self.assertEqual(self.run_shadow()['status'], 'SOURCE_REVIEW_REQUIRED')

    def test_outside_root(self):
        self.index['source_blobs']['../rules.md'] = 'x'
        self.assertIn('../rules.md', self.run_shadow()['changed_or_missing_sources'])

    def test_no_authority(self):
        r = self.run_shadow()
        for k in ('production_authorized', 'publication_authorized', 'rules_changed', 'qa_executed'):
            self.assertIs(r[k], False)
        self.assertIs(r['benchmark']['advisory_only'], True)

    def test_index_flag(self):
        self.index['flags']['production_integrated'] = True
        with self.assertRaises(ValueError):
            self.run_shadow()

    def test_cache_flag(self):
        self.cache['policy']['rights_override'] = True
        with self.assertRaises(ValueError):
            self.run_shadow()

    def test_global_local_correction_rejected(self):
        self.record.update(scope='project', format=None, video_id=None, version=None, scope_explicit=True, approval_ref='fake')
        with self.assertRaises(ValueError):
            self.run_shadow()

    def test_empty_object_is_not_valid_ledger(self):
        with self.assertRaises(ValueError):
            shadow(self.index, self.cache, {}, self.root, format='cinema_standard', video_id='a', version='v1')

    def test_empty_object_is_not_valid_observations(self):
        self.cache['observations'] = {}
        with self.assertRaises(ValueError):
            self.run_shadow()


if __name__ == '__main__':
    unittest.main()
