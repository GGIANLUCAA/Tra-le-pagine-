import unittest

import editorial
import pilot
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

    def test_review_agreement_includes_rejected_without_approval(self):
        rows = [dict(id=str(n), preview_sha256=str(n)*64, download_allowed=True,
                     rights_evidence="verified PD", analysis_status="VISUAL_V2_UNCALIBRATED",
                     aesthetic_raw=float(n)) for n in range(1, 4)]
        reviews = {str(n): dict(decision="rejected" if n==1 else "approved",
                               reviewer="fixture", rights_ref="fixture",
                               preview_sha256=str(n)*64, artistic_rating=n) for n in range(1,4)}
        result = editorial.review_agreement(rows, reviews)
        self.assertEqual(result["reviewed"], 3)
        self.assertEqual(result["comparable_pairs"], 3)
        self.assertEqual(result["pair_agreement"], 1.0)
        self.assertFalse(editorial.approved(rows[0], reviews))
        reviews["2"]["artistic_rating"] = True
        reviews["3"]["preview_sha256"] = "0"*64
        result = editorial.review_agreement(rows, reviews)
        self.assertEqual(result["reviewed"], 1)
        self.assertIsNone(result["pair_agreement"])

    def test_review_agreement_counts_distinct_preview_bytes(self):
        row = dict(id="1", preview_sha256="a"*64, download_allowed=True,
                   rights_evidence="verified PD", analysis_status="VISUAL_V2_UNCALIBRATED",
                   aesthetic_raw=4.0)
        review = dict(decision="rejected", reviewer="fixture",
                      preview_sha256="a"*64, artistic_rating=1)
        result = editorial.review_agreement([row, dict(row,id="2")], {"1":review,"2":review})
        self.assertEqual(result["reviewed"],1)
        self.assertIsNone(result["pair_agreement"])

    def test_surreal_retrieval_uses_specific_terms_and_contrasts(self):
        self.assertNotIn("vision", pilot.GENRES["surreale"])
        self.assertNotIn("strange", pilot.GENRES["assurdo"])
        for genre in ("surreale", "assurdo"):
            self.assertIn(genre, pilot.MOOD_CONTRASTS)
            pos, neg = pilot.MOOD_CONTRASTS[genre]
            self.assertIn("portrait", neg)
            self.assertNotEqual(pos, neg)
        self.assertEqual(editorial.corroborated_genres(dict(discovery_queries=[{"genre":"surreale"}], subject_tags=["ritratto"], mood_tags=["poetico"])), [])
