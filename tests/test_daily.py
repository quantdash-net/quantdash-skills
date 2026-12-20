import datetime as dt
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "skills/market-report/scripts")
)
from daily import CN, FIELDS, STAGES, WIDE, INDUSTRY, generate, template, save


def sample():
    date = dt.datetime(2025, 3, 17, tzinfo=CN)
    dates = sorted(
        date - dt.timedelta(days=i)
        for i in range(15)
        if (date - dt.timedelta(days=i)).weekday() < 5
    )

    def ms(t):
        return int(t.timestamp() * 1000)

    symbol = "600001.SH"
    b = dict(
        timestamp=list(map(ms, dates)),
        open=[10] * 11,
        high=[11] * 11,
        low=[9] * 11,
        close=[10] * 11,
        amount=[100000000] * 11,
    )
    ts = [
        ms(date + dt.timedelta(minutes=570 + i))
        for i in [*range(121), *range(211, 331)]
    ]
    m = dict(timestamp=ts, close=[10] * 241)
    data = dict(
        day="2025-03-17",
        broad=True,
        quotes=[
            dict(
                symbol=symbol,
                ext=dict(name="样本股"),
                last_price=11,
                high=11,
                low=10,
                open=10,
                volume=10,
                amount=1000,
                prev_close=10,
                timestamp=ms(date + dt.timedelta(hours=15)),
            )
        ],
        instruments=[
            dict(
                symbol=symbol,
                ext=dict(
                    limit_up=11,
                    limit_down=9,
                    float_shares=100000000,
                    listing_date="2020-01-01",
                ),
            )
        ],
        history={k: b for k in [*WIDE, *INDUSTRY]},
        minutes={k: m for k in WIDE},
    )
    data["minutes"][symbol] = dict(timestamp=ts, high=[11] * 241, close=[11] * 241)
    data["history"][symbol] = dict(b, close=[10] * 10 + [11])
    e = template(data["day"])
    e.update(
        next_session="2025-03-18",
        theme_asof=data["day"],
        themes={symbol: [dict(name="示例行业", source="https://example.org/a")]},
    )
    e["analysis"] = {k: k + " 示例文本" for k in FIELDS}
    e["watch"] = e["signals"] = dict.fromkeys(STAGES, "样本观察")
    e["news"] = [
        dict(
            published=f"2025-03-17T{i}:00:00+08:00",
            title=f"消息{i}",
            publisher="示例",
            url=f"https://example.org/{i}",
            summary="信息",
            view="分析",
        )
        for i in (10, 11, 13, 16, 19)
    ]
    return data, e


class DailyTest(unittest.TestCase):
    def test_new_session(self):
        d, e = sample()
        md, page = generate(d, e)
        self.assertEqual(md.count("\n## "), 17)
        self.assertEqual(page.count("<details "), 10)
        self.assertEqual(page.count('class="news"'), 5)
        self.assertIn("2025-03-17　星期一", page)
        self.assertIn("<svg", page)
        self.assertIn("附录 A　示例行业", md)
        self.assertIn("首板 | 09:30", md)
        self.assertNotIn("海南自贸", page)
        self.assertNotIn("草稿", md)

    def test_renderer_version_in_both_formats(self):
        for draft in (False, True):
            with self.subTest(draft=draft):
                md, page = generate(*sample(), draft=draft)
                manifest = Path(__file__).resolve().parents[1] / ".codex-plugin/plugin.json"
                label = "market-report v" + json.loads(manifest.read_text(encoding="utf-8"))["version"]
                self.assertIn(label, md.split("## ", 1)[0].splitlines())
                self.assertIn(f"</h1><em>{label}</em>", page)
                for doc in (md, page):
                    self.assertEqual(doc.count(label), 1)
                    self.assertEqual("草稿" in doc, draft)

    def test_news_validation(self):
        for bad in [
            "2025-03-17T21:05:00+08:00",
            "2025-03-16T10:00:00+08:00",
            "2025-03-17T10:00:00",
        ]:
            d, e = sample()
            e["news"][0]["published"] = bad
            with self.assertRaises(ValueError):
                generate(d, e)

    def test_source(self):
        for bad in [
            "javascript:alert(1)",
            "https://example.org/11",
            "https://user:pass@example.org",
            "https://example.org/?token=private",
        ]:
            d, e = sample()
            e["news"][0]["url"] = bad
            with self.assertRaises(ValueError):
                generate(d, e)

    def test_fail_closed(self):
        for missing in [
            "news",
            "analysis",
            "watch",
            "themes",
            "signals",
            "next_session",
        ]:
            d, e = sample()
            del e[missing]
            with self.assertRaises(ValueError):
                generate(d, e)
            md, page = generate(d, e, True)
            for doc in (md, page):
                self.assertIn("草稿", doc)

    def test_minute_gap(self):
        d, e = sample()
        del d["minutes"]["000001.SH"]
        with self.assertRaises(ValueError):
            generate(d, e)
        self.assertNotIn("<svg", generate(d, e, True)[1])

    def test_unsafe_content(self):
        d, e = sample()
        e["news"][0]["summary"] = "<script>alert(1)</script>"
        self.assertNotIn("<script>alert", generate(d, e)[1])

    def test_private_no_clobber(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "test.json"
            save(p, "first")
            with self.assertRaises(FileExistsError):
                save(p, "second")
            self.assertEqual(p.read_text(), "first")
            self.assertEqual(p.stat().st_mode & 0o077, 0)

    def test_collection_to_both_formats(self):
        from review import collect
        from types import SimpleNamespace
        from unittest.mock import patch

        d, e = sample()

        def batch(codes, period, **kwargs):
            pool = d["history"] if period == "1d" else d["minutes"]
            self.assertLessEqual(len(codes), 100)
            return {code: pool[code] for code in codes}

        client = SimpleNamespace(
            quotes=SimpleNamespace(get=lambda **kw: d["quotes"]),
            instruments=SimpleNamespace(get=lambda codes: d["instruments"]),
            klines=SimpleNamespace(batch=batch),
        )
        with patch("review.time.sleep"):
            actual = collect(client, d["day"], minutes=True, broad=True)
        self.assertEqual(actual["errors"], [])
        md, page = generate(actual, e)
        self.assertIn("上证能源", md)
        self.assertIn("示例行业", page)
