import unittest
from version_identity import inspect


def fixture():
    return {'schema': 'artvision-master-registry-v1', 'works': [{'id': 'a', 'excluded': False,
        'variants': {'cinema_standard': {'state': 'render_documentato', 'site_candidates': ['final.mp4'],
        'evidence': [{'classification': 'render_documentato', 'sha256': 'a'*64, 'source': 'queue/a.json',
                      'status_claim': 'RENDERED_TECH_QA_ART_REVIEW_PENDING'}]}}}]}


class TestIdentity(unittest.TestCase):
    def test_documented_is_not_master(self):
        r = inspect(fixture(), 'a', 'cinema_standard')
        self.assertEqual(r['reason'], 'DOCUMENTED_HASH_NOT_MASTER_PROOF')
        self.assertFalse(r['master_selected'])
        self.assertFalse(r['bytes_verified'])
        self.assertFalse(r['publication_authorized'])

    def test_multiple(self):
        d = fixture(); e = d['works'][0]['variants']['cinema_standard']['evidence']
        e.append(dict(e[0], sha256='b'*64))
        self.assertEqual(inspect(d, 'a', 'cinema_standard')['reason'], 'MULTIPLE_DOCUMENTED_HASHES')

    def test_repeated_same_hash(self):
        d = fixture(); e = d['works'][0]['variants']['cinema_standard']['evidence']; e.append(dict(e[0]))
        self.assertEqual(inspect(d, 'a', 'cinema_standard')['reason'], 'DOCUMENTED_HASH_NOT_MASTER_PROOF')

    def test_rejected_not_candidate(self):
        d = fixture(); d['works'][0]['variants']['cinema_standard']['evidence'][0]['classification'] = 'render_respinto'
        self.assertEqual(inspect(d, 'a', 'cinema_standard')['candidates'], [])

    def test_site_name_not_master(self):
        d = fixture(); d['works'][0]['variants']['cinema_standard']['evidence'] = []
        r = inspect(d, 'a', 'cinema_standard')
        self.assertEqual(r['site_hints'], ['final.mp4']); self.assertFalse(r['master_selected'])

    def test_excluded(self):
        d = fixture(); d['works'][0]['excluded'] = True
        self.assertEqual(inspect(d, 'a', 'cinema_standard')['reason'], 'WORK_EXCLUDED_OR_UNKNOWN')

    def test_unknown_id(self):
        self.assertEqual(inspect(fixture(), 'b', 'cinema_standard')['reason'], 'MISSING_OR_AMBIGUOUS_WORK')

    def test_duplicate_id(self):
        d = fixture(); d['works'] *= 2
        self.assertEqual(inspect(d, 'a', 'cinema_standard')['reason'], 'MISSING_OR_AMBIGUOUS_WORK')

    def test_no_implicit_variant(self):
        with self.assertRaises(ValueError):
            inspect(fixture(), 'a', 'cinema_impact')

    def test_bad_evidence(self):
        d = fixture(); d['works'][0]['variants']['cinema_standard']['evidence'] = {}
        with self.assertRaises(ValueError):
            inspect(d, 'a', 'cinema_standard')


if __name__ == '__main__':
    unittest.main()
