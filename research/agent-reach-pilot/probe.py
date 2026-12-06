"""One bounded public-only pilot. Never invoke setup/login/browser or copy credentials."""
import concurrent.futures
import json
import re
from urllib.parse import urlsplit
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
    "web_control":["web","read","https://example.com","--backend","jina","--timeout","25"],
    "web_search":["web","search","museum art history social media storytelling","--limit","3","--timeout","25"],
    "youtube":["youtube","search","art history paintings","--limit","3","--timeout","35"],
    "bilibili":["bilibili","hot","--limit","3","--backend","bilibili-api","--timeout","25"],
    "v2ex":["v2ex","node","python","--limit","3","--backend","v2ex-api","--timeout","25"],
    "facebook_posts":["facebook","search","The Metropolitan Museum of Art metmuseum posts","--limit","5","--backend","public-web","--timeout","30"],
    "facebook_photos":["facebook","search","The Metropolitan Museum of Art metmuseum photos","--limit","5","--backend","public-web","--timeout","30"],
    "facebook_videos":["facebook","search","The Metropolitan Museum of Art metmuseum videos reels","--limit","5","--backend","public-web","--timeout","30"],
    "youtube_details":["youtube","read","https://www.youtube.com/watch?v=cH0PuQMZh9k","--timeout","30"],
    "bilibili_details":["bilibili","read","BV1sF1rzWERJ","--backend","bilibili-api","--timeout","25"],
}
BLOCKED_TITLE=re.compile(r"vercel security checkpoint|just a moment|access denied|attention required|security verification|^log in(?:[ |:-].*)?$|^sign in(?:[ |:-].*)?$",re.I)
def usable(item,key):
    if not isinstance(item,dict) or not item.get("url") or not item.get("title"):
        return False
    if BLOCKED_TITLE.search(str(item["title"])):
        return False
    if key=="web_control" and "example domain" not in str(item.get("text") or "").lower():
        return False
    if key.startswith("facebook"):
        u=urlsplit(str(item["url"]))
        return (u.hostname or "").lower() in {"facebook.com","www.facebook.com","m.facebook.com"} and u.path.lower().startswith("/metmuseum/")
    return True

def summarize(item):
    result={k:item.get(k) for k in ("title","url","published_at")}
    raw=item.get("raw")
    if isinstance(raw,dict):
        result["public_metrics"]={k:raw[k] for k in ("view_count","like_count","comment_count","duration","view","like","reply","share","favorite") if isinstance(raw.get(k),(float,int))}
        result["content_scope"]=raw.get("content_scope")
    u=urlsplit(item["url"])
    if "facebook.com" in (u.hostname or ""):
        path=u.path.lower()
        result["format_hint"]="post" if "/posts/" in path else "photo" if "/photos/" in path else "video" if "/videos/" in path or "/reel/" in path else "page_or_other"
    return result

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
        valid=[item for item in (items or []) if usable(item,key)]
        sample=[summarize(item) for item in valid[:5]]
        record={"case":key,"exit":p.returncode,"ok":data.get("ok") is True,"items":len(valid),"raw_items":len(items or []),"rejected":len(items or [])-len(valid),"sample":sample,"backend":data.get("backend"),"error":data.get("error")}
        if key not in {"version","channels"}:
            record["usable"]=record["ok"] and bool(valid)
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
# The report distinguishes valid results from transport success; no blanket claim.
