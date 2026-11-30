"""Read-only Facebook learning evidence. Missing metrics are not zero.

No publishing, comments collection, paid scraping, or automatic rule changes.
Keep the provider metric name and observation time; cumulative counts are not
retention or a comparable fixed-age cohort.
"""
import json,math
from datetime import datetime,timezone
from tools.meta_page_auth_v3 import _get,MetaAuthError,resolve_page_token
from tools.meta_reels_native_read_v3 import NativeRead
from tools.meta_reels_gate_v3 import timestamp

# Probe exact provider names; unsupported or restricted metrics remain missing.
VIDEO_METRICS=("fb_reels_total_plays","blue_reels_play_count","fb_reels_replay_count","post_video_avg_time_watched","post_video_followers","post_video_view_time")
POST_METRICS=("post_total_media_view_unique",)
def numeric(value):
    return value if type(value) in (int,float) and math.isfinite(value) and value>=0 else None

def metric(version,token,obj,edge,name,get=_get):
    try:reply=get(version,obj+"/"+edge,token,{"metric":name})
    except MetaAuthError as exc:return {"status":"unavailable","reason":str(exc)}
    rows=reply.get("data")
    if not isinstance(rows,list):return {"status":"invalid"}
    exact=[x for x in rows if isinstance(x,dict) and x.get("name")==name]
    if len(exact)!=1:return {"status":"missing"}
    v=exact[0].get("values")
    if not isinstance(v,list) or len(v)!=1 or not isinstance(v[0],dict):return {"status":"not_single_lifetime_value"}
    n=numeric(v[0].get("value"))
    if n is None:return {"status":"non_scalar_or_missing"}
    return {"status":"observed","value":n,"period":exact[0].get("period")}

def collect(reader,version,token,now=None):
    now=now or datetime.now(timezone.utc)
    inv=reader.inventory()
    reels={str(x["id"]):x for x in inv["video_reels"]}
    out=[]
    for p in inv["published_posts"][:30]:
        pid=str(p["id"])
        post=reader.get(pid,"id,permalink_url,created_time,is_published")
        import re
        match=re.search(r"/reel/(\d+)(?:/|$)",post.get("permalink_url",""))
        if not match or match[1] not in reels or post.get("is_published") is not True:continue
        vid=match[1]
        identity=reader.published_identity(vid,pid)
        if not identity.get("native_published"):continue
        observed={}
        for name in VIDEO_METRICS:observed[name]=metric(version,token,vid,"video_insights",name)
        for name in POST_METRICS:observed[name]=metric(version,token,pid,"insights",name)
        # Native share/reaction/comment counts are distinct, not interchangeable with reach.
        for k,fields in (("shares","shares"),("reactions","reactions.limit(0).summary(true)"),("comments","comments.limit(0).summary(true)")):
            try:extra=reader.get(pid,fields)
            except MetaAuthError as exc:
                observed[k]={"status":"unavailable","reason":str(exc)}
                continue
            obj=extra.get(k) or {}
            n=numeric(obj.get("count") if k=="shares" else obj.get("summary",{}).get("total_count"))
            observed[k]={"status":"observed","value":n} if n is not None else {"status":"missing"}
        try:age=round((now.timestamp()-timestamp(post["created_time"]))/3600,2)
        except (ValueError,TypeError,KeyError):age=None
        out.append({"video_id":vid,"post_id":pid,"title":identity.get("title"),"age_hours":age,"duration_seconds":identity.get("duration"),"metrics":observed})
    return {"schema":1,"observed_at":now.isoformat(),"source":"Meta native read-only","inventory_counts":{k:len(v) for k,v in inv.items()},"posts":out,"truncated":len(inv["published_posts"])>30,"decision":"OBSERVATION_ONLY","note":"Do not infer missing metrics, compare unequal age windows, or change editorial rules from this snapshot."}

if __name__=="__main__":
    from pathlib import Path
    v,t,_=resolve_page_token()
    report=collect(NativeRead(v,t),v,t)
    Path("reels-insights.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    counts={}
    reasons={}
    for p in report["posts"]:
        for name,m in p["metrics"].items():
            counts.setdefault(name,{"observed":0,"missing_or_unavailable":0})
            counts[name]["observed" if m["status"]=="observed" else "missing_or_unavailable"]+=1
            if m["status"]!="observed":
                why=m.get("reason",m["status"])
                reasons[why]=reasons.get(why,0)+1
    print("INSIGHTS_SNAPSHOT",json.dumps({"posts":len(report["posts"]),"coverage":counts,"unavailable_reasons":reasons}),flush=True)
