import hashlib
import io
import json
import unittest
import zipfile

from src.video_library_social_backfill_v1 import RecoveryBlocked, audit_zip

MP4=b"\x00\x00\x00\x18ftypisom"+b"A"*125000
KEY="ARTVISION_TEST_MP4.mp4"
SHA=hashlib.sha256(MP4).hexdigest()


def bundle(files):
    b=io.BytesIO()
    with zipfile.ZipFile(b,"w",zipfile.ZIP_DEFLATED) as z:
        z.writestr(KEY,MP4)
        for k,v in files.items():
            z.writestr(k,v)
    return b.getvalue()


class SafeBackfill(unittest.TestCase):
    def test_exact_master_and_four_platforms(self):
        posts={f"POST_{p}.txt":("Post originale "+p+" dedicato all'opera ").encode()
               for p in ("FACEBOOK","INSTAGRAM","TIKTOK","YOUTUBE")}
        got=audit_zip(bundle(posts),KEY,SHA,len(MP4))
        self.assertEqual(got["status"],"READY_PRIVATE_TEXT_ATTACHMENT_ONLY")
        self.assertEqual(got["original_post_attachment_count"],4)
        self.assertFalse(got["r2_sha256_independently_verified"])
        self.assertEqual({i["name"] for i in got["attachments"]},set(posts))

    def test_read_existing_json_and_legacy_names(self):
        a={"SOCIAL_POSTS.json":json.dumps({"video_key":KEY,"facebook":"Opera storica"}),
           "Artist_Post_Instagram.txt":"Testo originale Instagram",
           "SOCIAL_POSTS_4.txt":"Facebook: uno\nInstagram: due\nTikTok: tre\nYouTube Shorts: quattro"}
        got=audit_zip(bundle(a),KEY,SHA,len(MP4))
        self.assertEqual(got["original_post_attachment_count"],3)

    def test_wrong_source_hash_refused(self):
        with self.assertRaisesRegex(RecoveryBlocked,"SHA256"):
            audit_zip(bundle({"POST_FACEBOOK.txt":"original"}),KEY,"0"*64,len(MP4))

    def test_wrong_key_or_size_refused(self):
        with self.assertRaises(RecoveryBlocked):
            audit_zip(bundle({"POST_FACEBOOK.txt":"original"}),"OTHER.mp4",SHA,len(MP4))
        with self.assertRaises(RecoveryBlocked):
            audit_zip(bundle({"POST_FACEBOOK.txt":"original"}),KEY,SHA,len(MP4)+1)

    def test_other_video_json_refused(self):
        with self.assertRaisesRegex(RecoveryBlocked,"another master"):
            audit_zip(bundle({"SOCIAL_POSTS.json":json.dumps({"video_key":"OTHER.mp4",
                            "facebook":"wrong video"})}),KEY,SHA,len(MP4))

    def test_conflicting_basenames_refused(self):
        b=io.BytesIO()
        with zipfile.ZipFile(b,"w") as z:
            z.writestr(KEY,MP4)
            z.writestr("a/POST_FACEBOOK.txt","Version one")
            z.writestr("b/POST_FACEBOOK.txt","Version two")
        with self.assertRaisesRegex(RecoveryBlocked,"conflicting"):
            audit_zip(b.getvalue(),KEY,SHA,len(MP4))

    def test_multi_video_refused(self):
        b=io.BytesIO(bundle({"POST_FACEBOOK.txt":"Original"}))
        with zipfile.ZipFile(b,"a") as z:
            z.writestr("ANOTHER.mp4",b"\x00"*120000)
        with self.assertRaisesRegex(RecoveryBlocked,"multiple MP4"):
            audit_zip(b.getvalue(),KEY,SHA,len(MP4))

    def test_empty_posts_do_not_fake_completeness(self):
        result=audit_zip(bundle({}),KEY,SHA,len(MP4))
        self.assertEqual(result["status"],"NO_ORIGINAL_TEXT_FOUND")
        self.assertEqual(result["attachments"],[])


if __name__=="__main__":
    unittest.main()
