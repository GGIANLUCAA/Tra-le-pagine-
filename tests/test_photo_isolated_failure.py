import unittest
from unittest.mock import patch
import cv2
import numpy as np
from tools import artvision_photo_extract_private_v1 as m

class IsolationTests(unittest.TestCase):
    def setUp(self):
        f=np.arange(64*64,dtype=np.uint8).reshape((64,64))
        ok,encoded=cv2.imencode(".jpg",f)
        assert ok
        self.jpg=encoded.tobytes()
        self.sha=m.digest(self.jpg)

    def test_bad_jpeg_isolated_between_good_ones(self):
        keys=[m.PREFIX+"details/video/test/frame-"+str(i)+".jpg" for i in range(3)]
        bad=b"not a jpeg"
        expected=[self.sha,m.digest(bad),self.sha]
        doc={"items":[{"key":k,"sha256":s} for k,s in zip(keys,expected)]}
        def fetch(bucket,path,**kw):
            self.assertEqual(kw["read_attempts"],1)
            self.assertEqual(kw["timeout"],15)
            return 200,bad if path==m.keypath(keys[1]) else self.jpg
        with patch.object(m,"list_prefix",side_effect=[[{"key":"fixture.json"}],[]]),patch.object(m,"get",return_value=m.json.dumps(doc).encode()),patch.object(m,"req",side_effect=fetch) as reader,patch.object(m.time,"sleep"):
            hashes,isolated,total=m.prior_hashes()
        self.assertEqual(total,3)
        self.assertEqual(len(hashes),2)
        self.assertEqual(len(isolated),1)
        self.assertEqual(isolated[0]["key"],keys[1])
        self.assertEqual(isolated[0]["attempts"],3)
        self.assertEqual(reader.call_count,5)

    def test_transient_failure_recovers_valid_photo(self):
        with patch.object(m,"req",side_effect=[(503,b""),(200,self.jpg)]) as reader,patch.object(m.time,"sleep"):
            self.assertIsInstance(m.verified_photo_hash("photo",self.sha),int)
        self.assertEqual(reader.call_count,2)

    def test_systemic_auth_is_not_quarantined(self):
        with patch.object(m,"req",return_value=(403,b"")) as reader:
            with self.assertRaisesRegex(RuntimeError,"archive read HTTP 403"):
                m.check_archived_photo(("photo",self.sha))
        self.assertEqual(reader.call_count,1)

    def test_wrong_sha_not_accepted(self):
        with patch.object(m,"req",return_value=(200,self.jpg)),patch.object(m.time,"sleep"):
            h,record=m.check_archived_photo(("photo","0"*64))
        self.assertIsNone(h)
        self.assertEqual(record["reason"],"checksum mismatch")

    def test_missing_object_is_local(self):
        with patch.object(m,"req",return_value=(404,b"")) as reader,patch.object(m.time,"sleep"):
            h,record=m.check_archived_photo(("photo",self.sha))
        self.assertIsNone(h)
        self.assertEqual(record["reason"],"object not found")
        self.assertEqual(reader.call_count,3)

