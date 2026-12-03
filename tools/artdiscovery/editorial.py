"""Uncalibrated visual signals and verified editorial approvals."""
import math
import re
from statistics import median
from collections import Counter

VISUAL = {
    "originality": ("an unusual, visually inventive artwork with a distinctive motif",
                    "a conventional artwork with a familiar motif"),
    "composition": ("an artwork with an intentional composition and balanced visual rhythm",
                    "an artwork with weak composition and distracting visual elements"),
}


GENRE_TAG = {"paesaggi": "paesaggio", "mistero": "misterioso"}


def corroborated_genres(row):
    """A search match alone or a visual-only tag stays an exploratory lead."""
    discovered = {q["genre"] for q in row.get("discovery_queries", []) if "genre" in q}
    visual = set(row.get("subject_tags", [])) | set(row.get("mood_tags", []))
    return sorted(genre for genre in discovered if GENRE_TAG.get(genre, genre) in visual)


def artwork_score(rows):
    """Blend robust per-genre ranks using tie-aware O(n log n) sorting."""
    dimensions = {"aesthetic_raw": .45, "composition": .20,
                  "originality": .20, "emotion_proxy": .15}
    signals = {
        row["id"]: {axis: row.get(axis, row.get("visual_proxy_margins", {}).get(axis))
                    for axis in dimensions}
        for row in rows
    }
    complete = {key: values for key, values in signals.items()
                if all(type(value) in (int, float) and math.isfinite(value)
                       for value in values.values())}
    n = len(complete)
    if n < 5:
        return {}
    scores = dict.fromkeys(complete, 0.0)
    for axis, weight in dimensions.items():
        counts = Counter(values[axis] for values in complete.values())
        below = 0
        ranks = {}
        for value, count in sorted(counts.items()):
            ranks[value] = below + (count - 1) / 2
            below += count
        for key, values in complete.items():
            scores[key] += weight * ranks[values[axis]] / (n - 1)
    return {key: round(value, 4) for key, value in scores.items()}

def approved(row, reviews):
    decision = reviews.get(row["id"], {})
    digest = row.get("preview_sha256", "")
    return bool(row.get("download_allowed") and row.get("rights_evidence")
                and row.get("analysis_status") == "VISUAL_V2_UNCALIBRATED"
                and decision.get("decision") == "approved"
                and re.fullmatch(r"[a-f0-9]{64}", digest)
                and digest == decision.get("preview_sha256")
                and decision.get("reviewer") and decision.get("rights_ref"))


def review_agreement(rows, reviews):
    # Artistic ratings are diagnostic, not permission to publish. Excluding
    # rejected artworks biases the sample toward positive human judgments.
    pairs = []
    seen = set()
    for r in rows:
        review = reviews.get(r["id"], {})
        digest = r.get("preview_sha256", "")
        rating = review.get("artistic_rating")
        score = r.get("aesthetic_raw")
        if (r.get("analysis_status") != "VISUAL_V2_UNCALIBRATED"
                or not r.get("download_allowed") or not r.get("rights_evidence")
                or not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest)
                or digest != review.get("preview_sha256") or digest in seen
                or not review.get("reviewer")
                or review.get("decision") not in ("approved", "rejected")
                or type(rating) is not int or not 1 <= rating <= 5
                or type(score) not in (int, float) or not math.isfinite(score)):
            continue
        seen.add(digest)
        pairs.append((score, rating))
    comparisons = [(a - b) * (x - y) for i, (a, x) in enumerate(pairs)
                   for b, y in pairs[i + 1:] if a != b and x != y]
    return {"reviewed": len(pairs), "comparable_pairs": len(comparisons),
            "pair_agreement": round(sum(x > 0 for x in comparisons) / len(comparisons), 4)
            if comparisons else None, "median_rating": median(x for _, x in pairs) if pairs else None}
