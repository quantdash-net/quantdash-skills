"""Exercise the exact two demo deliverables, the simulated market and the live boundary."""

import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/market-report/scripts"
sys.path.insert(0, str(SCRIPTS))
import daily
import demo
import review


class MarketDemoTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snapshot, cls.edit = demo.lesson()
        cls.md, cls.page = daily.generate(cls.snapshot, cls.edit, _demo=True)

    def test_signed_as_teaching_and_self_contained(self):
        for doc in self.md, self.page:
            self.assertIn("合成教学样例", doc[:180])
            self.assertIn("200 只虚构股票", doc)
            self.assertIn("不代表当日真实市场", doc)
            self.assertIn(daily.GENERATOR, doc)
            self.assertNotRegex(doc, r"https?://|lesson-\d+|草稿|待补充|QuantDash · CN_Stock")
            self.assertEqual(doc.count("虚构事件 "), 5)
            for index in [*review.WIDE.values(), *review.INDUSTRY.values()]:
                self.assertIn(index, doc)
            for letter in "ABCDEFG":
                self.assertIn("附录 " + letter, doc)
            for term in ["三条观察线", "转为积极", "保持中性", "进一步防守", "冲 4 板", "连板中断"]:
                self.assertIn(term, doc)
        self.assertEqual(self.page.count("<polyline "), 3)
        self.assertEqual(self.page.count("<details "), 10)
        self.assertEqual(self.md.count("\n## "), 17)
        self.assertIn('id="query"', self.page)
        self.assertIn("article details p", self.page)  # Includes the paragraph-only limit-down list.
        for fragment in re.findall(r'href="#([^"]+)"', self.page):
            self.assertIn(f'id="{fragment}"', self.page)

    def test_numbers_and_turnover(self):
        f = {}
        review.report(self.snapshot, self.edit, facts=f, _demo=True)
        rows = f["rows"]
        self.assertEqual(len(rows), 200)
        self.assertEqual(f["checked"], 200)
        self.assertEqual(sum(r["last_price"] > r["prev_close"] for r in rows.values()), 84)
        self.assertEqual(sum(r["last_price"] < r["prev_close"] for r in rows.values()), 112)
        self.assertEqual([len(f[k]) for k in ("up", "down", "broken", "recovered")], [9, 3, 4, 1])
        self.assertEqual({k: len(v) for k, v in f["cohorts"].items()}, {1: 5, 2: 1, 3: 1})
        self.assertEqual(f["times"]["710001.SH"], ("09:43", "09:51"))
        self.assertEqual(f["times"]["710006.SZ"], ("09:47", "未封"))
        self.assertEqual(f["attempts"]["710006.SZ"], (4, "核验"))
        bars = self.snapshot["history"]
        for venue, index in ((".SH", "000001.SH"), (".SZ", "399001.SZ")):
            self.assertEqual(bars[index]["amount"][-1],
                             sum(q["amount"] for k, q in rows.items() if k.endswith(venue)))
        self.assertEqual(sum(bars[k]["amount"][-1] for k in review.INDUSTRY),
                         bars["000001.SH"]["amount"][-1])
        for symbol, tape in self.snapshot["minutes"].items():
            self.assertEqual(len(tape["close"]), 241)
            self.assertEqual(tape["close"][-1], bars[symbol]["close"][-1])
            if symbol in rows:
                self.assertEqual(max(tape["high"]), rows[symbol]["high"])
                self.assertGreaterEqual(min(tape["close"]), rows[symbol]["low"])
        for doc in self.md, self.page:
            for s in ("上涨 84 家，平盘 4 家，下跌 112 家", "涨跌停股票题材覆盖 12/12",
                      "炸板率 30.8%", "触板股可核分钟线 13/13", "2,000.00 亿元", "42.9%"):
                self.assertIn(s, doc)

    def test_only_explicit_demo_accepts_internal_sources(self):
        data, edit = demo.lesson()
        data["_demo"] = edit["_demo"] = True
        with self.assertRaisesRegex(ValueError, "HTTPS"):
            daily.generate(data, edit)
        edit["news"][0]["url"] = "javascript:alert(1)"
        with self.assertRaisesRegex(ValueError, "内置编号"):
            daily.generate(data, edit, _demo=True)

    def test_demo_still_requires_complete_market(self):
        data, edit = demo.lesson()
        del data["minutes"]["000001.SH"]
        with self.assertRaisesRegex(ValueError, "分钟线"):
            daily.generate(data, edit, _demo=True)

    def test_no_network_or_credentials(self):
        with patch("socket.socket", side_effect=AssertionError("Network disabled")), \
             patch("daily.live", side_effect=AssertionError("No live entry")), \
             patch.dict(os.environ, {"QUANTDASH_API_KEY": "never-include-this-marker"}):
            self.assertEqual(daily.generate(*demo.lesson(), _demo=True), (self.md, self.page))
            self.assertNotIn("never-include-this-marker", self.md + self.page)

    def test_standalone_no_dependencies_no_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / "离线 示例"
            cmd = [sys.executable, "-B", "-S", str(SCRIPTS / "demo.py"), "--out", str(root)]
            env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="ascii")
            env.pop("QUANTDASH_API_KEY", None)
            subprocess.run(cmd, check=True, env=env, capture_output=True)
            self.assertEqual(sorted(p.name for p in root.iterdir()), ["review.html", "review.md"])
            self.assertEqual((root / "review.md").read_text("utf-8"), self.md)
            html = root / "review.html"
            self.assertEqual(html.read_text("utf-8"), self.page)
            html.write_text("existing file", encoding="utf-8")
            again = subprocess.run(cmd, env=env, capture_output=True)
            self.assertNotEqual(again.returncode, 0)
            self.assertEqual(html.read_text("utf-8"), "existing file")
