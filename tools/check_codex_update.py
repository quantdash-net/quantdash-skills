"""Read-only check for the GitHub edition of QuantDash Skills."""
import argparse
import json
import re
import subprocess
import sys
import time
import urllib.request

RELEASE = "https://api.github.com/repos/quantdash-net/quantdash-skills/releases/latest"


def number(tag):
    if not re.fullmatch(r"v?\d+\.\d+\.\d+", tag):
        raise ValueError("Unknown version")
    return tuple(map(int, tag.lstrip("v").split(".")))


def installed():
    result = subprocess.run(
        ["codex", "plugin", "list", "-m", "quantdash", "--json"],
        timeout=30, capture_output=True, check=True, text=True,
    )
    for item in json.loads(result.stdout)["installed"]:
        if item["pluginId"] == "quantdash-skills@quantdash" and item["installed"]:
            return number(item["version"])
    raise LookupError("Not installed")


def check(quiet=False):
    with urllib.request.urlopen(RELEASE, timeout=10) as response:
        latest = number(json.load(response)["tag_name"])
    current = installed()
    if current < latest:
        time.sleep(12)
        current = installed()
    if current < latest:
        print("本地 %s，GitHub %s。重启 Codex 后若仍未更新，请依次运行" %
              tuple(".".join(map(str,v)) for v in (current, latest)))
        print("codex plugin marketplace upgrade quantdash")
        print("codex plugin add quantdash-skills@quantdash")
        return 1
    if not quiet:
        print("本机版本 %s，无需更新。" % ".".join(map(str,current)))
    return 0


if __name__ == "__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--quiet",action="store_true")
    quiet=cli.parse_args().quiet
    try:
        sys.exit(check(quiet))
    except (OSError, ValueError, LookupError, TypeError, subprocess.SubprocessError):
        if not quiet:
            print("无法确认版本。请检查 GitHub 网络、Codex CLI 和插件安装状态。")
        sys.exit(2)
