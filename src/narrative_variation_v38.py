"""V38 creative preflight: diagnose avoidable repetition, never prescribe an artistic quota.

Runs entirely offline with no media-provider calls. An observation is not a veto,
a license, a verdict on beauty, or an authorization to publish.
"""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
import math


# Timing drivers are editorial constraints, never a fixed number of pictures,
# seconds or cuts. New formats keep their identity and supply their own rules.
PROFILES = {
    "artvision_critico": ("narrated", "frase e dettaglio pittorico", "single_work"),
    "artvision_cinema": ("music", "percorso nell'opera e frase musicale", "single_work"),
    "artvision_enigma": ("music", "indizi verificabili e rivelazione", "single_work"),
    "artvision_4x1": (None, "regole della singola variante 4x1", "single_work"),
    "artist_portrait": ("music", "scoperte fra opere e frase musicale", "multi_work"),
    "libri": ("narrated", "frase, azione e conseguenza nel racconto", "story"),
    "controluce": ("narrated", "fatti e fonti del racconto", "story"),
    "giuliano": ("narrated", "domanda fattuale, prove e risposta", "story"),
    "documentario": ("narrated", "fatti, spiegazione e prova visiva", "story"),
    "storia_rivive": ("silent", "gesto autentico e fasi V70/V91/V94/V96/V99/V323", "story"),
    "cinema_reale": ("silent", "azione e suono delle riprese autentiche", "story"),
    "wow_lab": (None, "ipotesi e confronto isolato dell'esperimento", "story"),
    "visual_music": ("music", "eventi musicali reali e trasformazioni leggibili", "story"),
    "hyperlumen": ("music", "eventi musicali reali e forma", "story"),
}


def _design(project):
    editorial = project.get("editorial_plan")
    return editorial.get("narrative_design") if isinstance(editorial, dict) else None


def _required_text(row, key):
    value = row.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Regia adattiva: manca " + key)
    return value.strip()


def _ids(value, label):
    if (not isinstance(value, list) or not value
            or any(not isinstance(x, str) or not x.strip() for x in value)
            or len(set(value)) != len(value)):
        raise ValueError("Regia adattiva: elenco non valido: " + label)
    return list(value)


