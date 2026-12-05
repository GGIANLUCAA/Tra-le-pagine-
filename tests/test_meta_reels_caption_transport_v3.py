import hashlib
import tempfile
import unittest
from pathlib import Path
from tools.meta_reels_captions_v3 import LOCALES
from tools.meta_reels_caption_journal_v3 import CaptionJournal
from tools.meta_reels_caption_transport_v3 import CaptionTransport
from tools.meta_reels_worker_v3 import Hold
from tools.meta_reels_gate_v3 import PAGE

RAW=b"1\n00:00:00,000 --> 00:00:02,000\nPainting.\n"
SHA=hashlib.sha256(RAW).hexdigest()
class Reader:
    version="v27.0"
    published=False
    def __init__(self):
        self.rows=[]
    def _pages(self,version,path,token,fields):
        assert version==self.version and path=="123/captions" and fields=="locale,is_default"
        return iter(self.rows)
    def get(self,vid,fields):
        return dict(id=vid,**{"from":{"id":PAGE}},published=self.published,status={})
class Http:
    def __init__(self,fail=False):self.calls=[];self.fail=fail
    def post(self,url,**kwargs):
        self.calls.append((url,kwargs))
        if self.fail:raise TimeoutError()
        return self
    status_code=200
    def json(self):return {"success":True}
class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name);p=self.root/"subtitles";p.mkdir()
        for loc in LOCALES:(p/("reel."+loc+".srt")).write_bytes(RAW)
        self.m=dict(owner_authorized=True,page_id=PAGE,export_sha256="b"*64,
            subtitle_sha256={k:SHA for k in LOCALES},subtitle_default_locale="it_IT",subtitle_translation_reviewed=True)
        self.receipt=dict(video_id="123",sha256="b"*64,exact_upload_verified=True)
        self.reader=Reader();self.http=Http();self.j=CaptionJournal(self.root/"journal.db")
    def tearDown(self):
        self.j.close();self.temp.cleanup()
    def send(self,observed=None,enabled=True):
        return CaptionTransport(self.reader,self.http,"test-not-a-token",self.j,enabled).upload("123",self.m,self.receipt,self.root,2000,observed or [])
    def test_six_uploads_and_read_only_resume(self):
        self.assertEqual(self.send(),"UPLOAD_ACK_ONLY")
        self.assertEqual(len(self.http.calls),6)
        for loc,(url,kw) in zip(tuple(x for x in LOCALES if x!="it_IT")+("it_IT",),self.http.calls):
            self.assertTrue(url.endswith("/123/captions"))
            self.assertEqual(kw["files"]["captions_file"][0],"reel."+loc+".srt")
            self.assertEqual(kw["files"]["captions_file"][2],"text/plain")
            self.assertEqual(kw["data"],{"default_locale":"it_IT" if loc=="it_IT" else "none"})
            self.assertFalse(kw["allow_redirects"])
        self.assertEqual(self.send(list(LOCALES)),"UPLOAD_ACK_ONLY")
        self.assertEqual(len(self.http.calls),6)
    def test_uncertain_no_retry_after_reopen(self):
        self.http.fail=True
        with self.assertRaisesRegex(Hold,"CAPTION_WRITE_UNCERTAIN"):self.send()
        self.j.close();self.j=CaptionJournal(self.root/"journal.db");self.http.fail=False
        with self.assertRaisesRegex(Hold,"CAPTION_INTENT_ALREADY_EXISTS"):self.send()
        self.assertEqual(len(self.http.calls),1)
    def test_existing_unowned_track(self):
        with self.assertRaisesRegex(Hold,"CAPTION_EXISTING_UNRECONCILED"):self.send(["it_IT"])
        self.assertEqual(len(self.http.calls),0)
    def test_no_public_or_disabled_writes(self):
        with self.assertRaisesRegex(Hold,"CAPTION_WRITE_DISABLED"):self.send(enabled=False)
        self.reader.published=True
        with self.assertRaisesRegex(Hold,"CAPTION_PRIVATE_DRAFT_REQUIRED"):self.send()
        self.assertEqual(len(self.http.calls),0)
    def test_wrong_media(self):
        self.receipt["sha256"]="c"*64
        with self.assertRaisesRegex(Hold,"CAPTION_MEDIA_RECEIPT_HOLD"):self.send()
        self.assertEqual(len(self.http.calls),0)
    def test_missing_acknowledged_track(self):
        self.send()
        with self.assertRaisesRegex(Hold,"CAPTION_READBACK_MISSING"):self.send()
        self.assertEqual(len(self.http.calls),6)

    def verify(self):
        return CaptionTransport(self.reader,self.http,"test-not-a-token",self.j,True).verify_readback("123",self.m,self.receipt)
    def test_late_missing_ack_is_preflight_hold(self):
        self.assertTrue(self.j.claim("123","it_IT",SHA))
        self.assertTrue(self.j.ack("123","it_IT",SHA))
        with self.assertRaisesRegex(Hold,"CAPTION_READBACK_MISSING"):
            self.send([])
        self.assertFalse(self.http.calls)
        self.assertTrue(self.j.claim("123","en_US",SHA))

    def test_native_readback_with_exact_ack(self):
        self.send()
        self.reader.rows=[dict(locale=x,is_default=x=="it_IT") for x in LOCALES]
        proof=self.verify()
        self.assertTrue(proof["complete"])
        self.assertEqual(proof["default_locale"],"it_IT")
        self.assertEqual(proof["verified_upload_sha256"],self.m["subtitle_sha256"])
        self.assertEqual(len(self.http.calls),6)
    def test_wrong_default_and_duplicate_hold(self):
        self.send()
        self.reader.rows=[dict(locale=x,is_default=x=="en_US") for x in LOCALES]
        with self.assertRaisesRegex(Hold,"CAPTION_READBACK_INCOMPLETE"):self.verify()
        self.reader.rows=[dict(locale=x,is_default=x=="it_IT") for x in LOCALES[:-1]]+[dict(locale="en_US",is_default=False)]
        with self.assertRaisesRegex(Hold,"CAPTION_READBACK_INCOMPLETE"):self.verify()
    def test_native_tracks_without_exact_ack_hold(self):
        self.reader.rows=[dict(locale=x,is_default=x=="it_IT") for x in LOCALES]
        with self.assertRaisesRegex(Hold,"CAPTION_ACK_MISSING"):self.verify()
        self.assertFalse(self.http.calls)
