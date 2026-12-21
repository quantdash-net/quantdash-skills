"""Prepare a patch release in a clean checkout. No network or remote writes."""
import argparse
import json
from pathlib import Path
import re
import subprocess

MANIFESTS = (".codex-plugin/plugin.json", ".claude-plugin/plugin.json")
RENDERER = "skills/market-report/scripts/daily.py"
INPUTS = ("skills", "tools/check_codex_update.py", ".codex-plugin", ".claude-plugin",
          ".agents/plugins", "LICENSE", "tools/skillhub_edition.py")
REPO = "https://github.com/quantdash-net/quantdash-skills"


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def version(tag):
    return tuple(map(int, tag.removeprefix("v").split(".")))


def next_version(tag, current):
    major, minor, patch = version(tag)
    target = f"{major}.{minor}.{patch + 1}"
    if current not in (tag[1:], target):
        raise ValueError(f"Unexpected manifest version {current} for {tag}")
    # Reuse the same version after a successful main push but failed Release upload.
    return target


def replace_one(path, pattern, expected):
    text = Path(path).read_text(encoding="utf-8")
    if len(re.findall(pattern, text)) != 1:
        raise ValueError(f"Expected one version field in {path}")
    return re.sub(pattern, lambda m: m[1] + expected, text)


def prepare(notes):
    if git("status", "--porcelain"):
        raise ValueError("Release preparation requires a clean checkout")
    tags = [t for t in git("tag", "--list", "v*").splitlines()
            if re.fullmatch(r"v[0-9]+[.][0-9]+[.][0-9]+", t)]
    if not tags:
        raise ValueError("Fetch full history and tags before preparing a release")
    base = max(tags, key=version)
    git("merge-base", "--is-ancestor", base, "HEAD")
    files = git("diff", "--name-only", base, "HEAD", "--", *INPUTS).splitlines()
    if not files:
        print("No changes to skills or plugin since " + base)
        return None

    versions = {json.loads(Path(p).read_text(encoding="utf-8"))["version"] for p in MANIFESTS}
    if len(versions) != 1:
        raise ValueError("Plugin manifest versions disagree")
    target = next_version(base, versions.pop())
    changes = {p: replace_one(p, r'("version"\s*:\s*")[0-9]+\.[0-9]+\.[0-9]+(?=")', target)
               for p in MANIFESTS}
    changes[RENDERER] = replace_one(
        RENDERER, r'(?m)^(GENERATOR = "market-report v)[0-9]+\.[0-9]+\.[0-9]+(?="$)', target)

    skills = sorted({p.split("/")[1] for p in files if p.startswith("skills/")})
    subjects = git("log", "--no-merges", "--format=%s", f"{base}..HEAD", "--", *INPUTS)
    lines = [f"## QuantDash Skills {target}", ""]
    if skills:
        lines.extend(["本次修改的技能", "", "、".join(f"`{s}`" for s in skills), ""])
    for title in dict.fromkeys(subjects.splitlines()):
        if title and title != f"Release v{target}":
            lines.append("- `" + title.replace("`", "'") + "`")
    lines.extend(["", f"[查看从 {base} 开始的变更]({REPO}/compare/{base}...v{target}) · "
                  f"[安装与自动更新]({REPO}/blob/v{target}/README.md#更新与版本检查)", "",
                  "单个 ZIP 含对应技能及许可。quantdash-skills.zip 包含全部 12 个技能。"
                  "下载后可用 SHA256SUMS 校验。行情工具和个人授权需另行配置。", ""])
    for path, text in changes.items():
        Path(path).write_text(text, encoding="utf-8")
    notes.write_text("\n".join(lines), encoding="utf-8")
    return target


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--notes", type=Path, required=True)
    cli.add_argument("--output", type=Path, required=True)
    args = cli.parse_args()
    target = prepare(args.notes)
    with args.output.open("a", encoding="utf-8") as output:
        print("version=" + (target or ""), file=output)
