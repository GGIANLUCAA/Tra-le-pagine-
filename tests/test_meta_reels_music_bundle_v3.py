import copy
import hashlib
import tempfile
import unittest
from pathlib import Path
from tools.meta_reels_music_bundle_v3 import verify_music_bundle
from tools.meta_reels_worker_v3 import Hold
from test_meta_reels_gate_v3 import fixtures

class MusicBundleTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.m=fixtures()[0]
        self.t=self.m["music_tracks"][0]
        for field in ("source","stem","license"):
            p=self.root/(field+".bin")
            p.write_bytes(field.encode())
            self.t[field+"_file"]=p.name
            self.t[field+"_sha256"]=hashlib.sha256(p.read_bytes()).hexdigest()
    def test_exact_bytes(self):
        self.assertTrue(verify_music_bundle(self.root,self.m))
    def test_changed_files(self):
        for field in ("source","stem","license"):
            with self.subTest(field=field):
                p=self.root/self.t[field+"_file"]
                original=p.read_bytes()
                p.write_bytes(b"changed")
                with self.assertRaises(Hold):verify_music_bundle(self.root,self.m)
                p.write_bytes(original)
    def test_missing_and_escape(self):
        for v in (None,"../outside",str(self.root/"source.bin")):
            with self.subTest(v=v):
                m=copy.deepcopy(self.m);m["music_tracks"][0]["source_file"]=v
                with self.assertRaises(Hold):verify_music_bundle(self.root,m)
    def test_quarantined(self):
        self.t["title"]="Calmant"
        with self.assertRaises(Hold):verify_music_bundle(self.root,self.m)
    def test_missing_license_hash(self):
        del self.t["license_sha256"]
        with self.assertRaises(Hold):verify_music_bundle(self.root,self.m)
