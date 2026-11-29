import copy
import json
import unittest
from context_journal_v1 import append, replay, GENESIS, SCHEMA
from contextual_feedback_v1 import evaluate


def empty():
    return {'schema': SCHEMA, 'events': []}


def record(**changes):
    return dict(dict(id='r1', kind='local_correction', scope='video', state='pending',
                     observation='Too slow here', source='synthetic test', recorded_on='2026-11-29',
                     format='cinema_standard', video_id='a', version='v1', check_id=None,
                     evidence=None, approval_ref=None, scope_explicit=False), **changes)


def propose(j=None, **changes):
    j = empty() if j is None else j
    return append(j, expected_head=replay(j)['head'], action='propose', payload=record(**changes))


class TestJournal(unittest.TestCase):
    def test_roundtrip(self):
        j = propose()
        r = replay(json.loads(json.dumps(j)), j['events'][-1]['hash'])
        self.assertEqual(r['records'], [record()])
        self.assertFalse(r['approval_authenticated'])

    def test_no_mutation(self):
        j = empty(); before = copy.deepcopy(j)
        propose(j)
        self.assertEqual(j, before)

    def test_stale_head(self):
        with self.assertRaises(ValueError):
            append(propose(), expected_head=GENESIS, action='propose', payload=record(id='r2'))

    def test_tampering(self):
        j = propose(); j['events'][0]['payload']['observation'] = 'changed'
        with self.assertRaises(ValueError):
            replay(j)

    def test_truncation_with_anchor(self):
        j = propose(); head = replay(j)['head']
        with self.assertRaises(ValueError):
            replay(empty(), head)

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            propose(propose())

    def test_accepted_injection(self):
        with self.assertRaises(ValueError):
            propose(state='accepted')

    def test_fake_approval(self):
        with self.assertRaises(ValueError):
            propose(approval_ref='fake')

    def test_scope_leak(self):
        with self.assertRaises(ValueError):
            propose(scope='project', format=None, video_id=None, version=None)

    def test_retire_keeps_history(self):
        j = propose()
        r = append(j, expected_head=replay(j)['head'], action='retire',
                   payload=dict(id='r1', state='rejected', reason='wrong scope', source='test'))
        self.assertEqual(len(r['events']), 2)
        self.assertEqual(r['events'][0], j['events'][0])
        self.assertEqual(replay(r)['records'][0]['state'], 'rejected')

    def test_no_promotion(self):
        j = propose()
        with self.assertRaises(ValueError):
            append(j, expected_head=replay(j)['head'], action='approve', payload={'id': 'r1'})

    def test_context_isolation(self):
        r = replay(propose())['records']
        self.assertEqual(evaluate(r, format='cinema_standard', video_id='a', version='v1')['pending_review'], ['r1'])
        self.assertEqual(evaluate(r, format='cinema_standard', video_id='b', version='v1')['pending_review'], [])

    def test_malformed_events(self):
        with self.assertRaises(ValueError):
            replay({'schema': SCHEMA, 'events': {}})


if __name__ == '__main__':
    unittest.main()
