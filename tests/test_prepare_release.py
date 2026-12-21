import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tools import prepare_release as release

SCRIPT = Path(release.__file__).resolve()


class ReleaseTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.repo = root / "repo"
        self.repo.mkdir()
        self.notes, self.output = root / "notes", root / "output"
        self.git("init", "-q")
        for path in release.MANIFESTS:
            self.write(path, '{"version": "0.2.9"}')
        self.write(release.RENDERER, 'GENERATOR = "market-report v0.2.9"')
        self.commit("initial")
        self.git("tag", "v0.2.9")

    def write(self, path, value):
        dest = self.repo / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(value, encoding="utf-8")

    def git(self, *args):
        return subprocess.check_output(
            ["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
             "-c", "commit.gpgsign=false", *args], text=True, cwd=self.repo
        )

    def commit(self, title):
        self.git("add", ".")
        self.git("commit", "-qm", title)

    def plan(self, fails=False):
        result = subprocess.run(
            [sys.executable, SCRIPT, "--notes", self.notes, "--output", self.output],
            cwd=self.repo, text=True, capture_output=True,
        )
        if fails:
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(self.output.exists())
        else:
            self.assertEqual(result.returncode, 0, result.stderr)
            return self.output.read_text().splitlines()[-1]

    def test_patch_notes_retry_and_no_duplicate(self):
        self.write("skills/data-quality/SKILL.md", "sample")
        self.commit("补充检查范围")
        self.assertEqual(self.plan(), "version=0.2.10")
        for path in release.MANIFESTS:
            self.assertEqual(json.loads((self.repo / path).read_text())["version"], "0.2.10")
        self.assertIn("market-report v0.2.10", (self.repo / release.RENDERER).read_text())
        notes = self.notes.read_text()
        self.assertIn("补充检查范围", notes)
        self.assertIn("data-quality", notes)
        self.commit("Release v0.2.10")
        self.assertEqual(self.plan(), "version=0.2.10")
        self.git("tag", "v0.2.10")
        self.assertEqual(self.plan(), "version=")

    def test_channel_only_update_does_not_release(self):
        self.write("channels.json", "{}")
        self.write("tools/distribute.py", "# retry policy")
        self.commit("channels")
        self.assertEqual(self.plan(), "version=")
        self.assertFalse(self.notes.exists())

    def test_skillhub_edition_change_is_releasable(self):
        self.write("tools/skillhub_edition.py", "# new SkillHub edition")
        self.commit("SkillHub 调用名增加前缀")
        self.assertEqual(self.plan(), "version=0.2.10")
        self.assertIn("SkillHub 调用名增加前缀", self.notes.read_text())

    def test_refuse_dirty_checkout_or_manifest_mismatch(self):
        self.write(release.MANIFESTS[0], '{"version":"0.3.0"}')
        self.plan(fails=True)
        self.commit("mismatch")
        self.plan(fails=True)

    def test_no_partial_edits_if_renderer_missing_version(self):
        self.write(release.RENDERER, "# no version")
        self.commit("bad renderer")
        self.plan(fails=True)
        self.assertEqual(self.git("status", "--porcelain"), "")
