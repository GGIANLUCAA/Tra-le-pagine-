"""One bounded public-only pilot. Never invoke setup/login/browser or copy credentials."""
import concurrent.futures
import json
import os
import subprocess
import sys
import time
from pathlib import Path
cli,out=sys.argv[1:]
# Explicit minimal environment; no secrets, tokens, cookies, or provider keys.
env={k:os.environ[k] for k in ("PATH","HOME","LANG","LC_ALL","SSL_CERT_FILE","SSL_CERT_DIR","SYSTEMROOT") if k in os.environ}
env["PATH"]=str(Path(cli).parent)+os.pathsep+env.get("PATH","")
cases={
    "version":["version"],
    "channels":["channels"],
    "github":["github","search","museum open access art","--limit","3","--backend","github-api","--timeout","25"],
    "web":["web","read","https://www.metmuseum.org/about-the-met/policies-and-documents/open-access","--backend","jina","--timeout","25"],
    "youtube":["youtube","search","art history paintings","--limit","3","--timeout","35"],
    "bilibili":["bilibili","hot","--limit","3","--backend","bilibili-api","--timeout","25"],
    "v2ex":["v2ex","node","python","--limit","3","--backend","v2ex-api","--timeout","25"],
    "facebook":["facebook","search","The Metropolitan Museum of Art","--limit","3","--backend","public-web","--timeout","30"],
}
def run(pair):
    key,args=pair
    start=time.monotonic()
    try:
        p=subprocess.run([cli,*args],env=env,capture_output=True,text=True,timeout=55)
        data=json.loads(p.stdout)
        # Keep only limited public fields in logs; raw data stays ephemeral.
        result=data.get("result")
        items=data.get("items")
        if items is None and isinstance(result,dict): items=result.get("items")
        if items is None and isinstance(result,list): items=result
        sample=[{k:v for k,v in item.items() if k in ("title","url","published_at")} for item in (items or [])[:3] if isinstance(item,dict)]
        record={"case":key,"exit":p.returncode,"ok":data.get("ok") is True,"items":len(items or []),"sample":sample,"backend":data.get("backend"),"error":data.get("error")}
        if key=="channels":
            record["channels"]=[{"name":c.get("name"),"level":c.get("level"),"actions":[a.get("name") for a in c.get("actions",[])]} for c in data.get("channels",[])]
        if key=="version":record["version"]=result
    except (subprocess.TimeoutExpired,ValueError,OSError) as exc:
        record={"case":key,"ok":False,"error":str(exc)[:300]}
    record["elapsed_seconds"]=round(time.monotonic()-start,2)
    return record
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
    records=list(executor.map(run,cases.items()))
report={"upstream_commit":"8d9ecc1f5521fe7d223cde782aaa4005695e2671","public_only":True,"paid_api_calls":0,"authenticated_sessions":False,"results":records}
Path(out).write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
print(json.dumps(report,indent=2,ensure_ascii=False))
if not all(r["ok"] for r in records[:2]):sys.exit(1)
