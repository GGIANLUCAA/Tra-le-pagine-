"""Offline regression for actual inline importer guards. No network or R2 writes."""
import ast
import pathlib
import re
import textwrap
import unittest

ROOT=pathlib.Path(__file__).resolve().parents[1]
yaml=(ROOT/".github/workflows/video-library-r2-import.yml").read_text()
start=yaml.index("          python3 - <<'PY'\n")+len("          python3 - <<'PY'\n")
end=yaml.index("\n          PY",start)
script=textwrap.dedent(yaml[start:end])
tree=ast.parse(script)
wanted={"archive_video_name","archive_collision_reason","explicit_private_batch_hold"}
nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in wanted]
assert {n.name for n in nodes}==wanted
ns={"re":re,"pathlib":pathlib}
exec(compile(ast.Module(body=nodes,type_ignores=[]),"<isolated importer guards>","exec"),ns)
collision=ns["archive_collision_reason"]
hold=ns["explicit_private_batch_hold"]

class ArchiveGuard(unittest.TestCase):
    def test_distinct_named_masters(self):
        self.assertIsNone(collision(["a/Cordelia.mp4","b/Vibert.mp4"]))
    def test_same_basename_nested(self):
        self.assertTrue(collision(["a/REVIEW.mp4","b/REVIEW.mp4"]))
    def test_case_collision(self):
        self.assertTrue(collision(["a/REVIEW.mp4","b/review.MP4"]))
    def test_sanitized_collision(self):
        self.assertTrue(collision(["a/A+B.mp4","b/A_B.mp4"]))
    def test_duplicate_zip_member(self):
        self.assertTrue(collision(["a/original.mp4","a/original.mp4"]))
    def test_size_namespace(self):
        self.assertTrue(collision(["a/original.mp4","b/original__16223421.mp4"]))
    def test_truncated_extension(self):
        self.assertTrue(collision(["a/"+"A"*190+".mp4"]))
    def test_exact_private_hold(self):
        for name in ("ARTVISION_AUDIO_PREPUBLICATION_BATCH2_4_PRIVATE_REVIEW","ARTVISION_AUDIO_PREPUBLICATION_RECOVERY_2_PRIVATE_REVIEW","ARTVISION_AUDIO_PREPUBLICATION_BATCH_5_PRIVATE_REVIEW"):
            self.assertTrue(hold(name))
    def test_normal_review_unaffected(self):
        for name in ("ARTVISION_TANNER_REVIEW","ARTVISION_NEW_PRIVATE_REVIEW","ARTVISION_AUDIO_PREPUBLICATION_BATCH_6_PRIVATE_REVIEW"):
            self.assertFalse(hold(name))
    def test_holds_precede_remote_writes(self):
        loop=script[script.index("for a in artifacts:"):]
        self.assertLess(loop.index("if explicit_private_batch_hold"),loop.index("proof=cf("))
        self.assertLess(loop.index("collision=archive_collision_reason"),loop.index("if upload(fp,safe)"))
        segment=loop[loop.index("if collision:"):loop.index("downloaded+=1")]
        self.assertIn("continue",segment)
        self.assertNotIn("cf(",segment)
    def test_install_only_gate_keeps_ordinary_schedule(self):
        gates=[line.strip() for line in yaml.splitlines() if line.startswith("    if:")]
        self.assertIn("github.event_name != 'push' || !contains(github.event.head_commit.message, '[library-guard-install-only]')",gates[0])
        self.assertIn("cron: '17 * * * *'",yaml)
        self.assertIn("github.event_name == 'push' && contains(github.event.head_commit.message, '[targeted-backfill-20261104]')",gates[1])
        self.assertIn("github.event_name == 'push' && contains(github.event.head_commit.message, 'deliver five verified V368 MP4 directly')",gates[2])
    def test_existing_rights_gate_remains(self):
        self.assertIn("blocked=explicit_archive_block_reason(outer,a['name'])",script)
        self.assertIn("approved,why=publication_gate(z,videos)",script)

if __name__=="__main__":
    unittest.main()
