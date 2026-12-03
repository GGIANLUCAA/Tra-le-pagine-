import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import archive_v2 as v

def row(key="a",genre="donne",source="AIC"):
    return {"id":key,"source":source,"image_url":"https://example.org/a.jpg",
            "download_allowed":True,"discovery_queries":[{"genre":genre,"term":"q"}],
            "analysis_status":"NOT_RUN","publication_status":"HOLD"}

class V2Tests(unittest.TestCase):
    def test_persistence(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"catalog.sqlite"
            c=v.Catalog(path); c.ingest([row()]); x=c.get("a")
            x.update(analysis_status="VISUAL_V2_UNCALIBRATED",aesthetic_raw=5.1)
            c.put(x); c.close()
            c=v.Catalog(path); c.ingest([row(genre="bambini")])
            self.assertEqual(len(c.all()),1)
            self.assertEqual(c.get("a")["aesthetic_raw"],5.1)
            self.assertEqual(len(c.get("a")["discovery_queries"]),2)
            self.assertEqual(v.report(c,[])["top_aesthetic"],["a"]); c.close()
    def test_rights_change_resets_analysis(self):
        with tempfile.TemporaryDirectory() as d:
            c=v.Catalog(Path(d)/"c.db"); x=row()
            x["analysis_status"]="VISUAL_V2_UNCALIBRATED"; c.put(x)
            y=row(); y["download_allowed"]=False; c.ingest([y])
            self.assertEqual(c.get("a")["analysis_status"],"NOT_RUN")
            self.assertFalse(c.get("a")["download_allowed"]); c.close()
    def test_balanced_sources(self):
        rows=[row("a"),row("b"),row("c","bambini","MET")]
        self.assertEqual([x["id"] for x in v.balanced(rows)],["a","c","b"])
    def test_met_pagination(self):
        import json
        record={"isPublicDomain":True,"primaryImageSmall":"https://example.org/a.jpg"}
        with patch.object(v.pilot,"api",return_value={"objectIDs":[9]}) as api, patch.object(v.pilot,"fetch",return_value=json.dumps(record).encode()),patch.object(v.time,"sleep"):
            self.assertTrue(list(v.met("woman",2,3))[0]["download_allowed"])
            self.assertTrue(api.call_args.args[0].endswith("/v1.1/search"))
            self.assertEqual(api.call_args.args[1]["offset"],3)

    def test_resume_cursor_survives_restart_and_failed_source(self):
        calls=[]
        def good(term,page,limit):
            calls.append((term,page))
            yield row(key=term+str(page))
        def bad(term,page,limit):
            raise OSError("temporary source failure")
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"c.db"
            with patch.dict(v.SOURCES,{"good":good,"bad":bad}), patch.dict(v.pilot.GENRES,{"test":["q"]}), patch.object(v.time,"sleep"):
                c=v.Catalog(path)
                errors=v.collect_resume(c,["test"],["good","bad"],2)
                self.assertEqual(len(errors),1)
                self.assertEqual(c.next_page("good","test","q"),2)
                self.assertEqual(c.next_page("bad","test","q"),1)
                c.close()
                c=v.Catalog(path)
                v.collect_resume(c,["test"],["good","bad"],2)
                self.assertEqual(calls,[("q",1),("q",2)])
                self.assertEqual(len(c.all()),2)
                c.close()

    def test_retry_exhausted_does_not_consume_new_image_budget(self):
        with tempfile.TemporaryDirectory() as d:
            c=v.Catalog(Path(d)/"c.db")
            first=row("a"); first.update(analysis_status="ERROR",analysis_attempts=3)
            c.put(first); c.put(row("b"))
            with patch.object(v.pilot,"fetch",side_effect=OSError("bad image")) as fetch, patch.object(v.time,"sleep"):
                try:
                    import PIL
                except ImportError:
                    self.skipTest("Pillow not installed")
                self.assertEqual(v.run_analysis(c,None,1),1)
                self.assertEqual(fetch.call_count,1)
                self.assertEqual(c.get("a")["analysis_attempts"],3)
                self.assertEqual(c.get("b")["analysis_attempts"],1)
            c.close()

if __name__=="__main__":
    unittest.main()
