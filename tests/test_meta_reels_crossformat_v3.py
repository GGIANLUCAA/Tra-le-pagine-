import unittest
from copy import deepcopy
from tools.meta_reels_gate_v3 import PAGE
from tools.meta_reels_worker_v3 import Hold
from tools.meta_reels_crossformat_v3 import reconcile_photo_posts,remaining_unknown_ids

class Reader:
    def __init__(self,rows):self.rows=rows
    def edge(self,edge,fields):return self.rows[edge]

class CrossformatTests(unittest.TestCase):
    def setUp(self):
        self.pid=PAGE+'_12345';self.media='98765'
        self.record={'page_id':PAGE,'format':'photo','canonical_id':'nga:74796','state':'scheduled','post_id':self.pid,'photo_id':self.media,'scheduled_at':'2026-12-08T10:30:00+01:00'}
        p={'id':self.pid,'scheduled_publish_time':self.record['scheduled_at'],'attachments':{'data':[{'target':{'id':self.media},'type':'photo'}]}}
        self.rows={'published_posts':[{'id':'video-post'}],'scheduled_posts':[p],'video_reels':[{'id':'video-id'}]}
        self.initial=deepcopy(self.rows)
        self.known={'video-post','video-id'}
    def check(self,rows=None,records=None,known=None):
        return reconcile_photo_posts(Reader(self.rows if rows is None else rows),self.initial,[self.record] if records is None else records,self.known if known is None else known)
    def test_exact_photo_is_recognized(self):
        result=self.check();self.assertEqual(result,{self.pid})
        self.assertEqual(remaining_unknown_ids(self.initial,self.known,result),set())
    def test_wrong_attachment(self):
        self.rows['scheduled_posts'][0]['attachments']['data'][0]['target']['id']='456'
        with self.assertRaisesRegex(Hold,'PHOTO_ATTACHMENT_MISMATCH'):self.check()
    def test_time_changed(self):
        self.rows['scheduled_posts'][0]['scheduled_publish_time']='2026-12-08T11:30:00+01:00'
        with self.assertRaisesRegex(Hold,'PHOTO_TIME_MISMATCH'):self.check()
    def test_unknown_id_is_not_silently_removed(self):
        self.initial['video_reels'].append({'id':'unknown'})
        self.assertEqual(remaining_unknown_ids(self.initial,self.known,self.check()),{'unknown'})
    def test_crossformat_id_collision(self):
        with self.assertRaisesRegex(Hold,'CROSSFORMAT_ID_COLLISION'):self.check(known=self.known|{self.pid})
    def test_duplicate_photo(self):
        with self.assertRaisesRegex(Hold,'PHOTO_LEDGER_DUPLICATE'):self.check(records=[self.record,self.record])
    def test_missing_native_post(self):
        self.rows['scheduled_posts']=[]
        with self.assertRaisesRegex(Hold,'NATIVE_CALENDAR_CHANGED'):self.check()
    def test_uncertain_receipt(self):
        with self.assertRaisesRegex(Hold,'PHOTO_LEDGER_STATE'):self.check(records=[dict(self.record,state='uncertain')])
    def test_photo_reel_collision(self):
        self.initial['video_reels'].append({'id':self.media})
        with self.assertRaisesRegex(Hold,'PHOTO_REEL_ID_COLLISION'):self.check()
    def test_multiple_attachments_are_rejected(self):
        self.rows['scheduled_posts'][0]['attachments']['data'].append({'target':{'id':'555'}})
        with self.assertRaisesRegex(Hold,'PHOTO_ATTACHMENT_MISMATCH'):self.check()

if __name__=='__main__':unittest.main()
