import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import profile as htf

class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old = os.environ.get("HTF_STATE_DIR")
        os.environ["HTF_STATE_DIR"] = self.tmp.name
    def tearDown(self):
        if self.old is None:
            os.environ.pop("HTF_STATE_DIR", None)
        else:
            os.environ["HTF_STATE_DIR"] = self.old
        self.tmp.cleanup()
    def test_persistence_and_conflict(self):
        s = htf.read_state(); s["enabled"] = True; htf.save_state(s)
        first = htf.learn(s, "tone", "plain", "general", "durable")
        htf.learn(s, "tone", "formal", "business", "durable")
        self.assertEqual(htf.relevant(htf.read_state(), "business")[0]["feedback"], "formal")
        self.assertEqual(htf.relevant(htf.read_state(), "literary")[0]["id"], first)
        htf.learn(s, "tone", "direct", "general", "durable")
        self.assertEqual(htf.relevant(htf.read_state(), "literary")[0]["feedback"], "direct")
    def test_opt_in(self):
        s = htf.read_state()
        self.assertIsNone(htf.learn(s, "tone", "plain", "general", "durable"))
        s["enabled"] = True
        self.assertIsNone(htf.learn(s, "tone", "plain", "general", "task"))
        self.assertFalse(htf.store_path().exists())
    def test_partial_archive(self):
        p = Path(self.tmp.name) / "profile.zip"
        with zipfile.ZipFile(p, "w") as z:
            z.writestr("folder/PERSONAL-VOICE.md", "Plain style")
        r = htf.load_profile(p)
        self.assertEqual(len(r["missing"]), 7)
        self.assertEqual(r["files"]["PERSONAL-VOICE.md"], "Plain style")
    def test_traversal(self):
        p = Path(self.tmp.name) / "bad.zip"
        with zipfile.ZipFile(p, "w") as z:
            z.writestr("../PERSONAL-VOICE.md", "bad")
        with self.assertRaises(ValueError):
            htf.load_profile(p)
    def test_duplicate(self):
        p = Path(self.tmp.name) / "bad.zip"
        with zipfile.ZipFile(p, "w") as z:
            z.writestr("a/PERSONAL-VOICE.md", "a")
            z.writestr("b/PERSONAL-VOICE.md", "b")
        with self.assertRaises(ValueError):
            htf.load_profile(p)
if __name__ == "__main__":
    unittest.main()
