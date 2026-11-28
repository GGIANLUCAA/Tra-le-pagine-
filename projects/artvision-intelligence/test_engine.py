import unittest, tempfile, json
from pathlib import Path
import engine as e
class Test(unittest.TestCase):
 def test_score_bounds(self):
  x={g:{k:{'points':m,'reason':'test fixture only'} for k,m in lim.items()} for g,lim in e.P['scores'].items()}
  self.assertEqual(e.scores(x),{'art':100,'social':100})
  x['art']['direction']['points']=21
  with self.assertRaises(ValueError):e.scores(x)
 def test_template_holds(self):
  with self.assertRaises(ValueError):e.preflight(e.ROOT/'job.example.json')
 def test_policy_no_side_effects(self):
  self.assertFalse(e.P['publish']);self.assertFalse(e.P['paid_calls']);self.assertFalse(e.P['legacy_fallback'])
if __name__=='__main__':unittest.main()
