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
POST_METRICS=("post_total_media_view_unique","post_media_view")
def numeric(value):
    return value if type(value) in (int,float) and math.isfinite(value) and value>=0 else None

def metric(version,token,obj,edge,name,get=_get):
    params={"metric":name}
    if edge=="insights":params["period"]="lifetime"
    try:reply=get(version,obj+"/"+edge,token,params)
    except MetaAuthError as exc:return {"status":"unavailable","reason":str(exc)}
    rows=reply.get("data")
    if not isinstance(rows,list):return {"status":"invalid"}
    exact=[x for x in rows if isinstance(x,dict) and x.get("name")==name]
    if len(exact)!=1:return {"status":"missing"}
    if edge=="insights" and exact[0].get("period")!="lifetime":return {"status":"period_not_verified"}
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

def read_snapshot(db,page,run):
    rows=db.query("SELECT observed_at,report_json FROM reels_insights_snapshots WHERE page=? AND run_id=?",(page,run))
    if not rows:return None
    if len(rows)!=1:raise RuntimeError("PRIVATE_SNAPSHOT_IDENTITY_HOLD")
    row=rows[0]
    raw=row.get("report_json")
    if not isinstance(raw,str) or len(raw)>200000:raise RuntimeError("PRIVATE_SNAPSHOT_PAYLOAD_HOLD")
    report=json.loads(raw)
    if report.get("schema")!=1 or report.get("source")!="Meta native read-only" or report.get("observed_at")!=row.get("observed_at") or not isinstance(report.get("posts"),list):
        raise RuntimeError("PRIVATE_SNAPSHOT_PAYLOAD_HOLD")
    return raw,report

def store_snapshot(db,page,run,report):
    payload=json.dumps(report,ensure_ascii=False,separators=(",",":"),allow_nan=False)
    if len(payload)>200000:raise RuntimeError("PRIVATE_SNAPSHOT_SIZE_HOLD")
    try:
        db.query("INSERT INTO reels_insights_snapshots(page,run_id,observed_at,report_json) VALUES(?,?,?,?) ON CONFLICT(page,run_id) DO NOTHING RETURNING run_id",(page,run,report["observed_at"],payload))
    except Exception:
        # A failed response may follow a committed write. Read back once, never reinsert.
        saved=read_snapshot(db,page,run)
        if saved is not None and saved[0]==payload:return
        raise RuntimeError("PRIVATE_SNAPSHOT_WRITE_UNCONFIRMED_HOLD") from None
    saved=read_snapshot(db,page,run)
    if saved is None or saved[0]!=payload:raise RuntimeError("PRIVATE_SNAPSHOT_READBACK_HOLD")

def run_cycle(env,load_db,collect_report,learn):
    if not env.get("REELS_D1_API_TOKEN"):
        print("PRIVATE_INSIGHTS_STORAGE_HOLD_DEDICATED_D1_TOKEN_MISSING",flush=True)
        return 1
    run=env.get("GITHUB_RUN_ID","")
    if not run.isdigit():raise RuntimeError("INSIGHTS_RUN_ID_HOLD")
    from tools.meta_reels_gate_v3 import PAGE
    db=load_db()
    # Check private storage before spending Meta read quota. A rerun of an
    # already committed run must not sample a new age or replace its evidence.
    old=read_snapshot(db,PAGE,run)
    if old is None:
        report=collect_report()
        store_snapshot(db,PAGE,run,report)
        print("PRIVATE_INSIGHTS_STORED",flush=True)
    else:
        report=old[1]
        print("PRIVATE_INSIGHTS_REUSED",flush=True)
    decision=learn(db,PAGE)
    result=decision.get("decision")
    if result not in ("HYPOTHESES_ONLY","HOLD_INSUFFICIENT_EVIDENCE"):
        raise RuntimeError("INSIGHTS_LEARNING_DECISION_HOLD")
    print("LEARNING_DECISION",result,flush=True)
    # Do not publish post titles, metrics, raw provider errors or reason strings
    # in public Actions logs. Full coverage stays in the private snapshot.
    print("INSIGHTS_PRIVATE_SNAPSHOT_VERIFIED",flush=True)
    return 0

def main():
    import os
    from pathlib import Path
    from tools.meta_reels_run_v3 import load_client
    from tools.meta_reels_learning_v3 import evaluate_private
    def collect_live():
        v,t,_=resolve_page_token()
        return collect(NativeRead(v,t),v,t)
    def learn(db,page):
        labels=json.loads(Path("integrations/meta-reels-v3/learning-labels.json").read_text())
        return evaluate_private(db,page,labels)
    try:return run_cycle(os.environ,load_client,collect_live,learn)
    except Exception as exc:
        # Only known internal codes are safe; never echo provider exception text.
        msg=str(exc)
        safe={"PRIVATE_SNAPSHOT_IDENTITY_HOLD","PRIVATE_SNAPSHOT_PAYLOAD_HOLD","PRIVATE_SNAPSHOT_SIZE_HOLD",
              "PRIVATE_SNAPSHOT_WRITE_UNCONFIRMED_HOLD","PRIVATE_SNAPSHOT_READBACK_HOLD","INSIGHTS_RUN_ID_HOLD",
              "INSIGHTS_LEARNING_DECISION_HOLD"}
        print("INSIGHTS_HOLD",msg if msg in safe else "PRIVATE_STORAGE_OR_READ_UNCONFIRMED",flush=True)
        return 1

if __name__=="__main__":
    raise SystemExit(main())
