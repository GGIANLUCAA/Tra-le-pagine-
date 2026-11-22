#!/usr/bin/env python3
"""ArtVision 19-monograph PRE-DELIVERY style gate; never substitutes human judgment.
Unlike FFmpeg decode, this rejects documented editorial/format failures.
"""
from __future__ import annotations
import argparse,json,subprocess
from pathlib import Path
APPROVED={
 "tools/artvision_cole_destruction_organic_v339.py",
 "tools/artvision_dulle_griet_organic_v341.py",
 "tools/artvision_critico_heart_andes_v348.py",
}
REJECTED={
 "tools/artvision_monograph_renderer_v1.py",
 "tools/artvision_monograph_redon_cma_v1.py",
 "tools/artvision_monograph_martini_v2.py",
}
def gate(plan,video):
    bad=[];warn=[]
    engine=str(plan.get("approved_reference_renderer",""))
    if engine in REJECTED or plan.get("renderer") in REJECTED:bad.append("REJECTED_OWNER_SLIDESHOW_RENDERER")
    if engine not in APPROVED:bad.append("NO_ACTUAL_APPROVED_ARTVISION_STYLE_REFERENCE")
    if plan.get("direction_style") in ("slideshow","flat_panels","fixed_zoompan"):bad.append("MECHANICAL_PANEL_EDIT")
    title=str(plan.get("episode_title","")).strip()
    if not title:bad.append("MISSING_EPISODE_TITLE")
    works=plan.get("works") or []
    if len({str(w.get("museum_id","")) for w in works})<3:bad.append("TOO_FEW_AUTHENTIC_WORKS")
    if len(works)>=3:
        fields=("source_url","source_sha256","license","museum_id","camera_purpose")
        if any(not work.get(key) for work in works for key in fields):bad.append("UNVERIFIED_SOURCE_OR_NO_SCENE_INTENT")
        if len({str(w.get("medium","")).lower() for w in works})==1:warn.append("ONE_MEDIUM_ONLY_REQUIRES_ART_REVIEW")
        if "color" in title.lower() and sum(bool(w.get("prominent_color")) for w in works)<2:bad.append("TITLE_COLOR_PROMISE_NOT_SHOWN")
    shots=plan.get("shotlist") or []
    if len(shots)<3 or any(not x.get("reason") for x in shots):bad.append("NO_SEMANTIC_SHOT_PLAN")
    ds=[x.get("duration_seconds") for x in shots]
    if len(ds)>=3 and all(isinstance(v,(float,int)) for v in ds) and max(ds)==min(ds):
        warn.append("MECHANICAL_EQUAL_DURATIONS")
    if plan.get("artwork_screen_area_priority")!="original_fills_frame":bad.append("ARTWORK_MATTED_SMALL_BLACK_CARDS")
    if plan.get("persistent_caption_panels") is not False:bad.append("PERSISTENT_CAPTION_PANELS")
    titles=plan.get("titles") or {}
    if not titles.get("intro_preset") or titles.get("intro_preset")!=titles.get("outro_preset"):
        bad.append("INTRO_OUTRO_PRESET_MISMATCH")
    if plan.get("opening_source_kind") not in ("verified_selfportrait","verified_famous_work"):
        bad.append("OPENING_NOT_AUTHENTIC_OR_EDITORIALLY_SELECTED")
    if plan.get("artistic_comparison_to_approved_master") is not True:
        bad.append("MASTER_COMPARISON_MISSING")
    if plan.get("visual_samples_inspected") is not True:
        bad.append("FIRST_AND_LAST_FRAMES_NOT_VISUALLY_REVIEWED")
    fps=None
    try:
        cmd=["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(video)]
        j=json.loads(subprocess.run(cmd,check=True,text=True,capture_output=True,timeout=60).stdout)
        v=next(s for s in j["streams"] if s["codec_type"]=="video")
        a=next((s for s in j["streams"] if s["codec_type"]=="audio"),None)
        p,q=map(int,v.get("r_frame_rate","0/1").split("/"));fps=p/q
        if abs(fps-30)>.1:bad.append("FPS_MISMATCH_30")
        if v.get("width",0)<1080 or v.get("height",0)<1920:bad.append("VIDEO_NOT_VERTICAL_FULLHD")
        if v.get("codec_name")!="h264" or not a or a.get("codec_name")!="aac":
            bad.append("H264_AAC_MISSING")
    except Exception as ex:bad.append("FFPROBE_FAILED: "+str(ex)[:120])
    return {"status":"REJECT" if bad else "PRE_DELIVERY_CONTRACT_PASS_ARTISTIC_APPROVAL_PENDING",
            "errors":bad,"warnings":warn,"fps":fps,"video":str(video),
            "notice":"Technical checks and a claimed storyboard are not a substitute for a real visual art review."}
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--plan",type=Path,required=True)
    ap.add_argument("--video",type=Path,required=True)
    ap.add_argument("--report",type=Path)
    args=ap.parse_args()
    out=gate(json.loads(args.plan.read_text(encoding="utf8")),args.video)
    if args.report:args.report.write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(json.dumps(out,ensure_ascii=False,indent=2))
    if out["status"]=="REJECT":raise SystemExit(3)
if __name__=="__main__":main()
