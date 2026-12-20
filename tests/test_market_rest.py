"""No network, SDK installation, credentials or market quota required."""
import io
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_daily import sample
import daily
import review
from rest_client import MarketDataError


def response(data, status=200):
    stream = io.BytesIO(json.dumps({"data": data}).encode())
    stream.status = status
    return stream


class MarketREST(unittest.TestCase):
    def setUp(self):
        self.data, self.evidence = sample()
        self.key = "fixture-key"
        env = patch.dict("os.environ", {"QUANTDASH_API_KEY": self.key}, clear=True)
        env.start()
        self.addCleanup(env.stop)
        self.transport = patch("rest_client.HTTPSConnection")
        self.connect = self.transport.start()
        self.addCleanup(self.transport.stop)
        self.conn = self.connect.return_value
        pause = patch("review.time.sleep")
        self.sleep = pause.start()
        self.addCleanup(pause.stop)

    def collect(self, **kwargs):
        return review.live(self.data["day"], minutes=True, broad=True, **kwargs)

    def test_default_rest_and_explicit_sdk_match_both_reports(self):
        d = self.data
        self.conn.getresponse.side_effect = [
            response(d[k]) for k in ("quotes", "instruments", "history", "minutes")
        ]
        with patch.dict(sys.modules, {"quantdash": None}):
            actual = self.collect()
        self.connect.assert_called_once_with("api.quantdash.net", timeout=25)
        self.conn.close.assert_called_once()
        calls = self.conn.request.call_args_list
        self.assertEqual(len(calls), 4)
        for call in calls:
            self.assertEqual(call.args[0], "GET")
            self.assertNotIn(self.key, call.args[1])
            self.assertEqual(call.kwargs["headers"]["X-API-Key"], self.key)
        urls = [urlsplit(c.args[1]) for c in calls]
        self.assertEqual([u.path for u in urls], [
            "/v1/quotes", "/v1/instruments", "/v1/klines/batch", "/v1/klines/batch"
        ])
        quotes, meta, days, minutes = [parse_qs(u.query) for u in urls]
        self.assertEqual(quotes, {"universes": ["CN_Stock"]})
        self.assertEqual(meta, {"symbols": ["600001.SH"]})
        self.assertEqual(days, dict(symbols=[",".join(d["history"])], period=["1d"],
                                    count=["31"], adjust=["none"]))
        start = review.dt.datetime(2025, 3, 17, 9, tzinfo=review.CN)
        self.assertEqual(minutes, dict(symbols=[",".join(d["minutes"])], period=["1m"],
                                      count=["300"], adjust=["none"],
                                      start_time=[str(int(start.timestamp()) * 1000)],
                                      end_time=[str(int(start.timestamp() + 7 * 3600) * 1000)]))
        sdk = SimpleNamespace(__version__="0.1.0", QuantDash=MagicMock())
        client = sdk.QuantDash.return_value.__enter__.return_value
        client.quotes.get.return_value = d["quotes"]
        client.instruments.get.return_value = d["instruments"]
        client.klines.batch.side_effect = [d["history"], d["minutes"]]
        with patch.dict(sys.modules, {"quantdash": sdk}):
            expected = self.collect(source="sdk")
        sdk.QuantDash.assert_called_once_with(api_key=self.key, base_url="https://api.quantdash.net",
                                              timeout=25, max_retries=0)
        actual["asof"] = expected["asof"]
        self.assertEqual(actual, expected)
        self.assertEqual(daily.generate(actual, self.evidence), daily.generate(expected, self.evidence))

    def test_no_retry_redirect_or_credential_disclosure(self):
        for status in (302, 401, 403, 429, 500):
            with self.subTest(status=status):
                self.conn.reset_mock()
                self.conn.getresponse.return_value = response(self.key, status)
                with self.assertRaises(MarketDataError) as caught:
                    self.collect()
                self.assertEqual(caught.exception.status_code, status)
                self.assertNotIn(self.key, str(caught.exception))
                self.conn.request.assert_called_once()
                self.conn.close.assert_called_once()

    def test_partial_snapshot_on_history_limit(self):
        self.conn.getresponse.side_effect = [
            response(self.data["quotes"]), response(self.data["instruments"]),
            response(self.key, 429),
        ]
        snapshot = self.collect()
        self.assertIn("429", snapshot["errors"][0])
        self.assertNotIn(self.key, json.dumps(snapshot))
        self.assertEqual(snapshot["quotes"], self.data["quotes"])
        self.assertEqual(self.conn.request.call_count, 3)

    def test_bad_response_stops(self):
        invalid = io.BytesIO(b"not json")
        invalid.status = 200
        for reply in (response({}), response(None), invalid):
            self.conn.getresponse.return_value = reply
            with self.assertRaises(MarketDataError):
                self.collect()

    def test_offline_and_missing_credentials(self):
        with patch.dict("os.environ", {}, clear=True):
            with self.assertRaisesRegex(MarketDataError, "QUANTDASH_API_KEY"):
                self.collect()
            with patch.dict(sys.modules, {"quantdash": None}):
                self.assertIn("收盘笔记", daily.generate(self.data, self.evidence)[0])
        with patch.dict(sys.modules, {"quantdash": None}):
            with self.assertRaisesRegex(MarketDataError, "SDK"):
                self.collect(source="sdk")
        self.connect.assert_not_called()
