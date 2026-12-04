import unittest
from unittest.mock import patch
from archive_v2 import commons_exact
from wikidata_asset_probe import probe

class WikidataAssetTests(unittest.TestCase):
    def test_exact_lookup_filters_unrequested(self):
        def row(n, title, copyright="false"):
            meta={"LicenseShortName":{"value":"Public domain"},"Copyrighted":{"value":copyright}}
            return {"pageid":n,"title":"File:"+title,"imageinfo":[{"mime":"image/jpeg","url":"https://upload.wikimedia.org/wikipedia/commons/a/a0/a.jpg","descriptionurl":"https://commons.wikimedia.org/wiki/File:a.jpg","extmetadata":meta}]}
        with patch("archive_v2.pilot.api",return_value={"query":{"pages":[row(1,"Cat.jpg"),row(2,"Other.jpg"),row(3,"Dog.jpg","true")]}}) as api:
            rows=list(commons_exact(["Cat.jpg","Dog.jpg"]))
        self.assertEqual(len(rows),2)
        self.assertTrue(rows[0]["download_allowed"])
        self.assertFalse(rows[1]["download_allowed"])
        self.assertEqual(api.call_args.args[1]["titles"],"File:Cat.jpg|File:Dog.jpg")
    def test_unknown_rights_never_downloaded(self):
        rows=[{"id":"wikidata:Q1","title":"Cat","commons_file":"Cat.jpg"}]
        def resolve(names):
            return [{"id":"commons:1","title":"Cat.jpg","download_allowed":False,"rights_evidence":None}]
        def download(*args):
            self.fail("unapproved download")
        self.assertEqual(probe(rows,resolve,download)["verified"],0)
    def test_untrusted_url_never_downloaded(self):
        rows=[{"id":"wikidata:Q1","title":"Cat","commons_file":"Cat.jpg"}]
        def resolve(names):
            return [{"id":"commons:1","title":"Cat.jpg","download_allowed":True,"rights_evidence":"Commons PD","image_url":"https://example.org/cat.jpg"}]
        self.assertEqual(probe(rows,resolve,lambda *a:self.fail("untrusted download"))["verified"],0)
