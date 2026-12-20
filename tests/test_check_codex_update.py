import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch
from tools import check_codex_update as c


class UpdateCheck(unittest.TestCase):
    def test_compare(self):
        self.assertGreater(c.number("v0.10.0"),c.number("0.9.1"))
        with self.assertRaises(ValueError):c.number("latest")

    def test_grace(self):
        for values,code in [([(0,2,0)],0),([(0,1,4),(0,2,0)],0),([(0,1,4)]*2,1)]:
            out=io.StringIO()
            with patch.object(c,"installed",side_effect=values),patch.object(c.time,"sleep"),patch.object(c.urllib.request,"urlopen",return_value=io.BytesIO(b'{"tag_name":"v0.2.0"}')),redirect_stdout(out):
                self.assertEqual(c.check(True),code)
                self.assertEqual("upgrade" in out.getvalue(),code==1)