def compose(project):
    """Compile annotated visual choices into an ordered, renderable storyboard.

    Explicit opt-in only. Meanings, visible evidence and emotional intentions
    come from the editor inspecting real sources, not inferred image contents.
    All essential choices survive; alternatives fill uncovered narrative needs.
    Missing coverage blocks compilation instead of silently reducing content.
    Legacy recipes are returned to their existing pipelines unchanged.
    """
    design = _design(project)
    if not isinstance(design, dict) or not design.get("direction_mode"):
        return None
    if design["direction_mode"] != "adaptive-v1":
        raise ValueError("Regia adattiva: direction_mode sconosciuto")
    kind = project.get("format") or ("artist_portrait" if project.get("schema") == "artist-portrait-v1" else "other")
    default_audio, driver, scope = PROFILES.get(kind, (None, None, "story"))
    if driver is None:
        custom = design.get("format_direction")
        if not isinstance(custom, dict):
            raise ValueError("Nuovo format: dichiarare format_direction e regole proprie")
        driver = _required_text(custom, "timing_driver")
        _required_text(custom, "governing_rules")
    audio = design.get("audio_mode", default_audio)
    if audio not in ("narrated", "music", "silent"):
        raise ValueError("Regia adattiva: dichiarare audio_mode della variante")
    contract = project.get("editorial_contract")
    declared_voice = contract.get("narrated") if isinstance(contract, dict) else project.get("narrated")
    if type(declared_voice) is bool and (audio == "narrated") != declared_voice:
        raise ValueError("Regia adattiva: audio_mode cambia la presenza della voce richiesta")
    if default_audio in ("narrated", "silent") and audio != default_audio:
        raise ValueError("Regia adattiva: audio_mode incompatibile con le regole del format")
    if project.get("schema") == "artist-portrait-v1" and audio == "narrated":
        raise ValueError("Il renderer ritratto musicale non supporta il parlato")
    intent = design.get("emotional_intent")
    if not isinstance(intent, dict):
        raise ValueError("Regia adattiva: definire emotional_intent specifico del soggetto")
    for key in ("viewer_promise", "opening", "development", "ending", "style"):
        _required_text(intent, key)
    for key in ("image_count_reason", "pace_reason"):
        _required_text(design, key)
    beats = design.get("story_beats")
    if not isinstance(beats, list) or not beats:
        raise ValueError("Regia adattiva: story_beats non compilati")
    beat_ids = []
    for beat in beats:
        if not isinstance(beat, dict):
            raise ValueError("Regia adattiva: beat deve essere un oggetto")
        bid = _required_text(beat, "id")
        if bid in beat_ids:
            raise ValueError("Regia adattiva: beat duplicato: " + bid)
        beat_ids.append(bid)
        for key in ("meaning", "emotion", "transition_reason"):
            _required_text(beat, key)
        _ids(beat.get("visual_needs"), "visual_needs " + bid)
        if audio == "narrated":
            _required_text(beat, "narration_anchor")
    # The first and last beats need a specific function; their number and the
    # length of the development remain entirely content-dependent.
    def has_role(beat, role):
        roles = beat.get("roles")
        return role in roles if isinstance(roles, list) else beat.get("role") == role
    if not has_role(beats[0], "opening") or not has_role(beats[-1], "ending"):
        raise ValueError("Regia adattiva: indicare apertura e conclusione nei beat estremi")
    raw_assets = project.get("assets")
    if not isinstance(raw_assets, list):
        raise ValueError("Regia adattiva: fonti visive mancanti")
    assets = {}
    for asset in raw_assets:
        if not isinstance(asset, dict):
            raise ValueError("Regia adattiva: asset non valido")
        aid = _required_text(asset, "id")
        if aid in assets:
            raise ValueError("Regia adattiva: asset duplicato: " + aid)
        assets[aid] = asset
    options = design.get("visual_options")
    if not isinstance(options, list) or not options:
        raise ValueError("Regia adattiva: annotare le immagini realmente disponibili")
    bybeat = {bid: [] for bid in beat_ids}
    seen = set()
    for option in options:
        if not isinstance(option, dict):
            raise ValueError("Regia adattiva: opzione visiva non valida")
        oid = _required_text(option, "id")
        if oid in seen or option.get("beat_id") not in bybeat:
            raise ValueError("Regia adattiva: opzione duplicata o beat inesistente: " + oid)
        seen.add(oid)
        for key in ("visible_evidence", "selection_reason"):
            _required_text(option, key)
        if option.get("priority") not in ("essential", "alternative"):
            raise ValueError("Regia adattiva: priorità essential/alternative richiesta")
        covers = _ids(option.get("covers"), "covers " + oid)
        beat = beats[beat_ids.index(option["beat_id"])]
        if not set(covers) <= set(beat["visual_needs"]):
            raise ValueError("Regia adattiva: esigenza visiva inesistente: " + oid)
        shot = option.get("shot")
        if not isinstance(shot, dict) or shot.get("asset_id") not in assets:
            raise ValueError("Regia adattiva: BLOCKED_SOURCE per " + oid)
        source = assets[shot["asset_id"]]
        if source.get("role") in ("voice", "music", "other"):
            raise ValueError("Regia adattiva: la fonte scelta non è un materiale visivo")
        if shot.get("beat_id", option["beat_id"]) != option["beat_id"]:
            raise ValueError("Regia adattiva: shot associato a un altro beat")
        if audio == "narrated" and shot.get("narration_anchor", beat["narration_anchor"]) != beat["narration_anchor"]:
            raise ValueError("Regia adattiva: immagine associata a un'altra frase")
        # Preserve all authored timing; no retiming, shortening or speech synthesis.
        duration = shot.get("seconds", shot.get("duration"))
        frames = shot.get("frames")
        if duration is not None and (type(duration) not in (int, float) or not math.isfinite(duration) or duration <= 0):
            raise ValueError("Regia adattiva: durata proposta non valida")
        if frames is not None and (type(frames) is not int or frames < 2):
            raise ValueError("Regia adattiva: frame proposti non validi")
        bybeat[option["beat_id"]].append(option)
    chosen, selection, transitions = [], [], []
    previous_asset = None
    for beat in beats:
        pool = bybeat[beat["id"]]
        selected = [x for x in pool if x["priority"] == "essential"]
        covered = {need for x in selected for need in x["covers"]}
        missing = set(beat["visual_needs"]) - covered
        while missing:
            candidates = [x for x in pool if x not in selected and missing.intersection(x["covers"])]
            if not candidates:
                raise ValueError("Regia adattiva: BLOCKED_COVERAGE " + beat["id"] + ": " + ", ".join(sorted(missing)))
            used = {x["shot"]["asset_id"] for x in selected}
            best = max(candidates, key=lambda x: (len(missing.intersection(x["covers"])),
                x["shot"]["asset_id"] not in used,
                x["shot"]["asset_id"] != previous_asset))
            selected.append(best)
            missing.difference_update(best["covers"])
        # Keep the editor's order within each beat, including retained essentials.
        selected_ids = {x["id"] for x in selected}
        for option in pool:
            if option["id"] not in selected_ids:
                selection.append({"id": option["id"], "selected": False,
                    "reason": "Alternativa non necessaria alla copertura di questo beat"})
                continue
            shot = deepcopy(option["shot"])
            shot["beat_id"] = beat["id"]
            shot["direction_choice_id"] = option["id"]
            shot.setdefault("description", option["visible_evidence"])
            shot.setdefault("reason", option["selection_reason"])
            shot.setdefault("purpose", option["selection_reason"])
            if audio == "narrated":
                shot["narration_anchor"] = beat["narration_anchor"]
            chosen.append(shot)
            transitions.append({"shot": len(chosen), "beat_id": beat["id"],
                "from_asset": previous_asset, "to_asset": shot["asset_id"],
                "reason": beat["transition_reason"], "emotion_intended": beat["emotion"]})
            previous_asset = shot["asset_id"]
            selection.append({"id": option["id"], "selected": True, "priority": option["priority"],
                "covers": option["covers"], "reason": option["selection_reason"],
                "visible_evidence": option["visible_evidence"]})
    if scope == "single_work":
        works = {assets[x["asset_id"]].get("work_id") or x["asset_id"] for x in chosen}
        if len(works) > 1:
            raise ValueError("Regia adattiva: più opere nel profilo dedicato a una singola opera")
    observed = {x["asset_id"] for x in chosen}
    return {"schema": "adaptive-direction-v1", "format": kind, "audio_mode": audio,
        "timing_driver": driver, "content_scope": scope, "emotional_intent": deepcopy(intent),
        "shots": chosen, "selections": selection, "transitions": transitions,
        "scene_count_observed": len(chosen), "distinct_assets_observed": len(observed),
        "essential_choices_retained": sum(x["priority"] == "essential" for x in options),
        "timing_verified": False, "semantic_alignment_verified": False,
        "automatic_artistic_approval": False, "fixed_image_count_or_duration": False,
        "evidence_basis": "Annotazioni editoriali delle fonti; nessuna analisi automatica dei pixel o dell'audio",
        "needs_real_video_and_listening_review": True}


