"""Preview or submit verified GitHub release assets to existing QuantDash listings."""
import argparse
import hashlib
import http.client
import io
import json
import os
from pathlib import Path
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from zipfile import ZipFile

from tools.public_channels import CHANNELS, TASKS, verified

OWNERS = {"clawhub": "quantdash-net", "tencent": "user_4b50b63b"}
PATHS = {"clawhub": "/api/v1/skills", "tencent": "/api/v1/community/skills/publish"}
IDENTITY = {"clawhub": "/api/v1/whoami", "tencent": "/api/v1/auth/me"}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    # Never forward bearer tokens to another host, including a registry redirect.
    def redirect_request(self, *args):
        return None


DASHBOARD = "/api/v1/dashboard/skills?page=1&pageSize=50"


def tencent_upload(token, form, key, version):
    """Recover from EdgeOne 522 only. Each attempt must first check the dashboard."""
    for delay in (30, 60, None):
        try:
            return tencent_attempt(token, form, key, version)
        except urllib.error.HTTPError as exc:
            if exc.code != 522 or delay is None:
                raise
            operation = "上传" if exc.url.endswith(PATHS["tencent"]) else "查询"
            print(f"腾讯 {key} {operation} HTTP 522，{delay} 秒后重新核验后台", flush=True)
            time.sleep(delay)


def tencent_attempt(token, form, key, version):
    """Check the receipt on a fresh HTTPS connection before a single POST."""
    if not token or any(c.isspace() for c in token):
        raise ValueError("Invalid credential")
    base = CHANNELS["tencent"][0]
    conn = http.client.HTTPSConnection(urllib.parse.urlsplit(base).netloc, timeout=120)
    headers = {"Authorization": "Bearer " + token, "User-Agent": "QuantDash-Skills-Release",
               "Accept": "application/json"}

    def exchange(method, path, data=None):
        start = time.monotonic()
        conn.request(method, path, body=data, headers=headers)
        response = conn.getresponse()
        body = response.read()
        # Record only transport measurements and known provider identifiers, never
        # unfiltered responses, credentials, cookies or other account data.
        server = response.getheader("Server", "").lower()
        provider = next((n for n in ("edgeone", "cloudflare", "nginx", "tencent", "envoy")
                         if n in server), "other")
        mime = response.headers.get_content_type()
        kind = mime if mime in ("application/json", "text/plain", "text/html") else "other"
        trace = response.getheader("EO-LOG-UUID") or response.getheader("X-Request-ID") or ""
        trace = trace if re.fullmatch(r"[0-9a-fA-F-]{16,48}", trace) else "-"
        print(f"腾讯 {method} HTTP {response.status} {time.monotonic()-start:.1f}s "
              f"{provider} {kind} {len(body)}B trace={trace}", flush=True)
        if not 200 <= response.status < 300:
            raise urllib.error.HTTPError(base + path, response.status, "Request failed",
                                         {}, io.BytesIO(body))
        return json.loads(body)

    try:
        records = dashboard_records(exchange("GET", DASHBOARD))
        allowed, receipt = publisher_status("tencent", key, version, token, records)
        if not allowed:
            print(f"腾讯{receipt}，取消上传", flush=True)
            item = records.get("quantdash-" + key, {})
            if (item.get("version") == version and item.get("status") == "listed"
                    and item.get("reviewStatus") in ("approved", "pending", "reviewing", "in_review")):
                return None  # The previous request arrived despite the missing response.
            raise ValueError("Publisher status changed")
        data, headers["Content-Type"] = form
        return exchange("POST", PATHS["tencent"], data)
    finally:
        conn.close()


def request(channel, path, token=None, form=None):
    headers = {"Accept": "application/json", "User-Agent": "QuantDash-Skills-Release"}
    if token:
        headers["Authorization"] = "Bearer " + token
    data = None
    if form:
        data, headers["Content-Type"] = form
    req = urllib.request.Request(CHANNELS[channel][0] + path, data=data, headers=headers)
    # Retry transient reads only. The server may have accepted a timed-out POST.
    for attempt in range(3):
        try:
            with urllib.request.build_opener(NoRedirect()).open(req, timeout=120 if form else 24) as response:
                return json.load(response)
        except OSError as exc:
            if form or attempt == 2 or isinstance(exc, urllib.error.HTTPError) and exc.code < 500:
                raise
            time.sleep(2 ** attempt)


