"""Preview or submit verified GitHub release assets to existing QuantDash listings."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time
import urllib.error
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
        payload.update(summary=summary, summaryZh=summary, license="MIT")
        for field in ("category", "subCategories", "homepage", "iconUrl"):
            if skill.get(field):
                payload[field] = skill[field]
    return payload


def public(channel, key):
    slug = "quantdash-" + key
    listing = request(channel, "/api/v1/skills/" + slug)
    current = verified(listing, channel, slug)
    if not current:
        raise ValueError("Unverified listing")
    return listing, current


def sync_one(channel, key, version, files, token):
    listing, current = public(channel, key)
    if tuple(map(int, current.split("."))) >= tuple(map(int, version.split("."))):
        return current, "无需更新"
    if channel == "clawhub":
        files = dict(files)
        files["LICENSE.md"] = (
            b"This ClawHub edition is also available under MIT-0.\n"
            b"https://spdx.org/licenses/MIT-0.html\n\n" + files["LICENSE.md"])
    form = multipart(metadata(channel, key, version, listing), files)
    if not token:
        return current, "待同步"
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


def dashboard(token):
    data = request("tencent", "/api/v1/dashboard/skills?page=1&pageSize=50", token)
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
        return older and review.lower() not in ("pending", "reviewing", "in_review"), f"后台 {recorded} {state}/{review}"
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
    records = dashboard(token) if token and channel == "tencent" else {}
    for key, files in bundles.items():
        if skill and key != skill:
            continue
        current = "?"
        try:
            allowed, receipt = publisher_status(channel, key, version, token, records) if token else (False, "")
            print(f"- {channel} {key} {receipt}", flush=True)
            current, state = sync_one(channel, key, version, files, token if publish and allowed else None)
            if token and not allowed and state == "待同步":
                state = "未提交，等待公开或核查后台"
                if publish and ("无法确认" in receipt or receipt.endswith(("blocked", "failed", "rejected"))):
                    failed = True
        except urllib.error.HTTPError as exc:
            operation = "上传" if exc.url.endswith(PATHS[channel]) else "查询"
            state = f"{operation} HTTP {exc.code}，请检查平台状态"
            failed = True
            if exc.code in (401, 403, 429):
                print(f"{channel} {key} {state}，暂停本渠道")
                break
        except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
            state = f"无法核验或提交（{type(exc).__name__}）"
            failed = True
        print(f"- {channel} {key} {current} → {version} {state}", flush=True)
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
