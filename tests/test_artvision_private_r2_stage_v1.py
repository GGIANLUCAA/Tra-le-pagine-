import unittest
from tools.artvision_private_r2_stage_v1 import stage, sha, Hold

DATA=b"synthetic test only"
SHA=sha(DATA)
class Fake:
    def __init__(self,existing=None,public=False,readback=None,put_status=200):
        self.existing=existing
        self.public=public
        self.readback=readback
        self.put_status=put_status
        self.puts=0
        self.reads=0
        self.listing=[]
    def metadata(self,path):
        if path=="domains/managed":return {"enabled":self.public}
        if path=="domains/custom":return {"domains":[]}
        return self.listing
    def request(self,path,method="GET",body=None,limit=0):
        if method=="PUT":
            self.puts+=1
            if self.put_status==200:self.existing=body
            return self.put_status,b'{"success":true}'
        self.reads+=1
        data=self.readback if self.reads>1 and self.readback is not None else self.existing
        return (404,b"") if data is None else (200,data)

def run(fake,allow=False,**kw):
    return stage(fake,kw.get("data",DATA),kw.get("work","sample"),SHA,len(DATA),allow)

class TestStage(unittest.TestCase):
    def test_existing(self):
        f=Fake(DATA);self.assertFalse(run(f)["new_upload"]);self.assertEqual(f.puts,0)
    def test_create(self):
        f=Fake();self.assertTrue(run(f,True)["new_upload"]);self.assertEqual(f.puts,1)
    def test_readonly(self):
        f=Fake()
        with self.assertRaisesRegex(Hold,"READBACK_ONLY"):run(f)
        self.assertEqual(f.puts,0)
    def test_public(self):
        f=Fake(public=True)
        with self.assertRaisesRegex(Hold,"PRIVACY"):run(f,True)
        self.assertEqual(f.puts,0)
    def test_source(self):
        f=Fake()
        with self.assertRaisesRegex(Hold,"SOURCE_INTEGRITY"):run(f,True,data=b"wrong")
        self.assertEqual(f.puts,0)
    def test_path(self):
        f=Fake()
        with self.assertRaisesRegex(Hold,"INVALID_WORK"):run(f,True,work="../other")
        self.assertEqual(f.puts,0)
    def test_existing_mismatch(self):
        f=Fake(b"wrong")
        with self.assertRaisesRegex(Hold,"EXISTING_OBJECT_MISMATCH"):run(f,True)
        self.assertEqual(f.puts,0)
    def test_ambiguous_listing(self):
        f=Fake();f.listing=[{"key":"sample"}]
        with self.assertRaisesRegex(Hold,"OBJECT_EXISTENCE_AMBIGUOUS"):run(f,True)
        self.assertEqual(f.puts,0)
    def test_uncertain_put(self):
        f=Fake(put_status=503)
        with self.assertRaisesRegex(Hold,"PUT_UNCONFIRMED_NO_RETRY"):run(f,True)
        self.assertEqual(f.puts,1)
    def test_readback_wrong(self):
        f=Fake(readback=b"wrong")
        with self.assertRaisesRegex(Hold,"READBACK_MISMATCH"):run(f,True)
        self.assertEqual(f.puts,1)

if __name__=="__main__":unittest.main()
