import io
import tempfile
import unittest
from pathlib import Path
import r2_archive as r

class Missing(Exception):
    response={"ResponseMetadata":{"HTTPStatusCode":404}}

class FakeR2:
    def __init__(self):
        self.items={}
        self.puts=0
    def get_object(self,Bucket,Key):
        if Key not in self.items: raise Missing()
        return {"Body":io.BytesIO(self.items[Key])}
    def put_object(self,Bucket,Key,Body,ContentType,Metadata,IfNoneMatch):
        assert Bucket==r.BUCKET and IfNoneMatch=="*" and Key not in self.items
        self.items[Key]=Body
        self.puts+=1

class ArchiveTests(unittest.TestCase):
    def test_dry_run_does_not_write(self):
        data=b"image"
        key=r.PREFIX+r.digest(data)+".jpg"
        client=FakeR2()
        result=r.transfer(client,[(key,data)])
        self.assertEqual(result["verified"],0)
        self.assertEqual(client.puts,0)
    def test_readback_and_dedup(self):
        data=b"image"
        key=r.PREFIX+r.digest(data)+".jpg"
        client=FakeR2()
        for _ in range(2):
            self.assertEqual(r.transfer(client,[(key,data)],apply=True)["verified"],1)
        self.assertEqual(client.puts,1)
    def test_corruption_rejected(self):
        data=b"image"
        key=r.PREFIX+r.digest(data)+".jpg"
        client=FakeR2()
        client.items[key]=b"wrong"
        with self.assertRaises(ValueError):
            r.transfer(client,[(key,data)],apply=True)
        self.assertEqual(client.puts,0)
    def test_local_integrity_and_permission(self):
        data=b"image"
        sha=r.digest(data)
        filename=sha+".jpg"
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/filename).write_bytes(data)
            row={"analysis_status":"VISUAL_V2_UNCALIBRATED","download_allowed":True,
                 "rights_evidence":"PD","preview_file":filename,"preview_sha256":sha,"preview_bytes":len(data)}
            self.assertEqual(len(list(r.candidates({"records":[row,row]},root))),1)
            self.assertEqual(list(r.candidates({"records":[dict(row,download_allowed=False)]},root)),[])
            with self.assertRaises(ValueError):
                list(r.candidates({"records":[dict(row,preview_bytes=123)]},root))
    def test_byte_budget(self):
        data=b"image"
        self.assertEqual(r.transfer(None,[(r.PREFIX+r.digest(data)+".jpg",data)],max_bytes=1)["receipts"],[])

if __name__=="__main__":
    unittest.main()
