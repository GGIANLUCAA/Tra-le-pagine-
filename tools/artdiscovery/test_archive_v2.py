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

    def test_met_object_access_denial_stops_page(self):
        from urllib.error import HTTPError
        for code in (403,429):
            with self.subTest(code=code):
                denied=HTTPError("https://collectionapi.metmuseum.org/",code,"",{},None)
                with patch.object(v.pilot,"api",return_value={"objectIDs":[9,10]}), patch.object(v.pilot,"fetch",side_effect=denied) as fetch, patch.object(v.time,"sleep"):
                    with self.assertRaises(HTTPError):
                        list(v.met("woman",1,2))
                    self.assertEqual(fetch.call_count,1)

    def test_met_object_requests_respect_page_limit(self):
        import json
        record={"isPublicDomain":True,"primaryImageSmall":"https://example.org/a.jpg"}
        with patch.object(v.pilot,"api",return_value={"objectIDs":[9,10,11]}), patch.object(v.pilot,"fetch",return_value=json.dumps(record).encode()) as fetch, patch.object(v.time,"sleep"):
            self.assertEqual(len(list(v.met("woman",1,2))),2)
            self.assertEqual(fetch.call_count,2)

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
                self.assertEqual(v.run_analysis(c,None,1)["image_attempts"],1)
                self.assertEqual(fetch.call_count,1)
                self.assertEqual(c.get("a")["analysis_attempts"],3)
                self.assertEqual(c.get("b")["analysis_attempts"],1)
            c.close()


    def test_recovers_missing_or_corrupt_preview_without_reanalysis(self):
        import hashlib
        import io
        from unittest.mock import Mock
        from PIL import Image
        import r2_archive

        source = io.BytesIO()
        Image.new("RGB", (20, 10), "teal").save(source, "PNG")
        raw = source.getvalue()
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            catalog = v.Catalog(root / "catalog.db")
            self.addCleanup(catalog.close)
            previews = root / "previews"
            item = row()
            item.update(analysis_status="VISUAL_V2_UNCALIBRATED", aesthetic_raw=6.2,
                        sha256=hashlib.sha256(raw).hexdigest(), rights_evidence="fixture")
            catalog.put(item)
            vision = Mock()
            with patch.object(v.pilot, "fetch", return_value=raw) as fetch, patch.object(v.time, "sleep"):
                self.assertEqual(v.report(catalog, [], previews)["counts"]["previews_unavailable"], 1)
                self.assertEqual(v.run_analysis(catalog, vision, 1, previews)["previews_recovered"], 1)
                recovered = catalog.get("a")
                self.assertEqual(recovered["aesthetic_raw"], 6.2)
                self.assertEqual(v.report(catalog, [], previews)["counts"]["previews"], 1)
                path = previews / recovered["preview_file"]
                path.write_bytes(b"x" * recovered["preview_bytes"])
                report = v.report(catalog, [], previews)
                self.assertEqual(report["counts"]["previews"], 0)
                self.assertEqual(list(r2_archive.candidates(report, previews)), [])
                self.assertEqual(v.run_analysis(catalog, vision, 1, previews)["previews_recovered"], 1)
                self.assertEqual(catalog.get("a")["preview_sha256"], recovered["preview_sha256"])
                self.assertEqual(v.run_analysis(catalog, vision, 1, previews)["image_attempts"], 0)
                self.assertEqual(fetch.call_count, 2)
                vision.analyze.assert_not_called()

    def test_changed_source_does_not_replace_scored_preview(self):
        import io
        from PIL import Image

        changed = io.BytesIO()
        Image.new("RGB", (20, 10), "red").save(changed, "PNG")
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            catalog = v.Catalog(root / "catalog.db")
            self.addCleanup(catalog.close)
            item = row()
            item.update(analysis_status="VISUAL_V2_UNCALIBRATED", aesthetic_raw=6.2, sha256="a" * 64)
            catalog.put(item)
            with patch.object(v.pilot, "fetch", return_value=changed.getvalue()), patch.object(v.time, "sleep"):
                result = v.run_analysis(catalog, None, 1, root / "previews")
                self.assertEqual(result["previews_recovered"], 0)
                saved = catalog.get("a")
                self.assertEqual(saved["sha256"], item["sha256"])
                self.assertEqual(saved["aesthetic_raw"], 6.2)
                self.assertIn("Source image changed", saved["analysis_error"])

    def test_image_host_cooldown_preserves_other_sources(self):
        from urllib.error import HTTPError

        with tempfile.TemporaryDirectory() as d:
            catalog = v.Catalog(Path(d) / "c.db")
            try:
                for key in ("a", "b", "c"):
                    catalog.put(row(key))
                alternate = dict(row("d"), image_url="https://elsewhere.example/d.jpg")
                catalog.put(alternate)
                limited = HTTPError("https://example.org/a.jpg", 429, "limited", {}, None)
                with patch.object(v.pilot, "fetch", side_effect=[limited, OSError("fixture")]) as fetch, patch.object(v.time, "sleep"):
                    result = v.run_analysis(catalog, None, 4)
                self.assertEqual(result["image_attempts"], 2)
                self.assertEqual(fetch.call_args_list[-1].args[0], alternate["image_url"])
                self.assertEqual(result["image_hosts_on_cooldown"], ["example.org"])
                self.assertEqual(catalog.get("b")["analysis_status"], "NOT_RUN")
            finally:
                catalog.close()

    def test_vam_search_records_reference_only(self):
        record = {"systemNumber": "O1277128", "_primaryTitle": "Surreal portrait",
                  "_primaryMaker": {"name": "Angus McBean"}, "_primaryDate": "1940",
                  "_primaryImageId": "test-existing-image"}
        with patch.object(v.pilot, "api", return_value={"records": [record]}) as api:
            result = list(v.victoria_and_albert("surreal", 2, 4))
        self.assertEqual(api.call_args.args[1], {"q": "surreal", "page": 2, "page_size": 4})
        self.assertEqual(result[0]["artist"], "Angus McBean")
        self.assertFalse(result[0]["download_allowed"])
        self.assertNotIn("image_url", result[0])

    def test_commons_admits_only_safe_public_domain(self):
        def item(key,host="upload.wikimedia.org",copyrighted="False",restriction=""):
            return {"pageid":key,"title":"File:Example.jpg","imageinfo":[{
                "mime":"image/jpeg","thumburl":"https://"+host+"/example.jpg",
                "descriptionurl":"https://commons.wikimedia.org/wiki/File:Example.jpg",
                "extmetadata":{"LicenseShortName":{"value":"Public domain"},
                "Copyrighted":{"value":copyrighted},"Restrictions":{"value":restriction}}}]}
        with patch.object(v.pilot,"api",return_value={"query":{"pages":[item(1),item(2,"example.org"),item(3,copyrighted="True"),item(4,restriction="warning")]}}) as api:
            rows=list(v.commons("dream",2,3))
            self.assertEqual([x["download_allowed"] for x in rows],[True,False,False,False])
            self.assertEqual(api.call_args.args[1]["gsroffset"],3)

    def test_commons_api_error_is_not_empty_success(self):
        with patch.object(v.pilot,"api",return_value={"error":{"code":"maxlag"}}):
            with self.assertRaises(ValueError):
                list(v.commons("dream",1,2))

    def test_openverse_is_reference_only(self):
        with patch.object(v.pilot,"api",return_value={"results":[{"id":"abc","foreign_landing_url":"https://example.org/work","url":"https://example.org/art.jpg","license":"cc0","provider":"museum"}]}):
            result=list(v.openverse("dream",1,2))[0]
            self.assertFalse(result["download_allowed"])
            self.assertEqual(result["upstream_provider"],"museum")

