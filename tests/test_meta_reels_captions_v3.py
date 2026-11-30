import hashlib
import tempfile
import unittest
from pathlib import Path
from tools.meta_reels_captions_v3 import LOCALES,parse,validate_bundle,manifest_ok,readback_ok

RAW=b"1\n00:00:00,000 --> 00:00:02,000\nA painting.\n\n2\n00:00:02,100 --> 00:00:04,000\nA story.\n"
class CaptionTests(unittest.TestCase):
    def manifest(self):
        return dict(subtitle_sha256={k:hashlib.sha256(RAW).hexdigest() for k in LOCALES},
                    subtitle_default_locale="it_IT",subtitle_translation_reviewed=True)
    def test_valid(self):
        self.assertEqual(parse(RAW,4000),[(0,2000),(2100,4000)])
    def test_invalid(self):
        for raw in (b"",RAW.replace(b"02,100",b"01,100"),RAW.replace(b"A painting.",b"x"*43),RAW.replace(b"02,000",b"00,100"),RAW.replace(b"2\n00:",b"3\n00:")):
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError):parse(raw,4000)
        with self.assertRaises(ValueError):parse(RAW,3999)
    def test_bundle(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"subtitles";root.mkdir()
            for loc in LOCALES:(root/("reel."+loc+".srt")).write_bytes(RAW)
            m=self.manifest()
            self.assertEqual(validate_bundle(d,m,4000),2)
            p=root/"reel.en_US.srt"
            p.write_bytes(RAW.replace(b"02,100",b"02,200"))
            with self.assertRaisesRegex(ValueError,"SUBTITLE_HASH"):validate_bundle(d,m,4000)
            m["subtitle_sha256"]["en_US"]=hashlib.sha256(p.read_bytes()).hexdigest()
            with self.assertRaisesRegex(ValueError,"SUBTITLE_SYNC"):validate_bundle(d,m,4000)
            p.unlink()
            with self.assertRaisesRegex(ValueError,"SUBTITLE_MISSING"):validate_bundle(d,m,4000)
    def test_readback(self):
        m=self.manifest()
        proof=dict(video_id="123",complete=True,locales=list(LOCALES),default_locale="it_IT",verified_upload_sha256=m["subtitle_sha256"].copy())
        self.assertTrue(readback_ok(m,"123",proof))
        for change in (dict(video_id="456"),dict(complete=False),dict(locales=list(LOCALES[:-1])),dict(default_locale="en_US"),dict(verified_upload_sha256={})):
            self.assertFalse(readback_ok(m,"123",dict(proof,**change)))
        self.assertFalse(manifest_ok(dict(m,subtitle_translation_reviewed=False)))
    def test_gate_requires_native_proof(self):
        from tests.test_meta_reels_gate_v3 import fixtures,NOW
        from tools.meta_reels_gate_v3 import manifest_gate,finish_gate
        m,scan,s,lists=fixtures()
        m.update(format="critico",voice_verified=True)
        self.assertIn("SUBTITLE_MANIFEST_HOLD",manifest_gate(m,NOW)["errors"])
        m.update(self.manifest())
        self.assertIn("SUBTITLE_NATIVE_READBACK_HOLD",finish_gate(m,scan,s,lists)["errors"])
