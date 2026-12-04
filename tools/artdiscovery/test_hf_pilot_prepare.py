import unittest
from unittest.mock import Mock
from pathlib import Path
from hf_pilot_prepare import prepare, TERMS, BYTE_CAP

class PrepareTests(unittest.TestCase):
    def test_bounded_and_no_upload(self):
        def search(term,page,limit):
            self.assertEqual((page,limit),(1,20))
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
