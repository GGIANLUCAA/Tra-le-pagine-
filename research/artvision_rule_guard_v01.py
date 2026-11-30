#!/usr/bin/env python3
"""Diagnostic rule-source freshness guard. Not a semantic compliance engine."""
import hashlib
import json
import pathlib
import subprocess
import sys

SOURCES = {
    "AGENTS.md": "69aa2c720d57e7d559cba2869d5ab3a80762095b",
    "START_HERE_GPT.md": "2599bb3f31751d0cbb74ac732abbe9c8c932a359",
    "docs/REGOLE_ATTIVE.md": "79402379d2461d338e49d09cf66f70d33d8a417d",
    "config/editorial_rules.json": "9714a558511151479949eb656b11136b781b5336",
    "docs/AUDIO_SOCIAL_QUALITY_RIGHTS_20261126.md": "77e91bb55cd183611118d1065796ee92f0b01576",
}
# Reviewed source references, not replacements for the full source documents.
RULES = [
    {"id":"R-AUDIO-20261126","source":"docs/AUDIO_SOCIAL_QUALITY_RIGHTS_20261126.md","scope":"all social exports","markers":["Quarantena precauzionale","Ascolto integrale"],"check":"Track-specific rights, quarantine, listening and preflight; never infer clearance."},
    {"id":"R-PUBLISH-20261126","source":"AGENTS.md","scope":"all social","markers":["PUBBLICAZIONE SOLO SU RICHIESTA","sospendere qualsiasi programmazione o pubblicazione social autonoma"],"check":"No autonomous publication."},
    {"id":"R-TITLE-V356","source":"docs/REGOLE_ATTIVE.md","scope":"ArtVision titles","markers":["V356","12%","76,5%"],"check":"Rendered glyph bounds and mobile legibility, intro/outro and covers."},
    {"id":"R-VOICE-V349","source":"docs/REGOLE_ATTIVE.md","scope":"new Critico d'Arte","markers":["V349","Marco Romeo","−16 LUFS"],"check":"Latest approved voice and intelligibility; preserve approved masters."},
    {"id":"R-FINALE-V345","source":"docs/REGOLE_ATTIVE.md","scope":"Critico d'Arte","markers":["V345","Titolo finale obbligatorio"],"check":"Same title style at end, artwork stays visible; real visual and audio review."},
    {"id":"R-SOURCE-V357","source":"docs/REGOLE_ATTIVE.md","scope":"ArtVision sources","markers":["V357","SHA256","due vie lecite realmente indipendenti"],"check":"Authentic original, provenance, image quality and rights; bounded retries."},
    {"id":"R-OWNER-20261122","source":"docs/REGOLE_ATTIVE.md","scope":"editorial workflow","markers":["TECH_QA_PASS_DEFAULT_ACCEPTED","OWNER_EXPLICITLY_APPROVED","OWNER_DEFECT_REPORTED"],"check":"Keep tacit acceptance, explicit approval, defects and publishing authority separate."},
    {"id":"R-END-TO-END-20261130","source":"docs/REGOLE_ATTIVE.md","scope":"new ArtVision production","markers":["PRODUZIONE VIDEO END-TO-END IN UN SOLO COMANDO","sottotitoli IT/EN separati","non ripetere POST TTS"],"check":"Complete authorized stages; exact evidence; resume without repeated TTS or render; keep HOLD on missing authorization or evidence."},
    {"id":"R-MUSIC-SEMANTIC-20261130","source":"docs/AUDIO_SOCIAL_QUALITY_RIGHTS_20261126.md","scope":"future Critico","markers":["confrontare almeno tre brani pertinenti","Non rifare questo master"],"check":"Compare three relevant recordings; verify semantic fit, rights and actual listening; preserve Cordelia."},
    {"id":"R-LEARNING-LEGACY-20261130","source":"AGENTS.md","scope":"social learning","markers":["CAMPIONE LEGACY ESCLUSO DALL'APPRENDIMENTO","Prima di 30 nuovi Reel conformi"],"check":"Legacy excluded from strategic learning; retain history; evidence-based hypotheses only."},
    {"id":"R-VIRAL-FIRST-20261130","source":"docs/REGOLE_ATTIVE.md","scope":"new social ArtVision","markers":["VIRAL FIRST / SOCIAL WOW","REVERSE ENGINEERING 360°"],"check":"Benchmark grounded plan and verified release; no guarantees or copying."},
    {"id":"R-FACEBOOK-V3-20261129","source":"AGENTS.md","scope":"explicitly authorized Facebook publication","markers":["FACEBOOK REELS V3, AUDIT COMPLETO E PROCEDURA VERIFICATA","Ogni incertezza: HOLD, niente retry cieco"],"check":"Exact export and native readback; no automatic publication or blind retries."},
    {"id":"R-RESOURCE-REUSE-20261130","source":"AGENTS.md","scope":"all authorized production and diagnostics","markers":["riuso risorse e controllo costi","nessuna nuova spesa o sottoscrizione senza autorizzazione specifica","Qualità, sicurezza, licenze e gate di pubblicazione restano invariati"],"check":"Reuse authorized resources, verify effective cost and quota, prevent duplicate render/TTS/transfers/analysis, no secret extraction or permission expansion."},
]
CONFLICTS = [{"id":"C-VOICE-LEGACY","older_source":"START_HERE_GPT.md","older_marker":"Gacrux","governing_source":"docs/REGOLE_ATTIVE.md","governing_markers":["V349","Marco Romeo"],"resolution":"For new Critico follow latest specific approved voice directive V349; no alteration to approved old masters. Re-review if source changes."}]

