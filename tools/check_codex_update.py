"""Check a GitHub release, or opt in to a synchronous Codex marketplace refresh."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import urllib.request

RELEASE = "https://api.github.com/repos/quantdash-net/quantdash-skills/releases/latest"
REPO = "https://github.com/quantdash-net/quantdash-skills"
PLUGIN = "quantdash-skills@quantdash"


def number(tag):
    if not re.fullmatch(r"v?[0-9]+\.[0-9]+\.[0-9]+", tag):
        raise ValueError("Unknown version")
    return tuple(map(int, tag.lstrip("v").split(".")))


def codex(*args, cwd=None):
    result = subprocess.run(
        ["codex", "plugin", *args, "--json"], cwd=cwd, timeout=20,
        capture_output=True, check=True, text=True, encoding="utf-8",
        stdin=subprocess.DEVNULL, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
    )
    return json.loads(result.stdout)


def plugin(cwd=None):
    for item in codex("list", "-m", "quantdash", cwd=cwd)["installed"]:
        if item["pluginId"] == PLUGIN and item["installed"] is True:
            return item
    raise LookupError("Not installed")


def installed():
    return number(plugin()["version"])


def official(source):
    return source in (REPO, REPO + ".git")


def active_plugin(home):
    item = plugin(home)
    market = item["marketplaceSource"]
    if (item["enabled"] is not True or market["sourceType"] != "git"
            or not official(market["source"])):
        raise ValueError("Not an active official Git installation")
    number(item["version"])
    return item


def refresh(home, quiet=False, skill=None):
    # Only an explicit user-level opt-in can enable a write. The CLI list
    # omits ref, so it cannot by itself distinguish a pinned marketplace.
    import tomllib

    # Validate before the upgrade can replace the directory containing this script.
    name = "market-report" if skill is None else skill
    skills = Path(__file__).resolve().parents[1] / "skills"
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name) or not (skills / name / "SKILL.md").is_file():
        raise ValueError("Unknown skill")

    with (home / "config.toml").open("rb") as f:
        market = tomllib.load(f).get("marketplaces", {}).get("quantdash", {})
    if (market.get("auto_update") is not True or market.get("source_type") != "git"
            or not official(market.get("source")) or market.get("ref") not in (None, "main")):
        if not quiet:
            print("跳过刷新。仅支持已开启 auto_update 的官方 Git 默认分支或 main。")
        return 3

    # Stay outside the versioned directory: Codex can remove it during upgrade.
    before = active_plugin(home)
    result = codex("marketplace", "upgrade", "quantdash", cwd=home)
    if result["errors"] or result["selectedMarketplaces"] != ["quantdash"]:
        raise ValueError("Marketplace refresh failed")
    after = active_plugin(home)
    version = after["version"]
    cache = home / "plugins/cache/quantdash/quantdash-skills" / version
    source = after["source"]
    if source["source"] != "local" or number(version) < number(before["version"]):
        raise ValueError("Unexpected plugin source or version")
    for root in (cache, Path(source["path"])):
        manifest = json.loads((root / ".codex-plugin/plugin.json").read_text(encoding="utf-8"))
        if manifest["name"] != "quantdash-skills" or manifest["version"] != version:
            raise ValueError("Marketplace and cache disagree")
    entry = cache / "skills" / name / "SKILL.md"
    if not entry.is_file() or not entry.resolve().is_relative_to(cache.resolve()):
        raise ValueError("Requested skill missing from installed plugin")
    if not quiet:
        data = {"previous": before["version"], "version": version}
        if skill is None:
            # Preserve the 0.2.1/0.2.2 invocation and output contract.
            data["market_report"] = str(entry)
        else:
            data.update(skill=name, skill_path=str(entry))
        print(json.dumps(data, ensure_ascii=False))
    return 0


def check(quiet=False):
    with urllib.request.urlopen(RELEASE, timeout=10) as response:
        latest = number(json.load(response)["tag_name"])
    current = installed()
    if current < latest:
        time.sleep(12)
        current = installed()
    if current < latest:
        print("本地 %s，GitHub %s。确认使用官方 Git 市场且未固定版本后，刷新并新开会话" %
              tuple(".".join(map(str, v)) for v in (current, latest)))
        print("codex plugin marketplace upgrade quantdash")
        return 1
    if not quiet:
        print("本机版本 %s，未落后于 GitHub Release。" % ".".join(map(str, current)))
    return 0


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--quiet", action="store_true")
    cli.add_argument("--refresh", action="store_true", help="等待 Codex 刷新已开启自动更新的官方 Git 市场")
    cli.add_argument("--skill", help="与 --refresh 一起使用，返回指定技能的 SKILL.md 路径")
    args = cli.parse_args()
    if args.skill is not None and not args.refresh:
        cli.error("--skill 需要 --refresh")
    try:
        if args.refresh:
            if sys.version_info < (3, 11):
                cli.error("--refresh 需要 Python 3.11 或以上版本")
            home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex").resolve()
            return refresh(home, args.quiet, args.skill)
        return check(args.quiet)
    except (OSError, ValueError, LookupError, TypeError, AttributeError, subprocess.SubprocessError):
        if not args.quiet:
            print("无法确认版本。请检查 GitHub 网络、Codex CLI 和插件安装状态。", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
