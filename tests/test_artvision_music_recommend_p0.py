import unittest
from tools.artvision_music_recommend_p0 import recommend

class MusicRecommendation(unittest.TestCase):
    def test_quarantine_and_hold(self):
        tracks=[dict(id="1",title="Calmant",artist="Kevin MacLeod",editorial_fit_hypothesis="nostalgia"),
                dict(id="2",title="Cylinder Two",artist="Chris Zabriskie",editorial_fit_hypothesis="nostalgia"),
                dict(id="3",title="Alternative",artist="Different",editorial_fit_hypothesis="nostalgia",eligible_for_publication=True)]
        result=recommend(["nostalgia"],"cinema",tracks,[])
        self.assertEqual([x["track_id"] for x in result["candidates"]],["3"])
        self.assertFalse(result["candidates"][0]["eligible_for_publication"])
        self.assertEqual(result["decision"],"HOLD")
    def test_voice_and_no_match(self):
        t=dict(id="1",title="Score",artist="A",editorial_fit_hypothesis="dramma",format_hypothesis="cinema")
        self.assertEqual(recommend(["dramma"],"critico",[t],[])["candidates"],[])
        self.assertEqual(recommend(["sogno"],"cinema",[t],[])["candidates"],[])
    def test_artist_diversity(self):
        tracks=[dict(id=str(i),title=str(i),artist=artist,editorial_fit_hypothesis="sogno") for i,artist in enumerate(["A","A","B","C"])]
        self.assertEqual(len(recommend(["sogno"],"cinema",tracks,[])["candidates"]),3)