def multipart(payload, files):
    boundary = uuid.uuid4().hex
    body = bytearray()

    def add(name, content, mime, filename=None):
        field = f'name="{name}"'
        if filename:
            field += f'; filename="{filename}"'
        body.extend((f'--{boundary}\r\nContent-Disposition: form-data; {field}\r\n'
                     f'Content-Type: {mime}\r\n\r\n').encode())
        body.extend(content + b"\r\n")

    add("payload", json.dumps(payload, ensure_ascii=False).encode(), "application/json")
    for name, content in files.items():
        mime = "text/markdown" if name.endswith(".md") else "application/octet-stream"
        add("files", content, mime, name)
    body.extend(f"--{boundary}--\r\n".encode())
    return bytes(body), f"multipart/form-data; boundary={boundary}"


def bundle(directory, key, checksums):
    archive = directory / (key + ".zip")
    if hashlib.sha256(archive.read_bytes()).hexdigest() != checksums[archive.name]:
        raise ValueError("Checksum mismatch")
    files = {}
    with ZipFile(archive) as z:
        if sum(info.file_size for info in z.infolist()) > 5_000_000:
            raise ValueError("Bundle too large")
        for name in z.namelist():
            if name != "LICENSE" and not re.fullmatch(r"(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+\.(?:md|py|ya?ml)", name):
                raise ValueError("Unexpected file in skill bundle")
            target = "LICENSE.md" if name == "LICENSE" else name
            if target in files:
                raise ValueError("Duplicate file")
            files[target] = z.read(name)
    doc = files["SKILL.md"].decode()
    if not doc.startswith(f"---\nname: {key}\n"):
        raise ValueError("Wrong skill in bundle")
    # A standalone store installation has no Codex Git marketplace or plugin helper.
    doc = re.sub(r"^\*\*Codex 使用前检查\*\*[^\n]*\n\n同一任务只检查一次。[^\n]*\n\n", "", doc, flags=re.M)
    if "check_codex_update.py" in doc:
        raise ValueError("Unresolved Codex-only instructions")
    files["SKILL.md"] = doc.encode()
    return files


def metadata(channel, key, version, listing):
    slug = "quantdash-" + key
    skill = listing["skill"]
    title = skill.get("displayName")
    if not isinstance(title, str) or not title.strip():
        raise ValueError("Missing existing listing name")
    payload = dict(slug=slug, version=version, displayName=title,
                   changelog=f"同步 QuantDash Skills v{version} 的{TASKS[key][0]}技能。")
    if channel == "clawhub":
        payload.update(ownerHandle=OWNERS[channel], tags=["latest"], acceptLicenseTerms=True)
    else:
        summary = skill.get("summaryZh") or skill.get("summary") or TASKS[key][1]
        payload.update(summary=summary, summaryZh=summary, description=summary, license="MIT")
        for field in ("category", "homepage", "iconUrl"):
            if isinstance(skill.get(field), str) and skill[field]:
                payload[field] = skill[field]
        subs = skill.get("subCategories")
        if isinstance(subs, list) and all(isinstance(v, str) for v in subs):
            payload["subCategories"] = subs
    return payload


def public(channel, key):
    slug = "quantdash-" + key
    listing = request(channel, "/api/v1/skills/" + slug)
    current = verified(listing, channel, slug)
    if not current:
        raise ValueError("Unverified listing")
    return listing, current


def tencent_files(payload, files):
    # Keep the store's copy self-describing, as required by SkillHub CLI.
    fields = ("slug", "version", "displayName")
    doc = files["SKILL.md"].decode()
    if not doc.startswith("---\n"):
        raise ValueError("Missing skill metadata")
    front, body = doc[4:].split("\n---\n", 1)
    lines = [line for line in front.splitlines() if line.partition(":")[0] not in fields]
    lines.extend(f"{k}: {json.dumps(payload[k], ensure_ascii=False)}" for k in fields)
    files = dict(files)
    # SkillHub may reject LICENSE* attachments. Keep the complete notice inline.
    license_text = files.pop("LICENSE.md").decode().strip()
    body = body.rstrip() + "\n\n## License\n\n```text\n" + license_text + "\n```\n"
    files["SKILL.md"] = ("---\n" + "\n".join(lines) + "\n---\n" + body).encode()
    return files


