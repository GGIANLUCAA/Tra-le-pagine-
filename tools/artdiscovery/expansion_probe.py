"""Bounded candidate probes; independent failures never block other sources."""
import json
import time
from urllib.error import HTTPError
from expansion_candidates import CANDIDATES

def probe(sources=CANDIDATES, term="painting"):
    results={}
    for name,adapter in sources.items():
        try:
            a=list(adapter(term,1,3))
            time.sleep(1)
            b=list(adapter(term,2,3))
            rows=a+b
            unique=len({r["id"] for r in rows})
            valid=all(r.get("download_allowed") is False and r.get("rights_evidence") is None for r in rows)
            status="METADATA_VALIDATED" if len(a)==3 and len(b)==3 and unique==6 and valid else "INCOMPLETE"
            results[name]={"status":status,"records":len(rows),"unique":unique,"downloads":0}
        except HTTPError as e:
            results[name]={"status":"HOLD" if e.code in (403,429) else "ERROR","http":e.code,"downloads":0}
        except (ValueError,KeyError,TypeError,OSError) as e:
            results[name]={"status":"ERROR","error":type(e).__name__,"downloads":0}
    return results

if __name__=="__main__":
    result=probe()
    print("EXPANSION_PROBE",json.dumps(result,sort_keys=True))
    if not any(r["status"]=="METADATA_VALIDATED" for r in result.values()):
        raise SystemExit(2)
