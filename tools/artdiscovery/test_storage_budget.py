import unittest
from datetime import datetime, timezone, timedelta
from storage_budget import plan, GB

class BudgetTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,3,17,tzinfo=timezone.utc)
        self.s={"observed_at":self.now.isoformat(),"inventory_complete":True,
                "account_bytes":20_877_497_843,"artdiscovery_bytes":0}
    def test_pilot(self):
        p=plan(self.s,20_000_000,self.now)
        self.assertEqual(p["status"],"OK")
        self.assertEqual(p["projected_account_bytes"],20_897_497_843)
        self.assertFalse(p["billing_verified"])
    def test_pilot_cap(self):
        self.assertEqual(plan(self.s,GB+1,self.now)["status"],"HOLD")
    def test_account_thresholds(self):
        for size,status in [(49,"WARN"),(79,"REVIEW"),(99,"HOLD")]:
            self.assertEqual(plan(dict(self.s,account_bytes=size*GB),GB,self.now)["status"],status)
    def test_stale(self):
        with self.assertRaises(ValueError):
            plan(self.s,1,self.now+timedelta(hours=2))
    def test_incomplete(self):
        with self.assertRaises(ValueError):
            plan(dict(self.s,inventory_complete=False),1,self.now)
    def test_negative(self):
        with self.assertRaises(ValueError):
            plan(self.s,-1,self.now)

if __name__=="__main__":
    unittest.main()
