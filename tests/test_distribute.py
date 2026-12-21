from email.parser import BytesParser
from email.policy import default
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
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
                if channel == "tencent":
                    replies.pop(1)
                with patch.object(d, "request", side_effect=replies) as call, patch.object(
                        d, "tencent_upload", return_value={"skillId": "123"}) as upload:
                    _, state = d.sync_one(channel, "market-report", "0.2.3", self.files, "test")
                    self.assertEqual(state == "已公开", visible == "0.2.3")
                    if channel == "tencent":
                        token, (body, content_type), key, version = upload.call_args.args
                        self.assertEqual((token, key, version), ("test", "market-report", "0.2.3"))
                    else:
                        dest, path, token, (body, content_type) = call.call_args_list[1].args
                        self.assertEqual((dest, path, token), (channel, d.PATHS[channel], "test"))
                    message = BytesParser(policy=default).parsebytes(
                        f"Content-Type: {content_type}\r\n\r\n".encode() + body)
                    payload, *files = list(message.iter_parts())
                    metadata = json.loads(payload.get_payload(decode=True))
                    self.assertEqual(metadata["slug"], "quantdash-market-report")
                    self.assertEqual(metadata["version"], "0.2.3")
                    self.assertEqual(metadata["displayName"], "每日复盘")
                    expected = set(self.files)
                    if channel == "tencent":
                        expected.remove("LICENSE.md")
                    self.assertEqual({f.get_filename() for f in files}, expected)
                    if channel == "clawhub":
                        self.assertTrue(metadata["acceptLicenseTerms"])
                        self.assertEqual(metadata["ownerHandle"], "quantdash-net")
                        self.assertNotIn("migrateOwner", metadata)
                    else:
                        doc = files[0].get_payload(decode=True)
                        self.assertIn(b'slug: "quantdash-market-report"', doc)
                        self.assertIn(b'version: "0.2.3"', doc)
                        self.assertIn(b"## License\n\n```text\nMIT\n```", doc)
                        self.assertIn("LICENSE.md", self.files)
                        self.assertEqual(metadata["license"], "MIT")
                        self.assertNotIn("acceptLicenseTerms", metadata)

    def test_tencent_public_files_match_store_edition(self):
        record = listing("0.2.3")
        payload = d.metadata("tencent", "market-report", "0.2.3", record)
        files = d.tencent_files(payload, self.files)
        rows = [dict(path=k, sha256=hashlib.sha256(v).hexdigest()) for k, v in files.items()]
        for version, items, valid in [
                ("0.2.3", rows, True), ("0.2.2", rows, False), ("0.2.3", rows[:1], False),
                ("0.2.3", rows * 2, False), ("0.2.3", [rows[0], dict(rows[1], sha256="bad")], False)]:
            manifest = dict(version=version, files=items)
            with patch.object(d, "request", side_effect=[record, manifest]) as query:
                if valid:
                    _, state = d.sync_one("tencent", "market-report", version, self.files, None, check_files=True)
                    self.assertIn("2 个文件 SHA-256 一致", state)
                else:
                    with self.assertRaises(ValueError):
                        d.sync_one("tencent", "market-report", "0.2.3", self.files, None, check_files=True)
                query.assert_called_with("tencent", "/api/v1/skills/quantdash-market-report/files?version=0.2.3")

    def test_skillhub_name_change_is_versioned_and_tencent_only(self):
        for version in ("0.2.4", "0.2.5", "0.2.10"):
            for channel in ("tencent", "clawhub"):
                with self.subTest(channel=channel, version=version), patch.object(
                        d, "request", return_value=listing("0.2.3")), patch.object(d, "multipart") as form:
                    d.sync_one(channel, "market-report", version, self.files, None)
                    payload, files = form.call_args.args
                    name = "quantdash-market-report" if channel == "tencent" and version != "0.2.4" else "market-report"
                    self.assertTrue(files["SKILL.md"].startswith(f"---\nname: {name}\n".encode()))
                    self.assertEqual(payload["slug"], "quantdash-market-report")
                    self.assertEqual(payload["displayName"], "每日复盘")
                    self.assertEqual(files["scripts/daily.py"], b"report")
                    self.assertEqual(self.files["SKILL.md"], b"---\nname: market-report\n---\n# doc")

    def test_skillhub_rejects_mismatched_or_duplicate_names(self):
        payload = d.metadata("tencent", "market-report", "0.2.5", listing())
        for header in ("name: stock-quotes", "name: market-report\nname: other", "description: sample"):
            files = dict(self.files)
            files["SKILL.md"] = f"---\n{header}\n---\n# body".encode()
            with self.assertRaises(ValueError):
                d.tencent_files(payload, files)

    def test_tencent_receipt_guards_against_duplicate_upload(self):
        for recorded, review, allowed in [("0.2.2", "approved", True), ("0.2.2", "pending", False),
                                          ("0.2.2", "unknown", False),
                                          ("0.2.3", "pending", False), ("0.2.4", "approved", False),
                                          ("", "unknown", False)]:
            records = {"quantdash-market-report": dict(version=recorded, reviewStatus=review, status="listed")}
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

    def test_tencent_rechecks_receipt_on_upload_connection(self):
        for status in (200, 307, 400, 522, None):
            item = dict(slug="quantdash-market-report", status="listed", reviewStatus="approved",
                        version="0.2.2" if status else "0.2.3")
            dashboard = Mock(status=200)
            dashboard.read.return_value = json.dumps({"skills": [item]}).encode()
            receipt = Mock(status=status)
            for response in (dashboard, receipt):
                response.getheader.return_value = "test"
                response.headers.get_content_type.return_value = "application/json"
            receipt.read.return_value = b'{"skillId":"ok"}'
            with patch.object(d.http.client, "HTTPSConnection") as connect:
                conn = connect.return_value
                conn.getresponse.side_effect = [dashboard, receipt]
                args = ("test", (b"data", "multipart/form-data"), "market-report", "0.2.3")
                if status == 200:
                    self.assertEqual(d.tencent_attempt(*args), {"skillId": "ok"})
                elif status is None:
                    self.assertIsNone(d.tencent_attempt(*args))
                else:
                    with self.assertRaises(HTTPError):
                        d.tencent_attempt(*args)
                connect.assert_called_once_with("api.skillhub.cn", timeout=120)
                expected = [("GET", d.DASHBOARD)]
                if status:
                    expected.append(("POST", d.PATHS["tencent"]))
                self.assertEqual([c.args for c in conn.request.call_args_list], expected)
                conn.close.assert_called_once()

    def test_tencent_522_rechecks_before_retry_and_stops_at_pending(self):
        def reply(status, data):
            response = Mock(status=status)
            response.getheader.return_value = "EdgeOne"
            response.headers.get_content_type.return_value = "application/json"
            response.read.return_value = json.dumps(data).encode()
            return response

        def dashboard(version, review):
            return reply(200, {"skills": [dict(slug="quantdash-market-report", version=version,
                                               status="listed", reviewStatus=review)]})

        with patch.object(d.http.client, "HTTPSConnection") as connect, patch.object(d.time, "sleep") as wait:
            conn = connect.return_value
            conn.getresponse.side_effect = [dashboard("0.2.0", "approved"), reply(522, {}),
                                            dashboard("0.2.3", "pending")]
            result = d.tencent_upload("test", (b"bytes", "multipart/form-data"), "market-report", "0.2.3")
            self.assertIsNone(result)
            self.assertEqual([c.args[0] for c in conn.request.call_args_list], ["GET", "POST", "GET"])
            wait.assert_called_once_with(30)

    def test_tencent_retry_limit_and_nonretryable_failures(self):
        for code, count in [(400, 1), (403, 1), (429, 1), (500, 1), (522, 3)]:
            error = HTTPError("url", code, "", {}, None)
            with patch.object(d, "tencent_attempt", side_effect=error) as call, patch.object(d.time, "sleep"):
                with self.assertRaises(HTTPError):
                    d.tencent_upload("test", (), "market-report", "0.2.3")
                self.assertEqual(call.call_count, count)

    def test_only_exhausted_tencent_upload_522_requests_a_new_runner(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "SHA256SUMS").write_text("")
            replies = [{"handle": d.OWNERS["tencent"]}, {"skills": [
                dict(slug="quantdash-market-report", version="0.2.0", status="listed", reviewStatus="approved")]}]
            for url, code, expected in [(d.DASHBOARD, 522, 1), (d.PATHS["tencent"], 522, 75),
                                        (d.PATHS["tencent"], 429, 1), (d.PATHS["tencent"], 400, 1)]:
                error = HTTPError(url, code, "", {}, None)
                with patch.object(d, "request", side_effect=replies), patch.object(d, "bundle"), patch.object(
                        d, "sync_one", side_effect=error), patch.object(d.time, "sleep"):
                    self.assertEqual(d.run("tencent", "0.2.3", root, "test", True, "market-report"), expected)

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
                slug = "quantdash-" + name
                original = files["SKILL.md"]
                for version in ("0.2.4", "0.2.5"):
                    payload = dict(slug=slug, version=version, displayName=d.TASKS[name][0])
                    doc = d.tencent_files(payload, files)["SKILL.md"].decode()
                    front, body = doc[4:].split("\n---\n", 1)
                    names = [line for line in front.splitlines() if line.startswith("name:")]
                    expected = name if version == "0.2.4" else slug
                    self.assertEqual(names, [f"name: {expected}"])
                    self.assertIn(f'slug: "{slug}"', front.splitlines())
                    self.assertEqual(body.split("\n\n## License\n")[0], original.decode().split("\n---\n", 1)[1].rstrip())
                    self.assertEqual(files["SKILL.md"], original)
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
