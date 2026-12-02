import io,json,unittest,zipfile
from tools.artmotion_private_archive_v1 import archive,verify,sha,Hold
from test_artvision_private_r2_stage_v1 import Fake

def sample(change=None,duplicate=False,status_only=False):
    p={'key':'test-clip','title':'Example','family_id':'test','crop_sha256':sha(b'source')}
    r={'run_id':'123','artifact_name':'ARTMOTION_BANK_123','status':'video_collected','technical_decode':'PASS','paid_post_count':1,'title':p['title'],'family_id':p['family_id'],'plan_sha256':sha(json.dumps(p,sort_keys=True).encode()),'source_sha256':sha(b'source'),'original_sha256':sha(b'raw'),'preview_sha256':sha(b'preview'),'preview_status':'DECODE_PASS_VISUAL_REVIEW_PENDING'}
    files={'PLAN.json':json.dumps(p),'RECEIPT.json':json.dumps(r),'RESULT.json':json.dumps(r),'SOURCE.jpg':b'source','ORIGINAL.mp4':b'raw','AWAKENING.mp4':b'preview','QA_CONTACT.jpg':b'qa','QUEUE_STATUS.json':'{}'}
    if status_only:files={'QUEUE_STATUS.json':'{}','CADENCE_STATUS.json':'{}'}
    if change:change(files)
    b=io.BytesIO()
    with zipfile.ZipFile(b,'w') as z:
        for k,v in files.items():z.writestr(k,v)
        if duplicate:z.writestr('PLAN.json','{}')
    data=b.getvalue()
    return data,{'id':456,'name':'ARTMOTION_BANK_123','expired':False,'workflow_run':{'id':123},'size_in_bytes':len(data),'digest':'sha256:'+sha(data)}

class TestArchive(unittest.TestCase):
    def test_create_and_reuse(self):
        d,m=sample();f=Fake()
        self.assertTrue(archive(f,d,m,123,True)['created'])
        self.assertFalse(archive(f,d,m,123,True)['created'])
        self.assertEqual(f.puts,1)
    def test_readonly(self):
        d,m=sample();f=Fake()
        with self.assertRaisesRegex(Hold,'READBACK_ONLY'):archive(f,d,m,123)
        self.assertEqual(f.puts,0)
    def test_public(self):
        d,m=sample();f=Fake(public=True)
        with self.assertRaisesRegex(Hold,'PRIVACY'):archive(f,d,m,123,True)
        self.assertEqual(f.puts,0)
    def test_tampered_zip(self):
        d,m=sample()
        with self.assertRaisesRegex(Hold,'ARTIFACT_INTEGRITY'):verify(d+b'x',m,123)
    def test_missing_digest(self):
        d,m=sample();del m['digest']
        with self.assertRaisesRegex(Hold,'DIGEST_MISSING'):verify(d,m,123)
    def test_wrong_run(self):
        d,m=sample()
        with self.assertRaises(Hold):verify(d,m,124)
    def test_missing_receipt(self):
        d,m=sample(lambda f:f.pop('RECEIPT.json'))
        with self.assertRaisesRegex(Hold,'INCOMPLETE'):verify(d,m,123)
    def test_raw_mismatch(self):
        d,m=sample(lambda f:f.update({'ORIGINAL.mp4':b'bad'}))
        with self.assertRaisesRegex(Hold,'RAW_HASH'):verify(d,m,123)
    def test_duplicate(self):
        d,m=sample(duplicate=True)
        with self.assertRaisesRegex(Hold,'DUPLICATE'):verify(d,m,123)
    def test_status_only(self):
        d,m=sample(status_only=True);f=Fake()
        self.assertEqual(archive(f,d,m,123,True)['status'],'NO_NEW_CLIP')
        self.assertEqual(f.puts,0)
    def test_uncertain_put(self):
        d,m=sample();f=Fake(put_status=503)
        with self.assertRaisesRegex(Hold,'PUT_UNCONFIRMED'):archive(f,d,m,123,True)
        self.assertEqual(f.puts,1)
    def test_readback(self):
        d,m=sample();f=Fake(readback=b'wrong')
        with self.assertRaisesRegex(Hold,'READBACK_MISMATCH'):archive(f,d,m,123,True)

    def test_missing_queue_status_rejected_for_current_run(self):
        d,m=sample(lambda f:f.pop('QUEUE_STATUS.json'))
        with self.assertRaisesRegex(Hold,'INCOMPLETE'):verify(d,m,123)
