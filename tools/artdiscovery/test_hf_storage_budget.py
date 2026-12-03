import unittest
from datetime import datetime, timezone, timedelta
from hf_storage_budget import BUCKET, GB, REQUIRED, plan

class HFBudgetTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 3, 20, tzinfo=timezone.utc)
        self.s = dict.fromkeys(REQUIRED, True)
        self.s.update(bucket=BUCKET, observed_at=self.now.isoformat(),
                      account_bytes=0, free_quota_bytes=100*GB)
    def test_normal(self):
        result = plan(self.s, 20_000_000, self.now)
        self.assertEqual(result['status'], 'OK')
        self.assertFalse(result['upload_authorized'])
    def test_missing_each_gate(self):
        for key in REQUIRED:
            s = dict(self.s); del s[key]
            self.assertEqual(plan(s, 1, self.now)['status'], 'HOLD')
    def test_thresholds(self):
        for size, status in [(79, 'OK'), (80, 'WARN'), (94, 'WARN'), (95, 'HOLD')]:
            self.assertEqual(plan(dict(self.s, account_bytes=size*GB), 0, self.now)['status'], status)
    def test_lower_quota(self):
        self.assertEqual(plan(dict(self.s, free_quota_bytes=GB), GB, self.now)['status'], 'HOLD')
    def test_wrong_bucket(self):
        self.assertEqual(plan(dict(self.s, bucket=BUCKET.lower()), 1, self.now)['status'], 'HOLD')
    def test_stale_and_future(self):
        for stamp in [self.now-timedelta(hours=2), self.now+timedelta(seconds=1)]:
            self.assertEqual(plan(dict(self.s, observed_at=stamp.isoformat()), 1, self.now)['status'], 'HOLD')
    def test_invalid_capacity(self):
        for value in [None, -1, True, '0']:
            self.assertEqual(plan(dict(self.s, account_bytes=value), 1, self.now)['status'], 'HOLD')
    def test_invalid_pending(self):
        with self.assertRaises(ValueError):
            plan(self.s, -1, self.now)

if __name__ == '__main__':
    unittest.main()
