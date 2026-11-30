"""Viral First review contract: evidence and actual review, never a viral score.
Separate pre-render plan from exact-file social release review. No I/O to Meta.
"""
import re,math,json,argparse
from pathlib import Path
from tools.meta_reels_external_benchmark_v3 import summarize
from tools.meta_reels_worker_v3 import digest
SHA=re.compile(r"^[0-9a-f]{64}$")
DIMENSIONS=("opening","subject","progression","camera","rhythm","voice","music","text","subtitles","cover","caption","hashtags","ending")
FORMATS=("cinema","critico","storico","documentario")
def specific(x):
    return isinstance(x,str) and len(x.strip())>=16 and x.strip().lower() not in ("not applicable here","not yet verified","nessun problema rilevato")
def owner_selection_plan(plan, project):
    """Recognize the V32 single-candidate exception in a bound pre-render plan only.
    The declared instruction is not independently authenticated here.
    """
    if not isinstance(project,dict) or plan.get("selection_mode")!="user_specified":
        return False
    if project.get("format") not in ("artvision_cinema","artvision_critico"):
        return False
    if plan.get("format")!=project["format"].removeprefix("artvision_"):
        return False
    if not project.get("work_id") or not project.get("topic") or plan.get("work_id")!=project["work_id"] or plan.get("project_topic")!=project["topic"]:
        return False
    if plan.get("project_digest")!=digest({k:v for k,v in project.items() if k!="viral_first_plan"}):
        return False
    editorial=project.get("editorial_plan")
    research=editorial.get("audience_research") if isinstance(editorial,dict) else None
    if not isinstance(research,dict) or research.get("selection_mode")!="user_specified":
        return False
    instruction=research.get("explicit_user_instruction")
    selected=research.get("selected_work")
    candidates=research.get("candidates")
    if not isinstance(instruction,str) or not instruction.strip() or not isinstance(selected,str) or not selected.strip():
        return False
    if plan.get("selected_work")!=selected or not isinstance(candidates,list):
        return False
    return any(isinstance(c,dict) and c.get("work")==selected and isinstance(c.get("artist"),str) and c["artist"].strip() for c in candidates)

def check(plan,benchmark,manifest=None,tech=None,*,project=None):
    errors=[];warnings=[]
    if not isinstance(plan,dict):return {"decision":"HOLD","errors":["REVIEW_MISSING"],"warnings":[]}
    if plan.get("schema")!=1 or plan.get("format") not in FORMATS:errors.append("REVIEW_SCHEMA")
    if plan.get("stage")!=("release" if manifest is not None else "plan"):errors.append("REVIEW_STAGE")
    if plan.get("benchmark_digest")!=digest(benchmark):errors.append("BENCHMARK_VERSION")
    if plan.get("benchmark_claim")!="HISTORICAL_HYPOTHESIS_ONLY":errors.append("BENCHMARK_OVERCLAIM")
    if not isinstance(plan.get("work_id"),str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,159}",plan["work_id"]):errors.append("WORK_ID_INVALID")
    for k in ("audience","promise","payoff","subject_choice","benchmark_application","benchmark_limit"):
        if not specific(plan.get(k)):errors.append("MISSING_"+k.upper())
    alternatives=plan.get("alternatives")
    comparison_ok=isinstance(alternatives,list) and any(isinstance(x,dict) and specific(x.get("work")) and specific(x.get("why_not")) for x in alternatives)
    if not comparison_ok:
        if manifest is None and alternatives==[] and owner_selection_plan(plan,project):
            warnings.append("OWNER_SELECTED_PRE_RENDER_ONLY")
        else:
            errors.append("CANDIDATE_COMPARISON")
    dims=plan.get("dimensions")
    if not isinstance(dims,dict):dims={}
    for k in DIMENSIONS:
        d=dims.get(k)
        if not isinstance(d,dict) or not specific(d.get("choice")) or not specific(d.get("reason")):
            errors.append("MISSING_"+k.upper());continue
        if d.get("status") not in ("planned","verified","not_applicable"):errors.append("STATUS_"+k.upper())
        if d.get("status")=="not_applicable" and (k not in ("voice","subtitles") or (k=="voice" and plan.get("format")=="critico")):errors.append("INVALID_NA_"+k.upper())
        if manifest is not None and d.get("status")=="planned":errors.append("UNVERIFIED_"+k.upper())
        if manifest is not None and d.get("status")=="verified" and not specific(d.get("observation")):errors.append("NO_OBSERVATION_"+k.upper())
    if manifest is not None:
        for k in ("work_id","format","version","export_sha256","cover_sha256"):
            if not plan.get(k) or plan.get(k)!=manifest.get(k):errors.append("BIND_"+k.upper())
        if plan.get("caption_digest")!=digest(manifest.get("caption")):errors.append("BIND_CAPTION")
        if plan.get("asset_class")!="final":errors.append("NOT_FINAL_ASSET")
        for k in ("full_video_reviewed","audio_listened","mobile_cover_reviewed","source_fidelity_reviewed"):
            if plan.get(k) is not True:errors.append("MISSING_"+k.upper())
        if plan.get("review_outcome") not in ("KEEP","REVISED_VERIFIED"):errors.append("EDITORIAL_UNRESOLVED")
        if not specific(plan.get("review_ref")):errors.append("REVIEW_REFERENCE")
        d=(tech or {}).get("duration")
        if type(d) not in (int,float) or not math.isfinite(d) or d<10:errors.append("DURATION_HOLD")
        elif plan.get("format")=="critico" and not 61<=d<=90:
            warnings.append("HISTORICAL_DURATION_HYPOTHESIS_REVIEW")
        # No benchmark-based mandatory duration or visual template.
    return {"decision":"HOLD" if errors else "REVIEW_DOCUMENTED","errors":errors,"warnings":warnings,
            "automatic_approval":False}
def main():
    p=argparse.ArgumentParser()
    p.add_argument("plan",type=Path)
    p.add_argument("--benchmark",type=Path,default=Path("research/visionevideo-apify-historical-evidence-20261127.json"))
    a=p.parse_args()
    b=json.loads(a.benchmark.read_text());summarize(b)
    result=check(json.loads(a.plan.read_text()),b)
    print(json.dumps(result));raise SystemExit(result["decision"]=="HOLD")
if __name__=="__main__":main()