def verify_tencent_files(payload, files):
    """Compare the public, version-specific manifest with the exact store edition."""
    path = f"/api/v1/skills/{payload['slug']}/files?version={payload['version']}"
    manifest = request("tencent", path)
    expected = {name: hashlib.sha256(content).hexdigest() for name, content in files.items()}
    actual = {item["path"]: item["sha256"] for item in manifest["files"]}
    if (manifest.get("version") != payload["version"] or len(actual) != len(manifest["files"])
            or actual != expected):
        missing = len(expected.keys() - actual.keys())
        extra = len(actual.keys() - expected.keys())
        changed = sum(actual[k] != expected[k] for k in expected.keys() & actual.keys())
        print(f"腾讯公开文件校验失败，缺少 {missing}，多出 {extra}，摘要不同 {changed}", flush=True)
        raise ValueError("Public manifest mismatch")
    return f"已公开，{len(actual)} 个文件 SHA-256 一致"


def sync_one(channel, key, version, files, token, *, check_files=False):
    listing, current = public(channel, key)
    if check_files and channel == "tencent" and current == version:
        payload = metadata(channel, key, version, listing)
        return current, verify_tencent_files(payload, tencent_files(payload, files))
    if tuple(map(int, current.split("."))) >= tuple(map(int, version.split("."))):
        return current, "无需更新"
    if channel == "clawhub":
        files = dict(files)
        files["LICENSE.md"] = (
            b"This ClawHub edition is also available under MIT-0.\n"
            b"https://spdx.org/licenses/MIT-0.html\n\n" + files["LICENSE.md"])
    payload = metadata(channel, key, version, listing)
    if channel == "tencent":
        files = tencent_files(payload, files)
    form = multipart(payload, files)
    if not token:
        return current, "待同步"
    if channel == "tencent":
        result = tencent_upload(token, form, key, version)
        if result is None:
            return current, "后台已收到目标版本，跳过重复提交"
    else:
        result = request(channel, PATHS[channel], token, form)
    if result.get("success") is False or result.get("ok") is False or not result.get("skillId"):
        raise ValueError("Unconfirmed submission")
    if result.get("status") in ("rejected", "blocked", "failed"):
        raise ValueError("Publisher rejected submission")
    try:
        _, visible = public(channel, key)
        if visible == version:
            return current, "已公开"
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass
    return current, "已提交，待公开核验"


def safe_status(value):
    return value if isinstance(value, str) and re.fullmatch(r"[a-zA-Z0-9_-]{1,36}", value) else "unknown"


def dashboard_records(data):
    return {item["slug"]: item for item in data["skills"] if isinstance(item, dict) and "slug" in item}


def publisher_status(channel, key, version, token, records):
    """Only allow a POST if there is no known submission of this version."""
    slug = "quantdash-" + key
    if channel == "tencent":
        item = records.get(slug, {})
        recorded = str(item.get("version", ""))
        if not re.fullmatch(r"[0-9]+[.][0-9]+[.][0-9]+", recorded):
            return False, "后台无法确认版本"
        older = tuple(map(int, recorded.split("."))) < tuple(map(int, version.split(".")))
        review = safe_status(item.get("reviewStatus"))
        state = safe_status(item.get("status"))
        return older and state == "listed" and review == "approved", f"后台 {recorded} {state}/{review}"
    path = f"/api/v1/skills/{slug}/versions/{version}/publication?ownerHandle={OWNERS[channel]}"
    try:
        publication = request(channel, path, token)["publication"]
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return True, "后台未见目标版本"
        raise
    if publication.get("version") != version:
        raise ValueError("Wrong publication version")
    return False, f"后台 {version} {safe_status(publication.get('stage'))}"


