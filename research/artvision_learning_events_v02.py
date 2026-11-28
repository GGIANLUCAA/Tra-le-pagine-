#!/usr/bin/env python3
"""Isolated learning event ledger: preserve observations, strengths and resolution evidence.
No auto-approval, rule changes, render, spending or publication. Does not verify attestations.
"""
import argparse, copy, hashlib, json, math, re, sys
from pathlib import Path
from collections import Counter

SHA=re.compile(r"^[0-9a-f]{64}$")
FORMATS={"critico_standard","critico_museum","cinema_standard","cinema_museum","monografia"}
SEVERITY={"minor":1,"major":2,"blocking":3}
def valid_sha(v): return isinstance(v,str) and bool(SHA.fullmatch(v))
def nonblank(v): return isinstance(v,str) and bool(v.strip())
def canonical(v): return json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(",",":"))
def event_id(v): return hashlib.sha256(canonical(v).encode()).hexdigest()
def append_event(events,event):
    """Pure append-only transition, idempotent on identical evidence."""
    errors=[]
    if not isinstance(event,dict): return events,["INVALID_EVENT"]
    kind=event.get("kind")
    if kind not in ("observation","resolution_review"):errors.append("INVALID_KIND")
    if not valid_sha(event.get("video_sha256")):errors.append("VIDEO_HASH_REQUIRED")
    if event.get("format") not in FORMATS:errors.append("INVALID_FORMAT")
    if not nonblank(event.get("rule_source_commit")):errors.append("RULE_SOURCE_COMMIT_REQUIRED")
    if event.get("auto_approved") is not False or event.get("publication_authorized") is not False:errors.append("NO_AUTO_APPROVAL_OR_PUBLICATION")
    if not nonblank(event.get("evidence_ref")):errors.append("EVIDENCE_REF_REQUIRED")
    if kind=="observation":
        review=event.get("inspection")
        if review not in ("sampled_frames","technical_only","full_review"):errors.append("INSPECTION_SCOPE_REQUIRED")
        findings=event.get("findings")
        strengths=event.get("strengths")
        if not isinstance(findings,list) or not isinstance(strengths,list):errors.append("FINDINGS_AND_STRENGTHS_LIST_REQUIRED")
        else:
            ids=set()
            for item in findings:
                if not isinstance(item,dict):errors.append("INVALID_FINDING");continue
                k=item.get("issue_id")
                if not nonblank(k) or k in ids:errors.append("UNIQUE_ISSUE_ID_REQUIRED")
                else:ids.add(k)
                if item.get("severity") not in SEVERITY or item.get("status") not in ("observed","hypothesis"):errors.append("INVALID_FINDING_STATUS")
                if not all(nonblank(item.get(f)) for f in ("problem","evidence","next_change","verification","cause_key")):errors.append("FINDING_EVIDENCE_REQUIRED")
                t=item.get("at_second")
                if type(t) not in (int,float) or not math.isfinite(t) or t<0:errors.append("INVALID_TIMECODE")
            for item in strengths:
                if not isinstance(item,dict) or not all(nonblank(item.get(f)) for f in ("technique","evidence","scope")):errors.append("STRENGTH_EVIDENCE_REQUIRED")
        if event.get("no_defects_observed") is True and findings:errors.append("CONTRADICTORY_OBSERVATION")
        if event.get("no_defects_observed") is True and review!="full_review":errors.append("PARTIAL_REVIEW_CANNOT_DECLARE_NO_DEFECTS")
    if kind=="resolution_review":
        previous=next((x for x in events if x["event_id"]==event.get("observation_id") and x["kind"]=="observation"),None)
        if previous is None:errors.append("ORIGINAL_OBSERVATION_REQUIRED")
        else:
            if event.get("format")!=previous.get("format"):errors.append("FORMAT_MISMATCH")
            if event.get("baseline_sha256")!=previous.get("video_sha256"):errors.append("BASELINE_MISMATCH")
            if event.get("video_sha256")==event.get("baseline_sha256"):errors.append("CORRECTED_ASSET_MUST_DIFFER")
            if not any(x["issue_id"]==event.get("issue_id") and x["status"]=="observed" for x in previous["findings"]):errors.append("OBSERVED_ISSUE_REQUIRED")
        if event.get("result") not in ("improved","not_improved","inconclusive"):errors.append("INVALID_COMPARISON")
        if event.get("result")=="improved" and not all(event.get(k) is True for k in ("before_after_reviewed","same_target_verified","no_regression_checked")):errors.append("COMPARATIVE_EVIDENCE_REQUIRED")
        if not nonblank(event.get("comparison_evidence")):errors.append("COMPARISON_EVIDENCE_REQUIRED")
    if errors:return events,errors
    payload={k:v for k,v in event.items() if k!="event_id"}
    identity=event_id(payload)
    if any(x["event_id"]==identity for x in events):return events,[]
    return [*events,{**copy.deepcopy(payload),"event_id":identity}],[]
