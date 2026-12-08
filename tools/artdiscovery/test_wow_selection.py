import unittest
from wow_selection import evaluate, WEIGHTS

class WowSelectionTests(unittest.TestCase):
    def test_strong_signals_select(self):
        r=evaluate(8.0,dict.fromkeys(WEIGHTS,5.0),(1600,1200))
        self.assertEqual(r["decision"],"AI_TOP_CANDIDATE")
        self.assertFalse(r["owner_approved"])
        self.assertFalse(r["publication_authorized"])
    def test_weak_signals_never_promote_high_aesthetic(self):
        self.assertEqual(evaluate(9.0,dict.fromkeys(WEIGHTS,-3.0),(1600,1200))["decision"],"REVIEW_MODEL_DISAGREEMENT")
    def test_weak_signals_and_modest_aesthetic_exclude(self):
        self.assertEqual(evaluate(6.5,dict.fromkeys(WEIGHTS,-3.0),(1600,1200))["decision"],"EXCLUDE_FROM_TOP")
    def test_missing_signals_not_approved(self):
        self.assertEqual(evaluate(8.0,{},(1600,1200))["decision"],"REVIEW_UNSCORED")
    def test_small_image_not_top(self):
        self.assertNotEqual(evaluate(9.0,dict.fromkeys(WEIGHTS,5.0),(400,500))["decision"],"AI_TOP_CANDIDATE")
    def test_no_forced_quota(self):
        self.assertTrue(all(evaluate(5.5,dict.fromkeys(WEIGHTS,0.0),(1600,1200))["decision"]=="EXCLUDE_FROM_TOP" for _ in range(10)))
