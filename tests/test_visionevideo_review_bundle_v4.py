import hashlib
import tempfile
import unittest
from pathlib import Path
from visionevideo_review_bundle_v4 import review
from context_journal_v1 import GENESIS, SCHEMA, append


class TestReviewBundle(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        b = b'rules'
        (self.root / 'rules.md').write_bytes(b)
        self.index = {'schema': 'visionevideo-policy-index-v4-pilot', 'status': 'shadow_only',
                      'flags': dict.fromkeys(('rules_changed', 'production_integrated', 'publication_authorized'), False),
                      'source_blobs': {'rules.md': hashlib.sha1(b'blob 5\0' + b).hexdigest()},
                      'resolutions': []}
        self.cache = {'schema': 'artvision-benchmark-cache-v1', 'snapshot_date': '2026-11-27', 'source': {},
                      'policy': dict.fromkeys(('automatic_requests', 'automatic_rule_promotion', 'publication_authority', 'rights_override'), False),
                      'observations': [{'id': 'hint', 'type': 'descriptive', 'formats': ['cinema_standard'],
                                        'finding': 'Observed', 'hypothesis': 'Test only', 'limits': ['No causal proof'], 'runs': ['1']}]}
        self.journal = append({'schema': SCHEMA, 'events': []}, expected_head=GENESIS, action='propose',
                              payload=dict(id='local', kind='local_correction', scope='video', state='pending',
                                           observation='Too slow here', source='test', recorded_on='2026-11-29',
                                           format='cinema_standard', video_id='a', version='v1', check_id=None,
                                           evidence=None, approval_ref=None, scope_explicit=False))
        self.head = self.journal['events'][-1]['hash']
        self.registry = {'schema': 'artvision-master-registry-v1', 'works': [{'id': 'a', 'excluded': False,
                         'variants': {'cinema_standard': {'evidence': [{'classification': 'render_documentato',
                                      'sha256': 'a'*64, 'source': 'queue/a.json'}]}}}]}
        self.target = dict(work_id='a', variant='cinema_standard', version='v1', sha256='a'*64)
        self.issues = [dict(target=dict(self.target), kind='audio_metric_alert', evidence_ref='report', evidence_state='documented')]

    def run_review(self, **changes):
        args = dict(expected_head=self.head, target=self.target, stage='published', rights_state='cleared', issues=self.issues)
        args.update(changes)
        return review(self.index, self.cache, self.journal, self.registry, self.root, **args)

    def test_integration(self):
        r = self.run_review()
        self.assertEqual(r['status'], 'ADVISORY_ONLY')
        self.assertEqual(r['context']['memory']['pending_review'], ['local'])
        self.assertEqual(len(r['context']['benchmark']['hints']), 1)
        self.assertEqual(r['repair_proposal']['tasks'][0]['action'], 'REVIEW_ONLY_NO_REMAKE')
        self.assertTrue(r['preserve_original'])

    def test_no_authority(self):
        r = self.run_review()
        for k in ('publication_authorized', 'production_authorized', 'master_selected', 'qa_executed',
                  'repair_executed', 'rules_changed', 'bytes_verified', 'version_hash_binding_verified',
                  'memory_sha_bound', 'evidence_authenticated'):
            self.assertIs(r[k], False)

    def test_wrong_hash(self):
        r = self.run_review(target=dict(self.target, sha256='b'*64), issues=[])
        self.assertIn('CANDIDATE_HASH_NOT_DOCUMENTED', r['blockers'])
        self.assertIsNone(r['repair_proposal'])

    def test_wrong_issue_version(self):
        self.issues[0]['target']['version'] = 'v2'
        with self.assertRaises(ValueError):
            self.run_review()

    def test_wrong_issue_hash(self):
        self.issues[0]['target']['sha256'] = 'b'*64
        with self.assertRaises(ValueError):
            self.run_review()

    def test_stale_rules(self):
        (self.root / 'rules.md').write_text('changed')
        r = self.run_review()
        self.assertIn('POLICY_SOURCE_REVIEW_REQUIRED', r['blockers'])
        self.assertIsNone(r['repair_proposal'])

    def test_journal_anchor(self):
        with self.assertRaises(ValueError):
            self.run_review(expected_head=GENESIS)

    def test_missing_anchor(self):
        with self.assertRaises(ValueError):
            self.run_review(expected_head=None)

    def test_rights_hold(self):
        r = self.run_review(rights_state='quarantine')
        self.assertTrue(r['repair_proposal']['new_export_hold'])

    def test_other_version_memory(self):
        r = self.run_review(target=dict(self.target, version='v2'), issues=[])
        self.assertEqual(r['context']['memory']['pending_review'], [])

    def test_ambiguity_not_master(self):
        self.registry['works'][0]['variants']['cinema_standard']['evidence'].append(
            {'classification': 'render_documentato', 'sha256': 'b'*64})
        r = self.run_review()
        self.assertEqual(r['identity']['reason'], 'MULTIPLE_DOCUMENTED_HASHES')
        self.assertFalse(r['master_selected'])


if __name__ == '__main__':
    unittest.main()