def summarize(events):
    # A later inconclusive or regressed comparison reopens this exact observation.
    latest={}
    for e in events:
        if e["kind"]=="resolution_review":latest[(e["observation_id"],e["issue_id"])]=e
    opened=[]; closed=[]; strengths=[]; hypotheses=[]
    for e in events:
        if e["kind"]!="observation":continue
        for s in e["strengths"]:
            strengths.append({"observation_id":e["event_id"],"video_sha256":e["video_sha256"],"format":e["format"],**s})
        for i in e["findings"]:
            item={"observation_id":e["event_id"],"video_sha256":e["video_sha256"],"format":e["format"],**i}
            if i["status"]=="hypothesis":hypotheses.append(item);continue
            resolution=latest.get((e["event_id"],i["issue_id"]))
            if resolution and resolution["result"]=="improved":closed.append({**item,"resolution_event":resolution["event_id"]})
            else:opened.append(item)
    counts=Counter((x["format"],x["cause_key"]) for x in opened)
    opened.sort(key=lambda x:(-SEVERITY[x["severity"]],-counts[(x["format"],x["cause_key"])],x["observation_id"],x["issue_id"]))
    return {"open_count":len(opened),"resolution_review_improved_count":len(closed),"strengths":strengths,"hypotheses":hypotheses,"next_experiment":opened[0] if opened else None,"resolved":closed,"automatic_rule_promotion":False,"render_authorized":False,"publication_authorized":False,"semantic_compliance_verified":False}
def tests():
    h="a"*64; b="b"*64
    obs={"kind":"observation","video_sha256":h,"format":"cinema_standard","rule_source_commit":"fixture","evidence_ref":"fixture only","auto_approved":False,"publication_authorized":False,"inspection":"sampled_frames","findings":[],"strengths":[{"technique":"readable crop","evidence":"fixture","scope":"single example"}]}
    rows,err=append_event([],obs);assert not err and len(rows)==1
    assert len(append_event(rows,obs)[0])==1
    assert summarize(rows)["next_experiment"] is None
    assert len(summarize(rows)["strengths"])==1
    assert append_event([],dict(obs,no_defects_observed=True))[1]
    obs2={**obs,"findings":[{"issue_id":"title","severity":"major","status":"observed","problem":"clipped text","evidence":"fixture","next_change":"fix layout","verification":"compare glyphs","cause_key":"title_bounds","at_second":1}]}
    rows,err=append_event(rows,obs2);assert not err and summarize(rows)["open_count"]==1
    fix={"kind":"resolution_review","video_sha256":b,"baseline_sha256":h,"format":"cinema_standard","rule_source_commit":"fixture","evidence_ref":"fixture only","auto_approved":False,"publication_authorized":False,"observation_id":rows[-1]["event_id"],"issue_id":"title","result":"improved","comparison_evidence":"fixture comparison","before_after_reviewed":True,"same_target_verified":True,"no_regression_checked":True}
    assert append_event(rows,dict(fix,before_after_reviewed=False))[1]
    assert append_event(rows,dict(fix,video_sha256=h))[1]
    assert append_event(rows,dict(fix,format="cinema_museum"))[1]
    rows,err=append_event(rows,fix);assert not err and summarize(rows)["open_count"]==0 and summarize(rows)["resolution_review_improved_count"]==1
    rows,err=append_event(rows,dict(fix,result="not_improved",comparison_evidence="fixture regression"));assert not err and summarize(rows)["open_count"]==1
    obs3={**obs,"findings":[{**obs2["findings"][0],"status":"hypothesis"}]}
    rows,err=append_event(rows,obs3);assert not err and len(summarize(rows)["hypotheses"])==1 and summarize(rows)["open_count"]==1
    assert append_event(rows,dict(obs,publication_authorized=True))[1]
    assert summarize(rows)["automatic_rule_promotion"] is False
    print("LEARNING_V2_TESTS_PASS 14",flush=True)
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--ledger",type=Path)
    p.add_argument("--event",type=Path)
    p.add_argument("--output",type=Path)
    a=p.parse_args()
    tests()
    if a.ledger:
        rows=json.loads(a.ledger.read_text()) if a.ledger.exists() else []
        if not isinstance(rows,list):raise ValueError("Invalid ledger")
        if a.event:
            rows,err=append_event(rows,json.loads(a.event.read_text()))
            if err:print(json.dumps({"errors":err}));return 2
            tmp=a.ledger.with_suffix(".tmp")
            tmp.write_text(json.dumps(rows,ensure_ascii=False,indent=2)+"\n")
            tmp.replace(a.ledger)
        report=summarize(rows)
        if a.output:a.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
        print("LEARNING_V2_STATE "+json.dumps(report,ensure_ascii=False),flush=True)
    return 0
if __name__=="__main__":sys.exit(main())
