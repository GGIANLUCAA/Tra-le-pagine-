"""Regression coverage for large artistic ranking cohorts."""
import math
import random
import unittest
from editorial import artwork_score

WEIGHTS = {"aesthetic_raw": .45, "composition": .20,
           "originality": .20, "emotion_proxy": .15}

def historical(rows):
    scores = {}
    for axis, weight in WEIGHTS.items():
        values = {row["id"]: row[axis] for row in rows}
        for key, value in values.items():
            lower = sum(other < value for other in values.values())
            equal = sum(other == value for other in values.values()) - 1
            scores[key] = scores.get(key, 0) + weight * (lower + equal / 2) / (len(rows) - 1)
    return {key: round(value, 4) for key, value in scores.items()}

class RankingScaleTests(unittest.TestCase):
    def sample(self, n):
        rng = random.Random(44)
        return [{"id":str(i), **{axis:rng.randrange(9) for axis in WEIGHTS}} for i in range(n)]

    def test_exact_historical_scores_with_ties(self):
        for size in (5, 10, 31, 100, 501):
            rows = self.sample(size)
            self.assertEqual(artwork_score(rows), historical(rows))

    def test_invalid_signals_are_not_ranked(self):
        rows = self.sample(10)
        rows[0]["composition"] = "invalid"
        rows[1]["composition"] = True
        rows[2]["composition"] = math.inf
        rows[3]["composition"] = math.nan
        self.assertEqual(artwork_score(rows), historical(rows[4:]))

    def test_large_cohort(self):
        scores = artwork_score(self.sample(100_000))
        self.assertEqual(len(scores), 100_000)
        self.assertTrue(all(0 <= score <= 1 for score in scores.values()))

if __name__ == "__main__":
    unittest.main()
