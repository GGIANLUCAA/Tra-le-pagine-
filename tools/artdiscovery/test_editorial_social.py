import unittest

import editorial
import social


class EditorialSocialTests(unittest.TestCase):
    def test_artistic_rank_does_not_use_social_proxy(self):
        rows = [dict(id=str(n), aesthetic_raw=n, originality=n, composition=n,
                     emotion_proxy=n, social_proxy=100 - n) for n in range(5)]
        scores = editorial.artwork_score(rows)
        self.assertEqual((scores["0"], scores["4"]), (0, 1))
        self.assertEqual(editorial.artwork_score(rows[:4]), {})

    def test_corroboration_requires_both_evidence_types(self):
        row = dict(discovery_queries=[{"genre": "surreale"}, {"genre": "paesaggi"}],
                   subject_tags=["donne", "paesaggio"], mood_tags=["poetico"])
        self.assertEqual(editorial.corroborated_genres(row), ["paesaggi"])

    def test_approval_is_bound_to_exact_preview(self):
        digest = "f" * 64
        row = dict(id="1", preview_sha256=digest, download_allowed=True,
                   rights_evidence="CC0 source", analysis_status="VISUAL_V2_UNCALIBRATED")
        decision = {"1": dict(decision="approved", preview_sha256=digest,
                              reviewer="Test reviewer", rights_ref="test/1")}
        self.assertTrue(editorial.approved(row, decision))
        self.assertFalse(editorial.approved({**row, "preview_sha256": "0" * 64}, decision))

    def test_metrics_require_verified_allowlist_and_use_reach(self):
        sample = dict(id="1", platform="facebook", format="reel", legacy=False, promoted=False,
                      published_at="2026-11-25T10:00:00Z", observed_at="2026-12-02T10:00:00Z",
                      reach=2000, shares=10, saves=None)
        label = {"1": {"format": "cinema", "evidence_ref": "fixture"}}
        posts = [sample, {**sample, "shares": 40, "observed_at": "2026-12-02T13:00:00Z"},
                 {**sample, "id": "2", "legacy": True}]
        summary = social.owner_summary(posts, label)["facebook/reel/cinema"]
        self.assertEqual(summary["eligible_posts"], 1)
        self.assertEqual(summary["metrics"], {"shares": {"sample": 1, "median_per_1000_reach": 5}})
        self.assertEqual(social.owner_summary(posts, {}), {})
