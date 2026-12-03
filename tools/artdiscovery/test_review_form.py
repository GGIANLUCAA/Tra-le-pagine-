import hashlib
import tempfile
import unittest
from pathlib import Path
from review_form import render

class ReviewFormTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.previews=self.root/"previews"
        self.previews.mkdir()
        data=b"fixture"
        sha=hashlib.sha256(data).hexdigest()
        self.path=self.previews/(sha+".jpg")
        self.path.write_bytes(data)
        self.item={"id":'a"><script>alert(1)</script>',"preview_sha256":sha,
                   "preview_file":self.path.name,"decision":"pending",
                   "aesthetic_raw":9.123456,"title":"Hidden title"}
        self.queue={"count":1,"items":[self.item]}
        self.out=self.root/"review.html"

    def test_blind_and_escaped(self):
        self.assertEqual(render(self.queue,self.previews,self.out),1)
        page=self.out.read_text()
        self.assertNotIn("9.123456",page)
        self.assertNotIn("Hidden title",page)
        self.assertNotIn("<script>alert(1)</script>",page)
        self.assertIn("reviews-artistic.json",page)
        self.assertNotIn("rights_ref",page)
        self.assertIn("Nessuna pubblicazione autorizzata",page)

    def test_corruption(self):
        self.path.write_bytes(b"bad")
        with self.assertRaises(ValueError):
            render(self.queue,self.previews,self.out)
        self.assertFalse(self.out.exists())

    def test_duplicates_and_count(self):
        for queue in ({"count":2,"items":[self.item,self.item]},
                      {"count":0,"items":[self.item]}):
            with self.assertRaises(ValueError):
                render(queue,self.previews,self.out)

    def test_same_preview_under_distinct_ids_rejected(self):
        duplicate = dict(self.item, id="different-work")
        with self.assertRaises(ValueError):
            render({"count":2,"items":[self.item,duplicate]}, self.previews, self.out)
        self.assertFalse(self.out.exists())

    def test_path_escape(self):
        with self.assertRaises(ValueError):
            render({"count":1,"items":[dict(self.item,preview_file="../x.jpg")]},
                   self.previews,self.out)

if __name__=="__main__":
    unittest.main()
