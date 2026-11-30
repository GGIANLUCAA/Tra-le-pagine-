"""Apply the existing Viral First evidence to actual editorial decisions."""
try:
    from .benchmark_context_v1 import context
except ImportError:
    from benchmark_context_v1 import context

# Scope is explicit: descriptive evidence supports a hypothesis, never a proof.
# Empty scope means there is no directly relevant benchmark in the current cache.
SCOPE = {
    "subject": ("EP-001", "EP-002", "EP-005", "EP-009", "EP-012", "EP-014"),
    "first_frame": ("EP-011", "EP-015"),
    "hook": ("EP-002", "EP-009", "EP-014"),
    "direction_camera": ("EP-006", "EP-015"),
    "narrative": ("EP-002", "EP-009", "EP-014", "EP-015"),
    "audio_voice_music": ("EP-004", "EP-006"),
    "duration_pacing": ("EP-003", "EP-007", "EP-008", "EP-015"),
    "ending": (),
    "cover": ("EP-011",),
    "title_caption_hashtags": ("EP-005", "EP-010"),
    "distribution": (),
    "audience_growth": ("EP-012", "EP-013", "EP-014"),
}


def text(value):
    return isinstance(value, str) and bool(value.strip())


def brief_context(cache, fmt):
    report = context(cache, fmt)
    hints = {row["id"]: row for row in report["hints"]}
    areas = {}
    for area, ids in SCOPE.items():
        relevant = [hints[i] for i in ids if i in hints]
        areas[area] = {"status": "HYPOTHESIS_ONLY" if relevant else "EVIDENCE_GAP",
                       "observations": relevant}
    return {"format": fmt, "snapshot_date": report["snapshot_date"],
            "areas": areas, "publication_authorized": False}


def extend_plan(plan):
    plan["reason_to_share"] = ""
    plan["opening_alternatives"] = [
        {"first_frame": "", "reason": "", "selected": False},
        {"first_frame": "", "reason": "", "selected": False},
    ]
    for row in plan["decisions"].values():
        row["evidence_limit"] = ""
    plan["measurement"]["variable"] = ""
    return plan


def validate_application(project, cache):
    if not isinstance(project, dict):
        return ["APPLICATION_PROJECT_INVALID"]
    plan = project.get("viral_first")
    if not isinstance(plan, dict):
        return ["APPLICATION_DOSSIER_REQUIRED"]
    try:
        report = brief_context(cache, plan.get("benchmark_format"))
    except (ValueError, KeyError, TypeError, AttributeError):
        return ["APPLICATION_CONTEXT_INVALID"]
    errors = []
    if not text(plan.get("reason_to_share")):
        errors.append("APPLICATION_SHARE_REASON_REQUIRED")
    alternatives = plan.get("opening_alternatives")
    names, chosen = set(), []
    if not isinstance(alternatives, list) or len(alternatives) < 2:
        errors.append("APPLICATION_TWO_OPENINGS_REQUIRED")
    else:
        for alt in alternatives:
            if (not isinstance(alt, dict) or not text(alt.get("first_frame"))
                    or not text(alt.get("reason")) or type(alt.get("selected")) is not bool):
                errors.append("APPLICATION_OPENING_INVALID")
                continue
            name = alt["first_frame"].strip().casefold()
            if name in names:
                errors.append("APPLICATION_OPENING_DUPLICATE")
            names.add(name)
            if alt["selected"]:
                chosen.append(name)
        if len(chosen) != 1:
            errors.append("APPLICATION_OPENING_SELECTION")
    decisions = plan.get("decisions")
    if not isinstance(decisions, dict):
        return errors + ["APPLICATION_DECISIONS_REQUIRED"]
    for area, info in report["areas"].items():
        row = decisions.get(area)
        if not isinstance(row, dict):
            errors.append("APPLICATION_DECISION_MISSING:" + area)
            continue
        ids = row.get("evidence_ids")
        if not isinstance(ids, list) or any(not isinstance(i, str) for i in ids):
            errors.append("APPLICATION_IDS_INVALID:" + area)
            continue
        allowed = {i["id"] for i in info["observations"]}
        if any(i not in allowed for i in ids):
            errors.append("APPLICATION_EVIDENCE_OUT_OF_SCOPE:" + area)
        if ids and not text(row.get("evidence_limit")):
            errors.append("APPLICATION_LIMIT_REQUIRED:" + area)
        if not ids and not text(row.get("test")):
            errors.append("APPLICATION_HYPOTHESIS_TEST_REQUIRED:" + area)
        if area == "subject" and not ids:
            errors.append("APPLICATION_SUBJECT_EVIDENCE_REQUIRED")
    first = decisions.get("first_frame")
    if len(chosen) == 1 and (not isinstance(first, dict) or not text(first.get("choice"))
                             or first["choice"].strip().casefold() != chosen[0]):
        errors.append("APPLICATION_OPENING_DECISION_MISMATCH")
    measurement = plan.get("measurement")
    if not isinstance(measurement, dict) or not text(measurement.get("variable")):
        errors.append("APPLICATION_TEST_VARIABLE_REQUIRED")
    return errors
