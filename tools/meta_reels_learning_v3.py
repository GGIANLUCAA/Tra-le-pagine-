"""Private, read-only editorial decision support. Never changes production rules.

Compare distinct Reels at similar publication ages, with verified format labels.
Lifetime metrics are not daily counts. Watch ratio includes repeat playback;
it is not a completion rate or retention curve. No automatic causal claims.
"""
import json,math
from datetime import datetime,timezone
from statistics import median

WINDOWS=((24,6),(72,12),(168,24))
MIN_PLAYS=100
MIN_GROUP=5
FORMATS={"cinema","critico","storico","documentario"}
FLASH_EXPERIMENT="cinema_flash_v1"
def finite(x):
    return type(x) in (int,float) and math.isfinite(x) and x>=0
def value(p,k):
    m=p.get("metrics",{}).get(k,{})
    v=m.get("value")
    return v if m.get("status")=="observed" and m.get("period")=="lifetime" and finite(v) else None
def duration_band(d):
    if not finite(d) or d<=0:return None
    return "10-30s" if 10<=d<=30 else "31-60s" if 30<d<=60 else "61-120s" if 60<d<=120 else "121-180s" if 120<d<=180 else None
def observations(snapshots,labels):
    # One observation nearest each age window per video; no double-counting
    # repeated captures. Unknown editorial format cannot enter cohorts.
    found={}
    for s in snapshots:
        if s.get("schema")!=1 or s.get("source")!="Meta native read-only":continue
        try:
            observed=datetime.fromisoformat(s["observed_at"].replace("Z","+00:00"))
            if observed.tzinfo is None:continue
        except (ValueError,TypeError,KeyError):continue
        for p in s.get("posts",[]):
            vid=p.get("video_id");age=p.get("age_hours");d=p.get("duration_seconds")
            label=labels.get(vid,{})
            fmt=label.get("format")
            if fmt not in FORMATS or not label.get("evidence_ref") or not finite(age):continue
            band=duration_band(d)
            # Explicit, evidence-backed opt-in only. A short duration alone is not a Flash label.
            experiment=label.get("experiment")
            if experiment is not None:
                if experiment!=FLASH_EXPERIMENT or fmt!="cinema" or not finite(d) or not 10<=d<=20:continue
            plays=value(p,"fb_reels_total_plays")
            watched=value(p,"post_video_avg_time_watched")
            followers=value(p,"post_video_followers")
            if not band or plays is None or plays<MIN_PLAYS or watched is None:continue
            for target,tol in WINDOWS:
                if abs(age-target)>tol:continue
                key=(vid,target)
                row={"video_id":vid,"age_hours":age,"window_hours":target,"format":fmt,"duration_band":band,
                     "plays":plays,"watch_seconds":watched/1000,"watch_duration_ratio":watched/1000/d,
                     "followers_per_1000_plays":1000*followers/plays if followers is not None else None,
                     "observed_at":observed.isoformat()}
                if experiment is not None:row["experiment"]=experiment
                prior=found.get(key)
                if prior is None or (abs(age-target),row["observed_at"])<(abs(prior["age_hours"]-target),prior["observed_at"]):
                    found[key]=row
    return list(found.values())
def evaluate(snapshots,labels):
    rows=observations(snapshots,labels)
    groups={}
    for r in rows:
        key=(r["format"],r["duration_band"],r["window_hours"],r.get("experiment",""))
        groups.setdefault(key,[]).append(r)
    reports=[]
    for (fmt,band,window,experiment),rs in sorted(groups.items()):
        span=max(r["age_hours"] for r in rs)-min(r["age_hours"] for r in rs)
        eligible=len(rs)>=MIN_GROUP and span<=6
        reports.append({"format":fmt,"duration_band":band,"window_hours":window,"n":len(rs),
            "age_span_hours":span,"decision":"EXPLORATORY_ONLY" if eligible else "INSUFFICIENT_COMPARABLE_DATA",
            "median_watch_duration_ratio":median(r["watch_duration_ratio"] for r in rs) if eligible else None,
            "median_plays":median(r["plays"] for r in rs) if eligible else None,
            "median_followers_per_1000_plays":median(r["followers_per_1000_plays"] for r in rs)
                if eligible and all(r["followers_per_1000_plays"] is not None for r in rs) else None})
        if experiment:reports[-1]["experiment"]=experiment
    return {"schema":1,"decision":"HYPOTHESES_ONLY" if any(r["decision"]=="EXPLORATORY_ONLY" for r in reports) else "HOLD_INSUFFICIENT_EVIDENCE",
            "automatic_rule_changes":False,"cohorts":reports,"comparable_observations":len(rows),
            "next_action":"Review matched format/duration/age cohorts; test one editorial variable only after owner review. Keep quality, rights and anti-duplicate gates unchanged.",
            "limitations":["No causal effect inferred","No completion or reach inferred from plays","No automatic publishing approval","No unverified format labels"]}

def evaluate_private(db,page,labels):
    # Preserve the former ~20-day history at three snapshots/day. Bound
    # each D1 response to 20 rows; stable tie-breaker, no writes.
    rows=[]
    for offset in (0,20,40):
        batch=db.query("SELECT report_json FROM reels_insights_snapshots WHERE page=? ORDER BY observed_at DESC,run_id DESC LIMIT 20 OFFSET ?",(page,offset))
        rows.extend(batch)
        if len(batch)<20:break
    report=evaluate([json.loads(r["report_json"]) for r in rows],labels)
    return report