def materialize_direction(project):
    """Return a separate editable recipe; never mutate a source plan or master."""
    result = compose(project)
    copy = deepcopy(project)
    if result is not None:
        field = "shots" if project.get("schema") == "artist-portrait-v1" else "scenes"
        copy[field] = result["shots"]
    return copy, result


def ensure_materialized(project):
    """Prevent planning-only changes from being presented as rendered direction."""
    result = compose(project)
    if result is not None:
        field = "shots" if project.get("schema") == "artist-portrait-v1" else "scenes"
        if project.get(field) != result["shots"]:
            raise ValueError("Regia adattiva: storyboard diverso dal piano; materializzare e revisionare la nuova ricetta")
    return result


def _txt(value):
    return " ".join(str(value or "").split()).casefold()


def _finding(code, message, scenes=None):
    return {"code": code, "message": message,
            "scenes": list(scenes or ()), "level": "review"}


def inspect(project):
    """Assess narrative planning and scene repetition; never impose durations/counts.

    Fields are deliberately optional for legacy recipes. A repeated image is
    not inherently bad: the same illustration can serve multiple distinct beats.
    """
    raw_plan = project.get("editorial_plan")
    design = raw_plan.get("narrative_design") if isinstance(raw_plan, dict) else None
    scenes = project.get("scenes") or []
    if not isinstance(scenes, list):
        scenes = []
    findings = []
    beats = []

    if isinstance(design, dict):
        raw = design.get("story_beats")
        if isinstance(raw, list):
            beats = raw
        if beats and not design.get("distinct_visual_needs"):
            findings.append(_finding("VISUAL_NEEDS_NOT_PLANNED",
                "Beat narrativi presenti, ma le esigenze visuali distinte non sono state registrate."))
        if len(scenes) > 1 and not _txt(design.get("image_count_reason")):
            findings.append(_finding("VISUAL_COUNT_NOT_MOTIVATED",
                "Motivare la quantità di immagini con cambi effettivi del racconto, non con un numero fisso."))
        if len(scenes) > 1 and not _txt(design.get("pace_reason")):
            findings.append(_finding("RHYTHM_NOT_MOTIVATED",
                "Motivare il ritmo a partire da voce, significato ed emozioni, non dal video di riferimento."))
        if (design.get("reference_id") == "time_machine_20261026"
                and design.get("do_not_copy_reference_parameters") is False):
            findings.append(_finding("REFERENCE_TEMPLATE_RISK",
                "Il riferimento positivo non autorizza a replicare durata, immagini o regia."))
    elif scenes and project.get("editorial_contract"):
        findings.append(_finding("V38_PLAN_MISSING",
            "Piano narrative_design non disponibile: descrivere beat e bisogni visivi se applicabile."))

    for idx, (left, right) in enumerate(zip(scenes, scenes[1:]), start=2):
        if not isinstance(left, dict) or not isinstance(right, dict):
            continue
        same_asset = _txt(left.get("asset_id")) and _txt(left.get("asset_id")) == _txt(right.get("asset_id"))
        same_description = _txt(left.get("description")) and _txt(left.get("description")) == _txt(right.get("description"))
        same_reason = _txt(left.get("reason")) and _txt(left.get("reason")) == _txt(right.get("reason"))
        justified = _txt(right.get("reuse_reason")) or _txt(right.get("camera_reason"))
        if same_asset and same_description and same_reason and not justified:
            findings.append(_finding("DUPLICATE_SHOT_WITHOUT_REASON",
                "Due scene consecutive riusano asset, soggetto e motivazione senza una ragione distinta.",
                [idx - 1, idx]))

    # Optional camera data: warn only when all movements in a consecutive sequence
    # repeat identically without ANY camera-specific explanation. This is advisory:
    # a steady visual style can be the correct choice for a contemplative story.
    camera_run = []
    last = None
    for idx, scene in enumerate(scenes, start=1):
        if not isinstance(scene, dict):
            camera_run = []
            last = None
            continue
        move = _txt(scene.get("camera") or scene.get("camera_move"))
        justified = _txt(scene.get("camera_reason"))
        if not move or justified:
            camera_run = []
            last = None
            continue
        if move != last:
            if len(camera_run) >= 3:
                findings.append(_finding("REPEATED_CAMERA_UNEXPLAINED",
                    "Movimento della camera ripetuto in una sequenza: confermare che sia coerente con la storia.",
                    camera_run))
            camera_run = [idx]
        else:
            camera_run.append(idx)
        last = move
    if len(camera_run) >= 3:
        findings.append(_finding("REPEATED_CAMERA_UNEXPLAINED",
            "Movimento della camera ripetuto in una sequenza: confermare che sia coerente con la storia.",
            camera_run))

    distinct_assets = {
        _txt(x.get("asset_id")) for x in scenes if isinstance(x, dict) and _txt(x.get("asset_id"))
    }
    code_counts = Counter(x["code"] for x in findings)
    return {
        "schema": "narrative-variation-review-v38",
        "scene_count_observed": len(scenes),
        "distinct_visual_asset_ids_observed": len(distinct_assets),
        "story_beats_recorded": len(beats),
        "findings": findings,
        "finding_counts": dict(code_counts),
        "needs_creative_review": bool(findings),
        "automatic_artistic_approval": False,
        "hardcoded_target_duration_or_image_count": False,
        "note": "Numeri osservati, non target. Il controllo suggerisce revisioni, non certifica qualità o diritti."
    }
