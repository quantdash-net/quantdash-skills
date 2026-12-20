from email.parser import BytesParser
from email.policy import default
import hashlib
import json
from pathlib import Path
import tempfile
import subprocess
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from zipfile import ZipFile

from tools import distribute as d


def listing(version="0.2.2"):
    return dict(skill=dict(source="community", slug="quantdash-market-report", displayName="每日复盘"),
                owner=dict(handle="quantdash-net"),
                namespace=dict(canonicalName="@user_4b50b63b/quantdash-market-report"),
                latestVersion=dict(version=version))


class Distribution(unittest.TestCase):
    def setUp(self):
        self.files = {"SKILL.md": b"---\nname: market-report\n---\n# doc", "scripts/daily.py": b"report", "LICENSE.md": b"MIT"}

    def test_preview_and_newer_versions_do_not_post(self):
        for channel in d.CHANNELS:
            for v, token in (("0.2.2", None), ("0.2.3", "test"), ("0.2.10", "test")):
                with patch.object(d, "request", return_value=listing(v)) as call:
                    _, state = d.sync_one(channel, "market-report", "0.2.3", self.files, token)
                    call.assert_called_once_with(channel, "/api/v1/skills/quantdash-market-report")
                    self.assertEqual(state, "无需更新" if token else "待同步")

    def test_block_unverified_or_hidden_listings(self):
        for channel in d.CHANNELS:
            for record in (dict(listing(), owner={}, namespace={}), dict(listing(), hidden=True)):
                with patch.object(d, "request", return_value=record) as call:
                    with self.assertRaises(ValueError):
                        d.sync_one(channel, "market-report", "0.2.3", self.files, "test")
                    self.assertEqual(call.call_count, 1)

    def test_payload_and_publication_confirmation(self):
        for channel in d.CHANNELS:
            for visible in ("0.2.2", "0.2.3"):
                replies = [listing(), {"skillId": "123"}, listing(visible)]
                with patch.object(d, "request", side_effect=replies) as call:
                    _, state = d.sync_one(channel, "market-report", "0.2.3", self.files, "test")
                    self.assertEqual(state == "已公开", visible == "0.2.3")
                    dest, path, token, (body, content_type) = call.call_args_list[1].args
                    self.assertEqual((dest, path, token), (channel, d.PATHS[channel], "test"))
                    message = BytesParser(policy=default).parsebytes(
                        f"Content-Type: {content_type}\r\n\r\n".encode() + body)
                    payload, *files = list(message.iter_parts())
                    metadata = json.loads(payload.get_payload(decode=True))
                    self.assertEqual(metadata["slug"], "quantdash-market-report")
                    self.assertEqual(metadata["version"], "0.2.3")
                    self.assertEqual(metadata["displayName"], "每日复盘")
                    self.assertEqual({f.get_filename() for f in files}, set(self.files))
                    if channel == "clawhub":
                        self.assertTrue(metadata["acceptLicenseTerms"])
                        self.assertEqual(metadata["ownerHandle"], "quantdash-net")
                        self.assertNotIn("migrateOwner", metadata)
                    else:
                        doc = files[0].get_payload(decode=True)
                        self.assertIn(b'slug: "quantdash-market-report"', doc)
                        self.assertIn(b'version: "0.2.3"', doc)
                        self.assertEqual(metadata["license"], "MIT")
                        self.assertNotIn("acceptLicenseTerms", metadata)

    def test_tencent_receipt_guards_against_duplicate_upload(self):
        for recorded, review, allowed in [("0.2.2", "approved", True), ("0.2.2", "pending", False),
                                          ("0.2.3", "pending", False), ("0.2.4", "approved", False),
                                          ("", "unknown", False)]:
            records = {"quantdash-market-report": dict(version=recorded, reviewStatus=review)}
            result, _ = d.publisher_status("tencent", "market-report", "0.2.3", "test", records)
            self.assertEqual(result, allowed)

    def test_clawhub_pending_and_unknown(self):
        for state in ["pending_checks", "finalizing", "published", "blocked", "unavailable"]:
            data = dict(publication=dict(version="0.2.3", stage=state))
            with patch.object(d, "request", return_value=data):
                allowed, message = d.publisher_status("clawhub", "stock-quotes", "0.2.3", "test", {})
                self.assertFalse(allowed)
                self.assertIn(state, message)
        for code in (403, 404, 522):
            with patch.object(d, "request", side_effect=HTTPError("url", code, "", {}, None)):
                if code == 404:
                    self.assertTrue(d.publisher_status("clawhub", "stock-quotes", "0.2.3", "test", {})[0])
                else:
                    with self.assertRaises(HTTPError):
                        d.publisher_status("clawhub", "stock-quotes", "0.2.3", "test", {})

    def test_tencent_upload_no_redirect_or_secret_in_arguments(self):
        for status in (307, 400, 522):
            with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess(
                    [], 0, stdout=b"{}" + str(status).encode())) as send:
                with self.assertRaises(HTTPError):
                    d.tencent_upload("private-test", (b"data", "multipart/form-data"))
                self.assertEqual(send.call_count, 1)
                args = send.call_args.args[0]
                self.assertNotIn("private-test", str(args))
                self.assertNotIn("--location", args)
                self.assertTrue(args[-1].startswith("https://api.skillhub.cn/"))
                self.assertEqual(send.call_args.kwargs["input"], b"Authorization: Bearer private-test\n")

    def test_post_timeout_never_retries(self):
        with patch("urllib.request.build_opener") as opener:
            send = opener.return_value.open
            send.side_effect = TimeoutError()
            with self.assertRaises(TimeoutError):
                d.request("clawhub", d.PATHS["clawhub"], "test", (b"body", "text/plain"))
            self.assertEqual(send.call_count, 1)
            send.reset_mock()
            send.side_effect = HTTPError("url", 522, "", {}, None)
            with patch.object(d.time, "sleep"), self.assertRaises(HTTPError):
                d.request("tencent", "/api/v1/skills/quantdash-market-report")
            self.assertEqual(send.call_count, 3)

    def test_release_payload_and_account(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            lines = []
            for name in d.TASKS:
                path = root / (name + ".zip")
                with ZipFile(path, "w") as z:
                    z.write(Path(__file__).resolve().parents[1] / "skills" / name / "SKILL.md", "SKILL.md")
                    z.writestr("LICENSE", "MIT")
                digest = hashlib.sha256(path.read_bytes()).hexdigest()
                lines.append(f"{digest}  {path.name}")
                files = d.bundle(root, name, {path.name: digest})
                self.assertNotIn(b"check_codex_update", files["SKILL.md"])
                self.assertIn("LICENSE.md", files)
            (root / "SHA256SUMS").write_text("\n".join(lines))
            with patch.object(d, "request", return_value={"user": {"handle": "wrong"}}) as call:
                with self.assertRaises(ValueError):
                    d.run("tencent", "0.2.3", root, "test", True)
                call.assert_called_once_with("tencent", d.IDENTITY["tencent"], "test")
                call.reset_mock()
                with self.assertRaises(ValueError):
                    d.run("clawhub", "0.2.3", root, publish=True)
                path.write_bytes(b"corrupt")
                with self.assertRaises(ValueError):
                    d.run("clawhub", "0.2.3", root, "test", True)
                call.assert_not_called()
