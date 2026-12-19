import csv
import io
import json
from pathlib import Path
import sys
import unittest

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/screen-premarket-stocks/scripts"))
from screen_premarket import serialize_result


class ExportTest(unittest.TestCase):
    def test_spreadsheet_text(self):
        names = ["=1+1", "+1", "-1", "@foo", "  =2", "\ufeff+3", "\t=4", "\r@a", "\n=1", "＝1", '="a,b"']
        frame = pd.DataFrame({"name": names, "gap_pct": -1.5, "symbol": "000001.SZ"})
        rows = list(csv.DictReader(io.StringIO(serialize_result(frame, "csv"))))
        self.assertEqual([row["name"] for row in rows], ["'" + name for name in names])
        self.assertTrue(all(row["gap_pct"] == "-1.5" and row["symbol"] == "000001.SZ" for row in rows))
        self.assertEqual([row["name"] for row in json.loads(serialize_result(frame, "json"))], names)

    def test_plain_text_and_missing_values(self):
        frame = pd.DataFrame({"name": ['股票,"A"', None], "score": [0, 2]})
        rows = list(csv.reader(io.StringIO(serialize_result(frame, "csv"))))
        self.assertEqual(rows, [["name", "score"], ['股票,"A"', "0"], ["", "2"]])

class ReportSafetyTest(unittest.TestCase):
    def test_markdown(self):
        from screen_premarket import _format_markdown_value as fmt
        for label in ["a|b", "a\nb", "a\rb", "`break", "<img>", "\u202ex", "x"*65]:
            self.assertEqual(fmt("name", label), "(invalid label)")
        self.assertEqual(fmt("name", "浦发银行"), "`浦发银行`")
        self.assertEqual(fmt("name", "[link](url)"), "`[link](url)`")
        self.assertEqual(fmt("symbol", "600000.SH"), "600000.SH")
        self.assertEqual(fmt("symbol", "A\n|B"), "unknown")
        self.assertEqual(fmt("quote_time", "09:20:00"), "09:20:00")
        self.assertEqual(fmt("quote_time", "09:00\n---"), "unknown")

    def test_create_only(self):
        from tempfile import TemporaryDirectory
        from screen_premarket import write_report
        with TemporaryDirectory() as d:
            path = Path(d)/"reports"/"test.md"
            write_report(path, "original")
            with self.assertRaises(FileExistsError):
                write_report(path, "replacement")
            self.assertEqual(path.read_text(), "original")
