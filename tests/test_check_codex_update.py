import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch
from tools import check_codex_update as c


class UpdateCheck(unittest.TestCase):
    def test_compare(self):
        self.assertGreater(c.number("v0.10.0"), c.number("0.9.1"))
        with self.assertRaises(ValueError):
            c.number("latest")

    def test_grace(self):
        for values, code in [([(0, 2, 0)], 0), ([(0, 1, 4), (0, 2, 0)], 0), ([(0, 1, 4)] * 2, 1)]:
            out = io.StringIO()
            with patch.object(c, "installed", side_effect=values), patch.object(c.time, "sleep"), \
                    patch.object(c.urllib.request, "urlopen", return_value=io.BytesIO(b'{"tag_name":"v0.2.0"}')), \
                    redirect_stdout(out):
                self.assertEqual(c.check(True), code)
                self.assertEqual("upgrade" in out.getvalue(), code == 1)
                self.assertNotIn("plugin add", out.getvalue())


class Refresh(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.market = self.home / "market"
        self.cache = self.home / "plugins/cache/quantdash/quantdash-skills/0.2.1"
        self.config = self.home / "config.toml"
        self.settings = f'[marketplaces.quantdash]\nsource_type="git"\nsource="{c.REPO}.git"\nauto_update=true\n'
        self.config.write_text(self.settings)
        self.before = dict(pluginId=c.PLUGIN, installed=True, enabled=True, version="0.2.0",
                           marketplaceSource=dict(sourceType="git", source=c.REPO),
                           source=dict(source="local", path=str(self.market)))
        self.after = dict(self.before, version="0.2.1")
        self.ok = dict(selectedMarketplaces=["quantdash"], errors=[])
        for root in (self.cache, self.market):
            manifest = root / ".codex-plugin/plugin.json"
            manifest.parent.mkdir(parents=True)
            manifest.write_text(json.dumps(dict(name="quantdash-skills", version="0.2.1")))
        self.skill = self.cache / "skills/market-report/SKILL.md"
        self.skill.parent.mkdir(parents=True)
        self.skill.touch()

    def test_disabled_or_pinned_skips_without_cli(self):
        for settings in (self.settings.replace("true", "false"), self.settings.replace("auto_update=true", ""),
                         self.settings + 'ref="v0.2.0"', self.settings.replace("git", "local"),
                         self.settings.replace(c.REPO, c.REPO + "-fork")):
            self.config.write_text(settings)
            with patch.object(c, "codex") as cli:
                self.assertEqual(c.refresh(self.home, quiet=True), 3)
                cli.assert_not_called()

    def test_no_implicit_install_or_untrusted_refresh(self):
        for items in ([], [dict(self.before, enabled=False)], [dict(self.before, installed=False)],
                      [dict(self.before, marketplaceSource=dict(sourceType="git", source="other"))]):
            with patch.object(c, "codex", return_value=dict(installed=items)) as cli:
                with self.assertRaises((ValueError, LookupError)):
                    c.refresh(self.home)
                cli.assert_called_once_with("list", "-m", "quantdash", cwd=self.home)

    def test_refresh_reloads_installed_path(self):
        for item in (self.before, self.after):
            output = io.StringIO()
            with patch.object(c, "codex", side_effect=[dict(installed=[item]), self.ok,
                                                      dict(installed=[self.after])]) as cli, redirect_stdout(output):
                self.assertEqual(c.refresh(self.home), 0)
                self.assertEqual([call.args for call in cli.call_args_list],
                                 [("list", "-m", "quantdash"), ("marketplace", "upgrade", "quantdash"),
                                  ("list", "-m", "quantdash")])
                self.assertEqual(json.loads(output.getvalue()), dict(previous=item["version"], version="0.2.1",
                                                                     market_report=str(self.skill)))

    def test_all_skills_select_their_own_updated_entry(self):
        entries = list((Path(c.__file__).resolve().parents[1] / "skills").glob("*/SKILL.md"))
        self.assertEqual(len(entries), 12)
        for source in entries:
            name = source.parent.name
            with self.subTest(skill=name):
                instructions = source.read_text(encoding="utf-8")
                self.assertEqual(instructions.count("--refresh --skill "), 1)
                self.assertIn(f"check_codex_update.py\" --refresh --skill {name}`", instructions)
                self.assertIn("`skill_path`", instructions)
                entry = self.cache / "skills" / name / "SKILL.md"
                entry.parent.mkdir(parents=True, exist_ok=True)
                entry.touch()
                out = io.StringIO()
                with patch.object(c, "codex", side_effect=[dict(installed=[self.before]), self.ok,
                                                          dict(installed=[self.after])]), redirect_stdout(out):
                    self.assertEqual(c.refresh(self.home, skill=name), 0)
                self.assertEqual(json.loads(out.getvalue()), dict(previous="0.2.0", version="0.2.1",
                                                                  skill=name, skill_path=str(entry)))

    def test_unknown_skill_never_refreshes(self):
        for name in ("", "../market-report", "/tmp", "not-a-skill", "stock-quotes/.."):
            with patch.object(c, "codex") as cli, self.assertRaises(ValueError):
                c.refresh(self.home, skill=name)
            cli.assert_not_called()

    def test_missing_skill_does_not_fall_back_to_market_report(self):
        with patch.object(c, "codex", side_effect=[dict(installed=[self.before]), self.ok,
                                                  dict(installed=[self.after])]):
            with self.assertRaises(ValueError):
                c.refresh(self.home, skill="stock-quotes")

    def test_no_success_on_error_or_stale_cache(self):
        for result in (dict(self.ok, errors=["offline"]), subprocess.TimeoutExpired("codex", 20),
                       dict(self.ok, selectedMarketplaces=[]), self.ok):
            with patch.object(c, "codex", side_effect=[dict(installed=[self.before]), result,
                                                      dict(installed=[self.before])]):
                with self.assertRaises((ValueError, OSError, subprocess.TimeoutExpired)):
                    c.refresh(self.home)
