"""Historical public benchmark -> descriptive evidence, never automatic rules."""
import json,math
from pathlib import Path
from statistics import median

def valid_number(x):
    return type(x) in (float,int) and math.isfinite(x) and x>=0
def summarize(e):
    if e.get("schema")!=1 or not e.get("source_runs") or not e.get("limitations"):raise ValueError("UNTRACEABLE_EVIDENCE")
    rows=e["reels"]
    if len({x["id"] for x in rows})!=len(rows):raise ValueError("DUPLICATE_REELS")
    bands=[]
    for lo,hi in ((0,30),(30,60),(60,90),(90,120),(120,float("inf"))):
        a=[x for x in rows if valid_number(x.get("plays")) and valid_number(x.get("duration_seconds")) and lo<x["duration_seconds"]<=hi]
        bands.append({"range_seconds":[lo,None if math.isinf(hi) else hi],"n":len(a),"median_plays":median(x["plays"] for x in a) if a else None,"million_count":sum(x["plays"]>=1000000 for x in a),"adequate_descriptive_sample":len(a)>=20})
    pairs=[p for p in e["pairs"] if p.get("same_audio_label") is True and valid_number(p["high"].get("plays")) and valid_number(p["low"].get("plays")) and p["low"]["plays"]>0]
    return {"decision":"HISTORICAL_HYPOTHESES_ONLY","automatic_rule_changes":False,
            "n_reels":len(rows),"duration_bands":bands,"same_audio_label_pairs":len(pairs),
            "hypotheses":[
                {"id":"DURATION_BY_FORMAT","action":"Compare short Cinema and 61-90 second narration in separate cohorts; never impose a universal duration."},
                {"id":"HOOK_AND_SUBJECT","action":"Review opening and subject in matched high/low examples; the music label alone is insufficient."},
                {"id":"CAPTION_SPECIFICITY","action":"Test a concrete first line and relevant credits; do not infer optimal caption length from selected historical winners."},
                {"id":"COVER_PER_WORK","action":"Verify actual mobile cover and subject clarity; do not enforce a universal brightness or saturation."}],
            "limitations":e["limitations"]}
if __name__=="__main__":
    e=json.loads(Path("research/visionevideo-apify-historical-evidence-20261127.json").read_text())
    print(json.dumps(summarize(e),ensure_ascii=False))
