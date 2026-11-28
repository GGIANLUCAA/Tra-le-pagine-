"""Read-only local evaluation, no automatic strategy adoption or API calls."""
import argparse,json,math,statistics
from pathlib import Path
WINDOWS={24,72,168}
def finite(v):return type(v) in (int,float) and math.isfinite(v) and v>=0
def ratio(a,b):return a/b if finite(a) and finite(b) and b>0 else None
def summarize(rows):
 groups={};seen=set()
 for r in rows:
  if r['window_hours'] not in WINDOWS or r.get('platform')!='facebook':raise ValueError('unsupported platform/window')
  if r.get('format') not in ('cinema_standard','critico_standard'):raise ValueError('unsupported format')
  if not finite(r.get('duration')) or r['duration']<=0:raise ValueError('duration')
  if not isinstance(r.get('post_id'),str) or not r['post_id']:raise ValueError('post ID')
  key=(r['post_id'],r['window_hours'])
  if key in seen:raise ValueError('duplicate metric snapshot')
  seen.add(key)
  if r.get('owner_authorized') is not True:raise ValueError('unauthorized post excluded')
  if not isinstance(r.get('source'),str) or not r['source']:raise ValueError('source evidence missing')
  if not isinstance(r.get('experiment'),str) or not r['experiment']:raise ValueError('experiment missing')
  for k in ('reach','average_watch_seconds','shares','saves','followers','nonfollower_reach','retention_3s'):
   if r.get(k) is not None and not finite(r[k]):raise ValueError('invalid metric '+k)
  dur=r['duration'];band='10-44' if dur<45 else '45-74' if dur<75 else '75-119' if dur<120 else '120+'
  g=(r['format'],band,r['window_hours'],r['experiment'])
  groups.setdefault(g,[]).append({'watch_fraction':ratio(r.get('average_watch_seconds'),dur),'shares_per_reach':ratio(r.get('shares'),r.get('reach')),'follows_per_reach':ratio(r.get('followers'),r.get('reach')),'saves_per_reach':ratio(r.get('saves'),r.get('reach')),'nonfollower_fraction':ratio(r.get('nonfollower_reach'),r.get('reach')),'retention_3s':r.get('retention_3s')})
 out=[]
 for key,rs in groups.items():
  values={}
  for k in rs[0]:
   v=[r[k] for r in rs if r[k] is not None]
   values[k]={'n':len(v),'median':statistics.median(v) if v else None}
  out.append({'format':key[0],'duration_band':key[1],'window_hours':key[2],'experiment':key[3],'n_posts':len(rs),'metrics':values})
 return {'status':'DESCRIPTIVE_ONLY_NO_AUTO_ADOPTION','groups':out,'limits':'Compare matched cohorts, evidence quality and sample sizes. No causal inference or automatic policy changes.'}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('private_json');a=p.parse_args()
 print(json.dumps(summarize(json.loads(Path(a.private_json).read_text())),indent=2))
