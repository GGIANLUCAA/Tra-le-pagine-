import unittest
from unittest.mock import Mock
from pathlib import Path
from hf_pilot_prepare import prepare, TERMS, BYTE_CAP, MAX_PAGES
from urllib.error import HTTPError

class PrepareTests(unittest.TestCase):
    def test_bounded_and_no_upload(self):
        def search(term,page,limit):
            self.assertIn(page,range(1,MAX_PAGES+1))
            self.assertEqual(limit,20)
            for n in range(25):
                yield {"id":f"met:{n}","source":"MET","download_allowed":True,
                       "rights_evidence":"MET Open Access isPublicDomain=true",
                       "original_url":f"https://images.metmuseum.org/test/{n}.jpg"}
        receipt={"distinct_originals":0,"source_bytes_received":0}
        verify=Mock(return_value=receipt)
        dry=Mock(return_value={"status":"HOLD","reasons":["QUOTA_UNKNOWN"]})
        result=prepare(Path("/tmp"),search=search,verify_run=verify,dry_transfer=dry)
        self.assertEqual(result["catalog_count"],20)
        self.assertEqual(result["selected"],20)
        self.assertEqual(verify.call_args.kwargs,{"limit":100,"budget":BYTE_CAP})
        self.assertEqual(dry.call_args.args[0],{})
        self.assertFalse(dry.call_args.kwargs["apply"])
        self.assertFalse(result["images_persisted"])
        self.assertEqual(result["cloud_photo_writes"],0)

    def test_paginated_search_reaches_target(self):
        calls=[]
        def search(term,page,limit):
            calls.append((term,page))
            for n in range(20):
                ident=(page-1)*100+TERMS.index(term)*10+n
                if page==1 and ident>=40:
                    continue
                yield {"id":f"met:{ident}","source":"MET","download_allowed":True,
                       "rights_evidence":"MET Open Access isPublicDomain=true",
                       "original_url":f"https://images.metmuseum.org/test/{ident}.jpg"}
        verify=Mock(return_value={"distinct_originals":100,"source_bytes_received":100})
        dry=Mock(return_value={"status":"HOLD","reasons":["QUOTA_UNKNOWN"]})
        result=prepare(Path("/tmp"),search=search,verify_run=verify,dry_transfer=dry)
        self.assertEqual(result["selected"],100)
        self.assertTrue(any(page==2 for _,page in calls))
        self.assertLessEqual(len(calls),len(TERMS)*MAX_PAGES)

    def test_denial_stops_all_pages(self):
        search=Mock(side_effect=HTTPError("https://example.org",429,"",{},None))
        verify=Mock(return_value={"distinct_originals":0,"source_bytes_received":0})
        dry=Mock(return_value={"status":"HOLD","reasons":["QUOTA_UNKNOWN"]})
        result=prepare(Path("/tmp"),search=search,verify_run=verify,dry_transfer=dry)
        self.assertEqual(search.call_count,1)
        self.assertEqual(result["source_errors"][0]["http"],429)
