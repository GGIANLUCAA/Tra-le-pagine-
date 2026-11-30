"""Structural Viral First pre-render gate, reusing the V4 benchmark cache.

PASS means the editorial dossier is structurally complete, not that evidence
is independently authenticated, a video is compelling, or publication is allowed.
No network, mutations, spending or automatic rule promotion.
"""
from pathlib import Path
import json

try:
    from .benchmark_context_v1 import context
    from .viral_first_application_v1 import extend_plan, validate_application, brief_context
except ImportError:
    from benchmark_context_v1 import context
    from viral_first_application_v1 import extend_plan, validate_application, brief_context

AREAS = (
    "subject", "first_frame", "hook", "direction_camera", "narrative",
    "audio_voice_music", "duration_pacing", "ending", "cover",
    "title_caption_hashtags", "distribution", "audience_growth",
)
CACHE = Path(__file__).resolve().parents[1] / "research/visionevideo_benchmark_cache_v1.json"


def text(value):
    return isinstance(value, str) and bool(value.strip())


def new_plan():
    return extend_plan({
        "schema": "viral-first-plan-v1", "benchmark_format": "",
        "snapshot_date": "", "selected_topic": "", "audience": "",
        "viewer_promise": "", "payoff": "", "candidates": [],
        "decisions": {key: {"choice": "", "reason": "", "evidence_ids": [],
                            "test": ""} for key in AREAS},
        "measurement": {"metric": "", "comparison": "", "window": ""},
    })


def validate(project, cache):
    if not isinstance(project, dict):
        return ["VIRAL_FIRST_PROJECT_INVALID"]
    errors = []
    plan = project.get("viral_first")
    if not isinstance(plan, dict) or plan.get("schema") != "viral-first-plan-v1":
        return ["VIRAL_FIRST_DOSSIER_REQUIRED"]
    fmt = plan.get("benchmark_format")
    kind = project.get("format")
    compatible = {
        "artvision_cinema": ("cinema_standard", "cinema_museum"),
        "artvision_critico": ("critico_standard", "critico_museum"),
    }
    if not isinstance(kind, str) or not isinstance(fmt, str) or fmt not in compatible.get(kind, ()):
        return ["VIRAL_FIRST_FORMAT_MISMATCH"]
    variant = project.get("artvision_4x1_variant")
    if isinstance(variant, str) and ("museum" in variant.lower() or "standard" in variant.lower()):
        expected = "museum" if "museum" in variant.lower() else "standard"
        if not fmt.endswith("_" + expected):
            return ["VIRAL_FIRST_VARIANT_MISMATCH"]
    try:
        report = context(cache, fmt)
        known = {row["id"] for row in report["hints"]}
        if not known:
            return ["VIRAL_FIRST_BENCHMARK_EMPTY"]
    except (ValueError, KeyError, TypeError, AttributeError):
        return ["VIRAL_FIRST_BENCHMARK_INVALID"]
    if plan.get("snapshot_date") != report["snapshot_date"]:
        errors.append("VIRAL_FIRST_SNAPSHOT_MISMATCH")
    for key in ("selected_topic", "audience", "viewer_promise", "payoff"):
        if not text(plan.get(key)):
            errors.append("VIRAL_FIRST_MISSING_" + key.upper())
    if plan.get("selected_topic") != project.get("topic"):
        errors.append("VIRAL_FIRST_TOPIC_MISMATCH")
    candidates = plan.get("candidates")
    if not isinstance(candidates, list) or len(candidates) < 2:
        errors.append("VIRAL_FIRST_COMPARE_CANDIDATES")
    else:
        names, selected = set(), []
        for row in candidates:
            if not isinstance(row, dict) or not text(row.get("topic")) or not text(row.get("reason")) or type(row.get("selected")) is not bool:
                errors.append("VIRAL_FIRST_CANDIDATE_INVALID")
                continue
            name = row["topic"].strip().casefold()
            if name in names:
                errors.append("VIRAL_FIRST_CANDIDATE_DUPLICATE")
            names.add(name)
            if row["selected"]:
                selected.append(row["topic"])
        if selected != [project.get("topic")]:
            errors.append("VIRAL_FIRST_SELECTION_MISMATCH")
    decisions = plan.get("decisions")
    used = set()
    if not isinstance(decisions, dict):
        return errors + ["VIRAL_FIRST_DECISIONS_REQUIRED"]
    for area in AREAS:
        row = decisions.get(area)
        if not isinstance(row, dict) or not text(row.get("choice")) or not text(row.get("reason")):
            errors.append("VIRAL_FIRST_DECISION_REQUIRED:" + area)
            continue
        ids = row.get("evidence_ids")
        if not isinstance(ids, list) or any(not isinstance(x, str) or x not in known for x in ids):
            errors.append("VIRAL_FIRST_UNKNOWN_EVIDENCE:" + area)
            continue
        used.update(ids)
        if not ids and not text(row.get("test")):
            errors.append("VIRAL_FIRST_UNGROUNDED:" + area)
    if not used:
        errors.append("VIRAL_FIRST_NO_BENCHMARK_LINK")
    measurement = plan.get("measurement")
    if not isinstance(measurement, dict) or any(not text(measurement.get(k)) for k in ("metric", "comparison", "window")):
        errors.append("VIRAL_FIRST_MEASUREMENT_REQUIRED")
    return errors


def check(project, cache_path=CACHE):
    try:
        data = json.loads(Path(cache_path).read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError):
        return ["VIRAL_FIRST_CACHE_UNAVAILABLE"]
    structural_errors = validate(project, data)
    if structural_errors:
        return structural_errors
    return validate_application(project, data)


def decision_context(kind, cache_path=CACHE):
    formats = {"artvision_cinema": ("cinema_standard", "cinema_museum"),
               "artvision_critico": ("critico_standard", "critico_museum")}
    data = json.loads(Path(cache_path).read_text(encoding="utf-8"))
    return {fmt: brief_context(data, fmt) for fmt in formats[kind]}
