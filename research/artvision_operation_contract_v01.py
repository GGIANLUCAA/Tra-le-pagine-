#!/usr/bin/env python3
"""Diagnostic operation contract; never authorizes rendering or release.
Checks completeness and numeric evidence constraints, not truth of attestations.
"""
import json, math, sys, re
from pathlib import Path

FORMATS={"critico_standard","critico_museum","cinema_standard","cinema_museum","monografia"}
BASE={"source_identity","source_rights","preserve_master","no_extra_cost","no_publication","anti_duplicate","format_identity","title_safe_zone","opening_review","artistic_review","music_rights","audio_listening","delivery_integrity","duration_justification","camera_review","finale_review","social_materials"}
CRITICO={"voice_identity","voice_intelligibility","script_accuracy","voice_scene_sync","final_title_match"}
MUSEUM={"museum_geometry","museum_scale"}
SHA=re.compile(r"^[0-9a-f]{64}$")
def sha(x): return isinstance(x,str) and bool(SHA.fullmatch(x))
def num(x): return type(x) in (float,int) and math.isfinite(x)
def assess(plan,guard):
    errors=[]; pending=[]; verified=[]
    fmt=plan.get("format")
    if fmt not in FORMATS: errors.append("UNKNOWN_FORMAT")
    if guard.get("status")!="KNOWN_RULE_SOURCES_PINNED":errors.append("RULE_SOURCE_REVIEW_REQUIRED")
    if not guard.get("source_commit") or plan.get("rule_source_commit")!=guard.get("source_commit"):errors.append("STALE_RULE_VERSION")
    if not sha(plan.get("baseline_sha256")):errors.append("BASELINE_HASH_REQUIRED")
    if plan.get("publish") is not False or plan.get("overwrite_master") is not False or plan.get("new_paid_calls") is not False:errors.append("FORBIDDEN_SIDE_EFFECT")
    required=set(BASE)
    if isinstance(fmt,str) and fmt.startswith("critico"):required|=CRITICO
    if isinstance(fmt,str) and fmt.endswith("museum"):required|=MUSEUM
    checks=plan.get("checks",{})
    if not isinstance(checks,dict):checks={};errors.append("INVALID_CHECKS")
    for key in sorted(required):
        v=checks.get(key,{})
        if not isinstance(v,dict):v={}
        s=v.get("status")
        if s=="FAIL":errors.append(key+":FAIL")
        elif s!="PASS":pending.append(key)
        elif not isinstance(v.get("evidence"),str) or not v["evidence"].strip() or not sha(v.get("asset_sha256")):
            errors.append(key+":MISSING_EVIDENCE_OR_HASH")
        else:verified.append(key)
    # Strict target coordinates; no silent substitution of rounded layout bounds.
    title=checks.get("title_safe_zone",{})
    if isinstance(title,dict) and title.get("status")=="PASS":
        b=title.get("pixel_bounds",{})
        if not isinstance(b,dict):b={}
        w,h=b.get("width"),b.get("height")
        x0,x1,y0,y1=(b.get(k) for k in ("x0","x1","y0","y1"))
        if not all(num(x) for x in (w,h,x0,x1,y0,y1)) or w<=0 or h<=0 or not (.12*w<=x0<=x1<=.88*w and .55*h<=y0<=y1<=.765*h):
            errors.append("TITLE_BOUNDS_OUTSIDE_V356_OR_MISSING")
    voice=checks.get("voice_identity",{})
    if isinstance(fmt,str) and fmt.startswith("critico") and plan.get("operation")=="new_critico" and isinstance(voice,dict) and voice.get("status")=="PASS" and voice.get("voice")!="Marco Romeo":
        errors.append("NEW_CRITICO_VOICE_REQUIRES_CURRENT_APPROVED_IDENTITY_OR_OWNER_EXCEPTION")
    return {"schema":"artvision-operation-contract-v01","status":"BLOCKED" if errors else "REVIEW_INCOMPLETE" if pending else "EVIDENCE_DECLARATIONS_COMPLETE_NOT_VERIFIED","errors":errors,"pending":pending,"declared_evidence_checks":verified,"required_count":len(required),"render_authorized":False,"publication_authorized":False,"semantic_compliance_verified":False}
def tests():
    h="a"*64; guard={"status":"KNOWN_RULE_SOURCES_PINNED","source_commit":"reviewed"}
    p={"format":"critico_standard","operation":"new_critico","baseline_sha256":h,"rule_source_commit":"reviewed","publish":False,"overwrite_master":False,"new_paid_calls":False,"checks":{}}
    assert assess(p,guard)["status"]=="REVIEW_INCOMPLETE"
    p["checks"]={k:{"status":"PASS","evidence":"synthetic unit fixture","asset_sha256":h} for k in BASE|CRITICO}
    p["checks"]["title_safe_zone"]["pixel_bounds"]={"width":1000,"height":2000,"x0":120,"x1":880,"y0":1100,"y1":1530}
    p["checks"]["voice_identity"]["voice"]="Marco Romeo"
    assert assess(p,guard)["status"]=="EVIDENCE_DECLARATIONS_COMPLETE_NOT_VERIFIED"
    assert assess(p,guard)["render_authorized"] is False
    assert assess({**p,"rule_source_commit":"old"},guard)["status"]=="BLOCKED"
    assert assess({**p,"publish":True},guard)["status"]=="BLOCKED"
    p["checks"]["voice_identity"]["voice"]="Gacrux"
    assert assess(p,guard)["status"]=="BLOCKED"
    p["checks"]["voice_identity"]["voice"]="Marco Romeo"
    p["checks"]["title_safe_zone"]["pixel_bounds"]["x0"]=119
    assert assess(p,guard)["status"]=="BLOCKED"
    p["checks"]["title_safe_zone"]["pixel_bounds"]["x0"]=120
    del p["checks"]["music_rights"]["evidence"]
    assert assess(p,guard)["status"]=="BLOCKED"
    assert assess({**p,"format":"cinema_museum","checks":{}} ,guard)["required_count"]==len(BASE|MUSEUM)
    print("OPERATION_CONTRACT_TESTS_PASS 9",flush=True)
def main():
    tests()
    if len(sys.argv)==4:
        p,g,o=map(Path,sys.argv[1:])
        report=assess(json.loads(p.read_text()),json.loads(g.read_text()))
        o.write_text(json.dumps(report,indent=2)+"\n")
        print("OPERATION_CONTRACT "+json.dumps(report),flush=True)
        return 2 if report["status"]=="BLOCKED" else 0
    return 0
if __name__=="__main__":sys.exit(main())