class MasterStreamingTests(unittest.TestCase):
    def setUp(self):
        self.payload=b"fixture-master-bytes"*8
        self.row={"bucket":m.VIDEO,"key":"fixture.mp4","bytes":len(self.payload),"sha256":m.digest(self.payload)}

    def response(self,data):
        r=m.io.BytesIO(data)
        r.status=200
        return r

    def test_large_master_exact_bytes_and_sha(self):
        with m.tempfile.TemporaryDirectory() as td:
            p=m.Path(td)/"input.mp4"
            with patch.object(m,"MAX",1),patch.object(m,"MASTER_CHUNK",7),patch.object(m.urllib.request,"build_opener") as opener:
                opener.return_value.open.return_value=self.response(self.payload)
                self.assertEqual(m.download_verified_master(self.row,p),self.row["sha256"])
            self.assertEqual(p.read_bytes(),self.payload)
            self.assertFalse(p.with_suffix(".part").exists())

    def test_truncated_transfer_recovers(self):
        with m.tempfile.TemporaryDirectory() as td:
            p=m.Path(td)/"input.mp4"
            with patch.object(m.urllib.request,"build_opener") as opener,patch.object(m.time,"sleep"):
                opener.return_value.open.side_effect=[self.response(self.payload[:-1]),self.response(self.payload)]
                self.assertEqual(m.download_large_master(self.row,p),self.row["sha256"])
                self.assertEqual(opener.return_value.open.call_count,2)
            self.assertEqual(p.read_bytes(),self.payload)

    def test_wrong_hash_never_leaves_master_or_partial(self):
        with m.tempfile.TemporaryDirectory() as td:
            p=m.Path(td)/"input.mp4"
            p.write_bytes(b"old")
            with patch.object(m.urllib.request,"build_opener") as opener,patch.object(m.time,"sleep"):
                opener.return_value.open.side_effect=[self.response(b"x"*len(self.payload)) for _ in range(3)]
                with self.assertRaisesRegex(m.MasterIntegrityError,"integrity mismatch"):
                    m.download_large_master(self.row,p)
                self.assertEqual(opener.return_value.open.call_count,3)
            self.assertFalse(p.exists())
            self.assertFalse(p.with_suffix(".part").exists())

    def test_oversize_stops_without_retry(self):
        with m.tempfile.TemporaryDirectory() as td:
            p=m.Path(td)/"input.mp4"
            with patch.object(m.urllib.request,"build_opener") as opener,patch.object(m.time,"sleep"):
                opener.return_value.open.return_value=self.response(self.payload+b"x")
                with self.assertRaisesRegex(m.MasterIntegrityError,"exceeds expected bytes"):
                    m.download_large_master(self.row,p)
                self.assertEqual(opener.return_value.open.call_count,1)
            self.assertFalse(p.exists())
            self.assertFalse(p.with_suffix(".part").exists())

    def test_outside_bound_never_opens_network(self):
        with m.tempfile.TemporaryDirectory() as td:
            p=m.Path(td)/"input.mp4"
            row=dict(self.row,bytes=m.MAX_MASTER+1)
            with patch.object(m.urllib.request,"build_opener") as opener:
                with self.assertRaisesRegex(m.MasterIntegrityError,"outside permitted bound"):
                    m.download_large_master(row,p)
                opener.assert_not_called()

    def test_small_master_path_retained(self):
        with m.tempfile.TemporaryDirectory() as td:
            p=m.Path(td)/"input.mp4"
            with patch.object(m,"get",return_value=self.payload) as reader:
                self.assertEqual(m.download_verified_master(self.row,p),self.row["sha256"])
                reader.assert_called_once_with(m.VIDEO,self.row["key"])
            self.assertEqual(p.read_bytes(),self.payload)

class PrivateMasterTests(unittest.TestCase):
    def setUp(self):
        self.payload=b"private fixture"
        self.sha=m.digest(self.payload)
        self.row={"bucket":m.PRIVATE,"key":"private-master-test.mp4","bytes":len(self.payload),"sha256":self.sha,"private_sha_lookup":True}
        self.locator="facebook-staging/verified/test/"+self.sha+".mp4"
        self.obj={"key":self.locator,"size":len(self.payload)}

    def test_exact_private_master_and_no_row_mutation(self):
        with m.tempfile.TemporaryDirectory() as td:
            p=m.Path(td)/"input.mp4"
            with patch.object(m,"list_prefix",return_value=[self.obj]),patch.object(m,"get",return_value=self.payload) as reader:
                self.assertEqual(m.download_verified_master(self.row,p),self.sha)
                reader.assert_called_once_with(m.PRIVATE,self.locator)
            self.assertEqual(p.read_bytes(),self.payload)
            self.assertEqual(self.row["key"],"private-master-test.mp4")

    def test_missing_ambiguous_wrong_size_and_unapproved_path_blocked(self):
        for entries in ([],[self.obj,self.obj],[dict(self.obj,size=1)],[dict(self.obj,key="other/"+self.sha+".mp4")]):
            with self.subTest(entries=len(entries)),patch.object(m,"list_prefix",return_value=entries),patch.object(m,"get") as reader:
                with self.assertRaisesRegex(m.MasterIntegrityError,"absent or ambiguous"):
                    m.download_verified_master(self.row,m.Path("unused"))
                reader.assert_not_called()

    def test_wrong_hash_never_writes_private_master(self):
        with m.tempfile.TemporaryDirectory() as td:
            p=m.Path(td)/"input.mp4"
            with patch.object(m,"list_prefix",return_value=[self.obj]),patch.object(m,"get",return_value=b"x"*len(self.payload)):
                with self.assertRaisesRegex(m.MasterIntegrityError,"source integrity"):
                    m.download_verified_master(self.row,p)
            self.assertFalse(p.exists())

    def test_reject_unsafe_label_and_bucket(self):
        for row in (dict(self.row,key=self.locator),dict(self.row,bucket=m.VIDEO),dict(self.row,sha256="../unsafe")):
            with patch.object(m,"list_prefix") as listing:
                with self.assertRaises(m.MasterIntegrityError):
                    m.resolve_private_master(row)
                listing.assert_not_called()

if __name__=="__main__":
    unittest.main()