class OwnerPriorityTests(unittest.TestCase):
    def test_exact_cma_and_rights(self):
        record = {"id": 123, "accession_number": "1926.1976",
                  "title": "Violette Heymann", "share_license_status": "CC0",
                  "images": {"web": {"url": "https://openaccess-cdn.clevelandart.org/test.jpg"}}}
        with patch.object(v.pilot, "api", return_value={"data": record}) as api:
            r = v.priority_museum_work("cma", "1926.1976", "Violette Heymann")
            self.assertTrue(r["download_allowed"])
            self.assertTrue(r["owner_priority"])
            self.assertEqual(r["id"], "cma:123")
            self.assertTrue(api.call_args.args[0].endswith("/1926.1976"))
            record["share_license_status"] = "Copyrighted"
            self.assertFalse(v.priority_museum_work("cma", "1926.1976", "Violette Heymann")["download_allowed"])
            with self.assertRaises(ValueError):
                v.priority_museum_work("cma", "1946.8", "Violette Heymann")
            with self.assertRaises(ValueError):
                v.priority_museum_work("cma", "1926.1976", "Wrong title")

    def test_priority_queue_preserves_normal_sources(self):
        ordinary = row("a")
        priority = dict(row("z"), owner_priority=True)
        self.assertEqual([x["id"] for x in v.balanced([ordinary, priority])], ["z", "a"])

    def test_priority_ingest_is_resumable(self):
        with tempfile.TemporaryDirectory() as d:
            c = v.Catalog(Path(d)/"c.db")
            p = dict(row("a"), owner_priority=True, priority_identifier="aic:76395")
            with patch.object(v, "PRIORITY_WORKS", (("aic", "76395", "Flower Clouds"),)), patch.object(v, "priority_museum_work", return_value=p) as fn, patch.object(v.time, "sleep"):
                errors = []
                v.collect_priority_works(c, ["aic"], set(), errors)
                v.collect_priority_works(c, ["aic"], set(), errors)
                self.assertEqual(fn.call_count, 1)
                self.assertEqual(errors, [])
                self.assertEqual(len(c.all()), 1)
            c.close()

if __name__=="__main__":
    unittest.main()
