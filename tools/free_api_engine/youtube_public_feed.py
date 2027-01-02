"""Opt-in public YouTube feed reader. No API keys, no automatic scheduling."""
import concurrent.futures
import json
import re
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET

NS={"a":"http://www.w3.org/2005/Atom","yt":"http://www.youtube.com/xml/schemas/2015","m":"http://search.yahoo.com/mrss/"}

def read_channel(channel_id):
    if not re.fullmatch(r"UC[A-Za-z0-9_-]{22}",channel_id):
        raise ValueError("Expected public YouTube channel ID")
    start=time.monotonic()
    url="https://www.youtube.com/feeds/videos.xml?channel_id="+channel_id
    req=urllib.request.Request(url,headers={"User-Agent":"PublicFeedReader/1.0"})
    with urllib.request.urlopen(req,timeout=10) as res:
        raw=res.read(1000001)
    if len(raw)>1000000:
        raise ValueError("Feed too large")
    root=ET.fromstring(raw)
    posts=[]
    for e in root.findall("a:entry",NS):
        video=e.findtext("yt:videoId",namespaces=NS)
        if not video or not re.fullmatch(r"[A-Za-z0-9_-]{11}",video):
            continue
        def attr(path,key):
            elem=e.find(path,NS)
            return elem.get(key) if elem is not None else None
        views=attr("m:group/m:community/m:statistics","views")
        posts.append({"id":video,"url":"https://www.youtube.com/watch?v="+video,
                      "title":e.findtext("a:title",namespaces=NS),
                      "published":e.findtext("a:published",namespaces=NS),
                      "description":e.findtext("m:group/m:description",namespaces=NS),
                      "thumbnail":attr("m:group/m:thumbnail","url"),
                      "views":int(views) if views and views.isdigit() else None})
    return {"channel_id":channel_id,"title":root.findtext("a:title",namespaces=NS),
            "ms":round((time.monotonic()-start)*1000),"posts":posts}

if __name__=="__main__":
    ids=sys.argv[1:]
    if not 1<=len(ids)<=10:
        raise SystemExit("Supply 1..10 reviewed public channel IDs")
    def safe(cid):
        try:return read_channel(cid)
        except Exception as exc:return {"channel_id":cid,"error":str(exc)}
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        print(json.dumps(list(pool.map(safe,ids)),ensure_ascii=False))