def error_hint(exc):
    # Only a machine code and allowlisted validation keywords may enter public CI logs.
    if not exc.fp:
        return ""
    raw = exc.read(8192).decode("utf-8", "replace")
    try:
        body = json.loads(raw)
    except ValueError:
        body = {}
    code = body.get("code") if isinstance(body, dict) else None
    words = ("timeout", "timed out", "cloudflare", "edgeone", "gateway", "origin", "version", "slug", "name", "description", "summary", "category", "icon",
             "payload", "license", "changelog", "SKILL.md", "files", "multipart", "invalid",
             "missing", "format", "size", "limit", "duplicate", "blocked", "security",
             "版本", "名称", "分类", "描述", "图标", "审核", "文件", "类型", "格式", "敏感",
             "重复", "不允许", "长度", "必填", "禁止", "安全", "内容", "超出", "已存在")
    parts = [word for word in words if word.lower() in raw.lower()]
    if isinstance(code, str) and re.fullmatch(r"[A-Z][A-Z_]{1,55}", code):
        parts.insert(0, code)
    return " ".join(parts)


def run(channel, version, directory, token=None, publish=False, skill=None):
    if publish and not token:
        raise ValueError("Missing publishing credential")
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        raise ValueError("Invalid release")
    checksums = {name: sha for sha, name in
                 (line.split() for line in (directory / "SHA256SUMS").read_text().splitlines())}
    bundles = {key: bundle(directory, key, checksums) for key in TASKS}
    if token:
        actor = request(channel, IDENTITY[channel], token)
        handle = (actor.get("user") or actor).get("handle", "").lstrip("@")
        if handle != OWNERS[channel]:
            raise ValueError("Unexpected publisher account")
        print(f"{channel} 发布账号核验通过。")
    else:
        print(f"{channel} 未配置发布令牌，仅核对公开版本。")
    failed = False
    records = dashboard_records(request(channel, DASHBOARD, token)) if token and channel == "tencent" else {}
    for key, files in bundles.items():
        if skill and key != skill:
            continue
        current = "?"
        try:
            allowed, receipt = publisher_status(channel, key, version, token, records) if token else (False, "")
            print(f"- {channel} {key} {receipt}", flush=True)
            current, state = sync_one(channel, key, version, files, token if publish and allowed else None,
                                      check_files=not publish)
            if token and not allowed and state == "待同步":
                state = "未提交，等待公开或核查后台"
                if publish and ("无法确认" in receipt or receipt.endswith(("blocked", "failed", "rejected"))):
                    failed = True
        except urllib.error.HTTPError as exc:
            operation = "上传" if exc.url.endswith(PATHS[channel]) else "查询"
            state = f"{operation} HTTP {exc.code} {error_hint(exc)}"
            if channel == "tencent" and publish and operation == "上传" and exc.code == 522 and not failed:
                print(f"{channel} {key} {state}，本轮暂停，待复核后续传")
                return 75  # EX_TEMPFAIL: the workflow may resume this tag once on a fresh runner.
            failed = True
            if exc.code in (401, 403, 429) or (operation == "上传" and exc.code >= 500):
                print(f"{channel} {key} {state}，暂停本渠道")
                break
        except (OSError, http.client.HTTPException, ValueError, TypeError, KeyError, AttributeError) as exc:
            state = f"无法核验或提交（{type(exc).__name__}）"
            failed = True
        print(f"- {channel} {key} {current} → {version} {state}", flush=True)
        if channel == "tencent" and publish and not skill and state in ("已公开", "已提交，待公开核验"):
            time.sleep(21)  # Keep community uploads below three per rolling minute.
        else:
            time.sleep(1 if token else 0.25)
    return 1 if failed else 0


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("channel", choices=CHANNELS)
    cli.add_argument("version")
    cli.add_argument("directory", type=Path)
    cli.add_argument("--publish", action="store_true")
    cli.add_argument("--skill", choices=TASKS)
    args = cli.parse_args()
    token = os.environ.get("PUBLISH_TOKEN")
    if args.publish and not token:
        sys.exit("缺少渠道发布令牌，未提交。")
    try:
        sys.exit(run(args.channel, args.version, args.directory, token, args.publish, args.skill))
    except Exception as exc:
        # Do not expose API responses, request headers or user data in public logs.
        status = f"HTTP {exc.code}" if isinstance(exc, urllib.error.HTTPError) else type(exc).__name__
        sys.exit(f"{args.channel} 预检失败，请检查附件和发布账号（{status}）")
