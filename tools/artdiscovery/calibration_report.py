"""Diagnostic comparison of fixed aesthetic models on identical reviewed images.

No tuning, social inference, or authorization. Only local integrity-checked
previews and ratings bound to their exact bytes are eligible.
"""
import math
from collections import defaultdict
import editorial
from private_gallery import entries


def compare(report, preview_dir, reviews):
    cohorts = defaultdict(list)
    for row in entries(report, preview_dir):
        for genre in editorial.corroborated_genres(row):
            cohorts[genre].append(row)
    result = {}
    for genre, rows in sorted(cohorts.items()):
        # Fit no weights: rank the full eligible cohort using fixed weights,
        # then compare both models on exactly the same reviewed subset.
        ranks = editorial.artwork_score(rows)
        seen = set()
        sample = []
        for row in sorted(rows, key=lambda r:r["id"]):
            digest = row["preview_sha256"]
            review = reviews.get(row["id"], {})
            rating = review.get("artistic_rating")
            if (row["id"] not in ranks or digest in seen
                    or review.get("preview_sha256") != digest
                    or not review.get("reviewer")
                    or review.get("decision") not in ("approved", "rejected")
                    or type(rating) is not int or not 1 <= rating <= 5):
                continue
            seen.add(digest)
            sample.append((row["aesthetic_raw"], ranks[row["id"]], rating))
        comparable = raw_agree = blend_agree = 0
        for i, (raw, blend, rating) in enumerate(sample):
            for raw2, blend2, rating2 in sample[i+1:]:
                # Exclude a tie in either model or the human rating from both.
                if raw == raw2 or blend == blend2 or rating == rating2:
                    continue
                comparable += 1
                raw_agree += (raw-raw2)*(rating-rating2) > 0
                blend_agree += (blend-blend2)*(rating-rating2) > 0
        sufficient = len(sample) >= 5 and comparable > 0
        result[genre] = {"cohort":len(rows), "reviewed_distinct":len(sample),
                         "comparable_pairs":comparable,
                         "status":"DESCRIPTIVE_ONLY" if sufficient else "INSUFFICIENT_EVIDENCE",
                         "raw_agreement":round(raw_agree/comparable,4) if sufficient else None,
                         "blended_agreement":round(blend_agree/comparable,4) if sufficient else None}
    return {"schema":1,"status":"UNCALIBRATED","genres":result,
            "automatic_weight_changes":False,"social_prediction":False}
