from datetime import datetime
from pathlib import Path
import sys
import unittest

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "skills/market-report/scripts")
)
from review import CN, report


def ms(day, hour=15):
    return int(datetime(2026, 1, day, hour, tzinfo=CN).timestamp() * 1000)


def fixture():
    symbols = ["600001.SH", "600002.SH", "600003.SH"]
    bars = {"timestamp": [ms(i, 0) for i in (6, 7, 8, 9)], "close": [10, 10, 11, 12.1]}
    return {
        "day": "2026-01-09",
        "quotes": [
            dict(
                symbol=s,
                timestamp=ms(9),
                last_price=p,
                high=h,
                low=p,
                prev_close=11,
                volume=5,
                ext={"name": "测试|股"},
            )
            for s, p, h in zip(symbols, [12.1, 9.9, 11], [12.1, 10, 12.1])
        ],
        "instruments": [
            dict(
                symbol=s,
                ext={"limit_up": 12.1, "limit_down": 9.9, "listing_date": "2020-01-01"},
            )
            for s in symbols
        ],
        "history": {"000001.SH": bars, "600001.SH": bars},
    }


class TestReview(unittest.TestCase):
    def test_counts(self):
        text = report(fixture(), {})
        for value in (
            "涨停 1 家",
            "跌停 1 家",
            "炸板 1 家",
            "炸板率 50.0%",
            "### 2 板 · 1 家",
            "估算",
            "600002.SH",
            "600003.SH",
        ):
            self.assertIn(value, text)
        self.assertNotIn("测试|股", text)

    def test_evidence(self):
        e = {"name": "题材甲", "source": "https://example.org/a"}
        text = report(
            fixture(),
            {
                "day": "2026-01-09",
                "themes": {"600001.SH": [e, e], "600002.SH": [e]},
                "upper": {
                    "2026-01-08": {"600001.SH": 11},
                    "2026-01-07": {"600001.SH": 11},
                },
            },
        )
        self.assertIn("| 题材甲 | 1 | 1 | 0 | 1 |", text)
        self.assertIn("核验", text)
        with self.assertRaises(ValueError):
            report(fixture(), {"day": "2025-01-01"})

    def test_unsupported_history(self):
        for reason in ("missing", "st", "gap", "wrongclose", "new"):
            d = fixture()
            if reason == "missing":
                d["history"] = {}
            if reason == "st":
                d["quotes"][0]["ext"]["name"] = "*ST测试"
            if reason == "gap":
                d["history"]["600001.SH"] = {
                    "timestamp": [ms(7), ms(9)],
                    "close": [11, 12.1],
                }
            if reason == "wrongclose":
                d["history"]["600001.SH"]["close"][-1] = 10
            if reason == "new":
                d["instruments"][0]["ext"]["listing_date"] = "2026-01-08"
            text = report(d, {})
            self.assertIn("### 板数待核", text)
            self.assertNotIn("### 1 板", text)

    def test_unusable_rows(self):
        for r in (
            {"volume": 0},
            {"timestamp": ms(8)},
            {"timestamp": ms(9, 11)},
            {"last_price": None},
        ):
            d = fixture()
            d["quotes"][0].update(r)
            self.assertIn("涨停 0 家", report(d, {}))
        d = fixture()
        d["quotes"].append(d["quotes"][0])
        self.assertIn("涨停 0 家", report(d, {}))

    def test_incomplete_limits(self):
        d = fixture()
        d["instruments"].pop(0)
        self.assertIn("限价缺失或冲突 1 家", report(d, {}))
        self.assertIn("涨停 0 家", report(d, {}))

    def test_six_levels(self):
        d = fixture()
        d["history"]["600001.SH"] = d["history"]["000001.SH"] = {
            "timestamp": [ms(i) for i in range(1, 10)],
            "close": [10] * 8 + [12.1],
        }
        upper = {
            f"2026-01-0{i}": {"600001.SH": 10 if i >= 4 else 11} for i in range(1, 9)
        }
        text = report(d, {"day": d["day"], "upper": upper})
        self.assertIn("6 板 1 家 · 5 板 0 家", text)

    def test_attempt_and_missed_promotion(self):
        d = fixture()
        d["broad"] = True
        s = "600003.SH"
        d["history"][s] = d["history"]["000001.SH"] = {
            "timestamp": [ms(i) for i in range(3, 10)],
            "close": [10, 10, 10, 10, 10, 11, 11],
        }
        upper = {f"2026-01-0{i}": {s: 11 if i in (4, 8) else 10} for i in range(4, 9)}
        text = report(d, {"day": d["day"], "upper": upper})
        self.assertIn("| 4 进 5 | 1 | — | 测试 股 600003.SH", text)
        self.assertIn("| 4 板 | 0/1", text)
        self.assertNotIn("### 5 板", text)
        d["quotes"][2]["high"] = 11
        self.assertIn(
            "| 4 板 | 0/1 (0.0%) | — | — | 测试 股 600003.SH",
            report(d, {"day": d["day"], "upper": upper}),
        )

    def test_topic_members_and_minutes(self):
        d = fixture()
        stamps = [ms(9, 9) + (30 + i) * 60000 for i in [*range(121), *range(211, 331)]]
        names = {}
        for i in range(4, 9):
            s = f"60000{i}.SH"
            names[s] = [{"name": "主题", "source": "https://example.org"}]
            d["quotes"].append(dict(d["quotes"][0], symbol=s))
            d["instruments"].append(dict(d["instruments"][0], symbol=s))
            d["history"][s] = d["history"]["600001.SH"]
        d["minutes"] = {
            s: {"timestamp": stamps, "high": [12.1] * 241, "close": [11] + [12.1] * 240}
        }
        e = {"day": d["day"], "themes": names}
        text = report(d, e).split("### 主题 · 涨停 5 家")[1]
        for code in names:
            self.assertIn(code, text)
        self.assertIn("09:30 | 09:31", text)
        stamps.pop()
        self.assertNotIn("09:30 | 09:31", report(d, e))