def git(*args):
    return subprocess.check_output(["git",*args],stderr=subprocess.PIPE)

def inspect(sources, expected=SOURCES):
    missing=sorted(set(expected)-set(sources))
    changed=sorted(k for k in expected if k in sources and sources[k]["blob"]!=expected[k])
    missing_markers=[]
    for rule in RULES:
        if rule["source"] not in sources:
            continue
        for marker in rule["markers"]:
            if marker not in sources[rule["source"]]["text"]:
                missing_markers.append({"rule_id":rule["id"],"marker":marker})
    conflicts=[]
    for conflict in CONFLICTS:
        old=sources.get(conflict["older_source"],{}).get("text","")
        new=sources.get(conflict["governing_source"],{}).get("text","")
        if conflict["older_marker"] in old and all(m in new for m in conflict["governing_markers"]):
            conflicts.append(conflict)
    return {"status":"RULE_SOURCE_REVIEW_REQUIRED" if missing or changed or missing_markers else "KNOWN_RULE_SOURCES_PINNED",
            "missing_sources":missing,"changed_sources":changed,"missing_markers":missing_markers,
            "known_conflicts":conflicts,"rule_checks":RULES,
            "production_or_render_authorized":False,"semantic_compliance_verified":False,
            "note":"Source hashes and selected markers only. Read full current canonical sources, resolve scope and precedence, then attach operation-specific evidence. New or contradictory rules block dependent execution, not read-only analysis."}

def self_test():
    sample={k:{"blob":v,"text":" ".join(m for r in RULES if r["source"]==k for m in r["markers"])} for k,v in SOURCES.items()}
    sample["START_HERE_GPT.md"]["text"]+=" Gacrux"
    assert inspect(sample)["status"]=="KNOWN_RULE_SOURCES_PINNED"
    assert len(inspect(sample)["known_conflicts"])==1
    assert inspect(sample)["production_or_render_authorized"] is False
    assert inspect({k:v for k,v in sample.items() if k!="AGENTS.md"})["status"]=="RULE_SOURCE_REVIEW_REQUIRED"
    changed={**sample,"AGENTS.md":{**sample["AGENTS.md"],"blob":"new"}}
    assert inspect(changed)["status"]=="RULE_SOURCE_REVIEW_REQUIRED"
    empty={**sample,"docs/REGOLE_ATTIVE.md":{**sample["docs/REGOLE_ATTIVE.md"],"text":""}}
    assert inspect(empty)["missing_markers"]
    print("RULE_GUARD_TESTS_PASS 6",flush=True)

def main():
    self_test()
    ref=sys.argv[1]
    out=pathlib.Path(sys.argv[2])
    source_commit=git("rev-parse",ref).decode().strip()
    sources={}
    for path in SOURCES:
        try:
            raw=git("show",source_commit+":"+path)
            sources[path]={"blob":git("rev-parse",source_commit+":"+path).decode().strip(),"text":raw.decode("utf-8"),"sha256":hashlib.sha256(raw).hexdigest()}
        except (subprocess.CalledProcessError,UnicodeDecodeError):
            continue
    report=inspect(sources)
    report.update(schema="artvision-rule-source-guard-v01",source_commit=source_commit,sources={k:{a:b for a,b in v.items() if a!="text"} for k,v in sources.items()})
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(report,indent=2,ensure_ascii=False,sort_keys=True)+"\n",encoding="utf-8")
    print("RULE_GUARD "+json.dumps({"status":report["status"],"source_commit":source_commit,"sources":len(sources),"missing":report["missing_sources"],"changed":report["changed_sources"],"missing_markers":report["missing_markers"],"known_conflicts":[c["id"] for c in report["known_conflicts"]],"semantic_compliance_verified":False}),flush=True)
    # Diagnostic caller may continue read-only; future side-effecting callers must fail closed.
    return 0 if report["status"]=="KNOWN_RULE_SOURCES_PINNED" else 2
if __name__=="__main__":
    sys.exit(main())
