"""Offline direction compiles source choices; it cannot measure emotion."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from src.narrative_variation_v38 import compose, materialize_direction, ensure_materialized
from src.cinematic_director_v23 import plan, export_plan

ROOT = Path(__file__).resolve().parents[1]


def project(kind="artist_portrait", count=6):
    assets = [{"id": "a" + str(i), "role": "visual"} for i in range(count)]
    beats, options = [], []
    for i in range(count):
        bid, aid = "beat" + str(i), assets[i]["id"]
        beats.append({"id": bid, "role": "opening" if i == 0 else "ending" if i == count-1 else "development",
            "meaning": "Specific observation " + str(i), "emotion": "A discovery " + str(i),
            "visual_needs": ["need" + str(i)], "transition_reason": "Follow the actual gesture " + str(i),
            "narration_anchor": "Sentence " + str(i)})
        options.append({"id": "choice" + str(i), "beat_id": bid, "covers": ["need" + str(i)],
            "visible_evidence": "A documented detail " + str(i), "selection_reason": "Adds a new meaning " + str(i),
            "priority": "essential", "shot": {"asset_id": aid, "frames": 71 + i, "caption": "", "crop": [0, 0, 1, 1]}})
    return {"format": kind, "assets": assets, "editorial_plan": {"narrative_design": {
        "direction_mode": "adaptive-v1", "audio_mode": "narrated" if kind == "libri" else "music",
        "emotional_intent": {"viewer_promise": "Discover a visible relationship", "opening": "Curiosity about a person",
            "development": "Discover gestures and their context", "ending": "Recognize the relationship", "style": "Quiet, legible, specific to this work"},
        "story_beats": beats, "visual_options": options,
        "image_count_reason": "Every source supplies a distinct observation", "pace_reason": "Proposed reading time for each gesture"}}}


def design(p):
    return p["editorial_plan"]["narrative_design"]


class AdaptiveDirectionTests(unittest.TestCase):
    def test_rich_portrait_keeps_all_six_essential_sources_and_authored_times(self):
        p = project()
        before = copy.deepcopy(p)
        result = compose(p)
        self.assertEqual(result["distinct_assets_observed"], 6)
        self.assertEqual(result["essential_choices_retained"], 6)
        self.assertEqual([x["frames"] for x in result["shots"]], list(range(71, 77)))
        self.assertEqual(p, before)
        self.assertFalse(result["fixed_image_count_or_duration"])
        self.assertFalse(result["automatic_artistic_approval"])

    def test_many_sources_are_valid_without_a_quota(self):
        result = compose(project(count=27))
        self.assertEqual(result["distinct_assets_observed"], 27)

    def test_one_continuous_view_can_supply_both_opening_and_ending(self):
        p = project(count=1)
        design(p)["story_beats"][0]["roles"] = ["opening", "ending"]
        result = compose(p)
        self.assertEqual(result["scene_count_observed"], 1)
        self.assertEqual(result["distinct_assets_observed"], 1)
        self.assertFalse(result["fixed_image_count_or_duration"])

    def test_alternatives_fill_a_gap_preferring_a_new_source_when_equally_relevant(self):
        p = project(count=2)
        first = design(p)["story_beats"][0]
        first["visual_needs"].append("context")
        base = design(p)["visual_options"][0]
        for oid, aid in (("same", "a0"), ("context", "a1")):
            alternative = copy.deepcopy(base)
            alternative.update(id=oid, covers=["context"], priority="alternative")
            alternative["shot"]["asset_id"] = aid
            design(p)["visual_options"].append(alternative)
        result = compose(p)
        self.assertEqual([x["direction_choice_id"] for x in result["shots"]], ["choice0", "context", "choice1"])
        self.assertFalse(next(x for x in result["selections"] if x["id"] == "same")["selected"])

    def test_uncovered_meaning_is_blocked_instead_of_reducing_content(self):
        p = project()
        design(p)["story_beats"][2]["visual_needs"].append("missing historical context")
        with self.assertRaisesRegex(ValueError, "BLOCKED_COVERAGE"):
            compose(p)

    def test_missing_source_is_not_replaced_or_invented(self):
        p = project()
        design(p)["visual_options"][0]["shot"]["asset_id"] = "imaginary"
        with self.assertRaisesRegex(ValueError, "BLOCKED_SOURCE"):
            compose(p)

    def test_narrated_plan_keeps_phrase_and_never_claims_measured_sync(self):
        p = project("libri")
        p["editorial_contract"] = {"narrated": True, "voice": "approved voice"}
        result = compose(p)
        self.assertEqual(result["shots"][3]["narration_anchor"], "Sentence 3")
        self.assertFalse(result["timing_verified"])
        self.assertFalse(result["semantic_alignment_verified"])
        self.assertEqual(p["editorial_contract"]["voice"], "approved voice")
        del design(p)["story_beats"][3]["narration_anchor"]
        with self.assertRaisesRegex(ValueError, "narration_anchor"):
            compose(p)

    def test_voice_cannot_be_removed_by_music_profile(self):
        p = project("libri")
        p["editorial_contract"] = {"narrated": True}
        design(p)["audio_mode"] = "music"
        with self.assertRaisesRegex(ValueError, "voce richiesta"):
            compose(p)

    def test_single_work_cannot_silently_become_a_multi_work_montage(self):
        p = project("artvision_cinema")
        with self.assertRaisesRegex(ValueError, "singola opera"):
            compose(p)
        for asset in p["assets"]:
            asset["work_id"] = "same painting; different documented source images"
        self.assertEqual(compose(p)["content_scope"], "single_work")

    def test_historical_and_real_footage_keep_their_own_identity_and_timing_driver(self):
        for kind in ("storia_rivive", "cinema_reale"):
            p = project(kind)
            design(p)["audio_mode"] = "silent"
            result = plan(p)
            self.assertEqual(result["format"], kind)
            self.assertEqual(result["adaptive_direction"]["audio_mode"], "silent")
            self.assertEqual(result["adaptive_direction"]["format"], kind)
        self.assertIn("V323", plan(dict(p, format="storia_rivive"))["adaptive_direction"]["timing_driver"])

    def test_future_project_needs_its_own_explicit_rules_and_retains_its_name(self):
        p = project("future_cinema_series")
        with self.assertRaisesRegex(ValueError, "format_direction"):
            compose(p)
        design(p)["format_direction"] = {"timing_driver": "Actual movements of this subject", "governing_rules": "docs/FUTURE_SERIES.md"}
        self.assertEqual(plan(p)["format"], "future_cinema_series")

    def test_no_silent_storyboard_drift_after_materializing(self):
        p = project()
        materialized, result = materialize_direction(p)
        self.assertNotIn("scenes", p)
        self.assertEqual(ensure_materialized(materialized), result)
        materialized["scenes"][1]["asset_id"] = "a0"
        with self.assertRaisesRegex(ValueError, "storyboard diverso"):
            ensure_materialized(materialized)

    def test_reused_essential_image_is_allowed_for_a_distinct_meaning(self):
        p = project()
        for option in design(p)["visual_options"]:
            option["shot"]["asset_id"] = "a0"
        result = compose(p)
        self.assertEqual(len(result["shots"]), 6)
        self.assertEqual(result["distinct_assets_observed"], 1)

    def test_nonfinite_timing_and_mismatched_cue_rejected(self):
        p = project("libri")
        design(p)["visual_options"][0]["shot"]["seconds"] = float("nan")
        with self.assertRaisesRegex(ValueError, "durata proposta"):
            compose(p)
        design(p)["visual_options"][0]["shot"].pop("seconds")
        design(p)["visual_options"][0]["shot"]["narration_anchor"] = "A different sentence"
        with self.assertRaisesRegex(ValueError, "altra frase"):
            compose(p)

    def test_legacy_plan_keeps_its_existing_path(self):
        p = {"format": "libri", "scenes": [{"asset_id": "legacy"}]}
        self.assertIsNone(compose(p))
        self.assertEqual(materialize_direction(p), (p, None))

    def test_android_export_shows_real_choices_and_escapes_source_annotations(self):
        p = project()
        design(p)["visual_options"][0]["visible_evidence"] = '<script>bad()</script>'
        with tempfile.TemporaryDirectory() as folder:
            export_plan(plan(p), folder)
            html = (Path(folder) / "REGIA_ANDROID.html").read_text()
            self.assertIn('name="viewport"', html)
            self.assertIn("&lt;script&gt;", html)
            self.assertNotIn("<script>", html)
            self.assertFalse(list(Path(folder).glob("*.mp4")))
            exported = json.loads((Path(folder) / "ADAPTIVE_DIRECTION.json").read_text())
            self.assertEqual(exported["essential_choices_retained"], 6)

    def test_cli_materializes_a_new_recipe_offline_without_changing_source(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "source.json"
            target = Path(folder) / "directed.json"
            source.write_text(json.dumps(project()))
            before = hashlib.sha256(source.read_bytes()).hexdigest()
            command = [sys.executable, "src/video_director_v13.py", "compose-direction", "--project", str(source), "--out", str(target)]
            done = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=20)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(len(json.loads(target.read_text())["scenes"]), 6)
            self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), before)
            again = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=20)
            self.assertNotEqual(again.returncode, 0)
            self.assertFalse(list(Path(folder).glob("*.mp4")))


if __name__ == "__main__":
    unittest.main()
