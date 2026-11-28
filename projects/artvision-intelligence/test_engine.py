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
 def test_market_gate_real_readback(self):
  with tempfile.TemporaryDirectory() as td:
   base=Path(td);f=base/'reference.txt';f.write_text('fixture internal comparison, not approval')
   ev=e.load(e.ROOT/'market/evidence.json');data=e.load(e.ROOT/'market/readback.json')
   rows=sorted([x for x in data['av'] if x.get('url') and isinstance(x.get('views'),int)],key=lambda x:x['views'])
   baseline=rows[len(rows)//2]['views']
   selected=[(rows[-1],'strong'),(rows[0],'weak'),(rows[len(rows)//2],'typical')]
   j={'work_id':'real_gate_test','market_evidence':{'version':ev['version'],'sha256':e.sha(e.ROOT/'market/evidence.json'),'readback_sha256':e.sha(e.ROOT/'market/readback.json'),'applied_ids':['H04'],'transferable_technique':'fixture holds','nontransferable_limits':'fixture not causal','single_experiment':'fixture one change','internal_reference':'fixture only','internal_reference_evidence':{'file':str(f),'sha256':e.sha(f)}},'benchmarks':[{'url':r['url'],'metric':'views','value':r['views'],'duration_seconds':r['duration'],'page_baseline':baseline,'cohort':role,'age_or_unknown':'unknown age','technique_evidence':'fixture tests schema','match_limits':'not a real editorial match'} for r,role in selected]}
   e.market_gate(j,base)
   j['benchmarks'][0]['value']+=1
   with self.assertRaisesRegex(ValueError,'not supported by readback'):e.market_gate(j,base)
   j['benchmarks'][0]['value']-=1
   j['benchmarks'][1]['cohort']='typical'
   with self.assertRaisesRegex(ValueError,'strong and weak'):e.market_gate(j,base)
if __name__=='__main__':unittest.main()
