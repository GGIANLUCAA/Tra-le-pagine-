import tempfile
import threading
import time
import unittest
from pathlib import Path
from urllib.error import HTTPError
from archive_v2 import Catalog
from parallel_discovery import collect

class ParallelDiscoveryTests(unittest.TestCase):
    def test_overlap_across_providers_single_writer_and_cursors(self):
        with tempfile.TemporaryDirectory() as temp:
            cat=Catalog(Path(temp)/"catalog.db")
            try:
                barrier=threading.Barrier(2,timeout=4)
                lock=threading.Lock()
                active=set()
                calls=[]
                def adapter(name):
                    def fetch(term,page,limit):
                        with lock:
                            self.assertNotIn(name,active)
                            active.add(name)
                            calls.append((name,term,page))
                        try:
                            barrier.wait()
                            return [{"id":name+":"+term,"download_allowed":False}]
                        finally:
                            with lock:
                                active.remove(name)
                    return fetch
                adapters={name:adapter(name) for name in ("one","two")}
                errors,stats=collect(cat,["genre"],list(adapters),4,adapters,
                    {"genre":["a","b"]},workers=2,delay=lambda _:None)
                self.assertEqual(errors,[])
                self.assertEqual(stats["metadata_queries"],4)
                self.assertEqual(len(cat.all()),4)
                for name in adapters:
                    self.assertEqual(cat.next_page(name,"genre","a"),2)
                    self.assertEqual(cat.next_page(name,"genre","b"),2)
                self.assertEqual(len(calls),4)
            finally:
                cat.close()

    def test_access_denial_isolated(self):
        with tempfile.TemporaryDirectory() as temp:
            cat=Catalog(Path(temp)/"catalog.db")
            denied_calls=[]
            good_calls=[]
            def denied(term,page,limit):
                denied_calls.append(term)
                raise HTTPError("https://example.invalid",429,"rate limited",{},None)
            def good(term,page,limit):
                good_calls.append(term)
                return [{"id":"good:"+term,"download_allowed":False}]
            try:
                errors,stats=collect(cat,["g"],["denied","good"],4,
                    {"denied":denied,"good":good},{"g":["a","b","c"]},
                    workers=2,delay=lambda _:None)
                self.assertEqual(denied_calls,["a"])
                self.assertEqual(good_calls,["a","b","c"])
                self.assertEqual(cat.next_page("denied","g","a"),1)
                self.assertEqual(len(cat.all()),3)
                self.assertTrue(any(x.get("stage")=="cooldown" for x in errors))
            finally:
                cat.close()
