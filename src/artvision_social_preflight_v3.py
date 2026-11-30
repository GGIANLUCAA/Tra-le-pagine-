"""Shared pre-render Viral First check for new prepared ArtVision jobs.
No renderer invocation, no provider calls, no publication approval.
"""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.meta_reels_editorial_v3 import check
from tools.meta_reels_external_benchmark_v3 import summarize
from tools.meta_reels_worker_v3 import digest

BENCHMARK="research/visionevideo-apify-historical-evidence-20261127.json"
FORMATS={"artvision_cinema":"cinema","artvision_critico":"critico"}

def require(project,project_file,root=ROOT):
    if project.get("format") not in FORMATS:return None
    root=Path(root).resolve()
    rel=project.get("viral_first_plan")
    if not isinstance(rel,str) or not rel or Path(rel).is_absolute():raise ValueError("VIRAL_FIRST_PLAN_REQUIRED")
    raw=Path(project_file).parent/rel
    if raw.is_symlink():raise ValueError("VIRAL_FIRST_PLAN_LINK")
    planfile=raw.resolve()
    if not planfile.is_relative_to(root) or not planfile.is_file():raise ValueError("VIRAL_FIRST_PLAN_MISSING")
    p=json.loads(planfile.read_text())
    evidencefile=root/BENCHMARK
    b=json.loads(evidencefile.read_text());summarize(b)
    if p.get("format")!=FORMATS[project["format"]]:raise ValueError("VIRAL_FIRST_FORMAT_MISMATCH")
    if not project.get("work_id") or p.get("work_id")!=project["work_id"]:raise ValueError("VIRAL_FIRST_WORK_MISMATCH")
    if p.get("project_topic")!=project.get("topic") or not project.get("topic"):raise ValueError("VIRAL_FIRST_TOPIC_MISMATCH")
    if p.get("asset_class") not in ("unreviewed","planned"):raise ValueError("VIRAL_FIRST_PLAN_NOT_RELEASE")
    # Bind the actual creative project, excluding the plan pointer itself.
    if p.get("project_digest")!=digest({k:v for k,v in project.items() if k!="viral_first_plan"}):raise ValueError("VIRAL_FIRST_PROJECT_CHANGED")
    result=check(p,b,project=project)
    if result["decision"]=="HOLD":raise ValueError("VIRAL_FIRST_HOLD:"+",".join(result["errors"]))
    return {"plan_file":planfile,"benchmark_file":evidencefile,"plan_digest":digest(p),"decision":"PLAN_DOCUMENTED","automatic_approval":False}
