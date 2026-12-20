import ast
import json
import re
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

from tools.check_codex_update import number


def check_version():
    versions = [json.loads(Path(folder, "plugin.json").read_text(encoding="utf-8"))["version"]
                for folder in (".claude-plugin", ".codex-plugin")]
    if versions[0] != versions[1] or not re.fullmatch(r"[0-9]+[.][0-9]+[.][0-9]+", versions[0]):
        raise SystemExit("Use the same X.Y.Z version in both plugin manifests")
    tags = subprocess.check_output(["git", "tag", "--merged", "HEAD"], text=True).splitlines()
    releases = [t for t in tags if re.fullmatch(r"v[0-9]+[.][0-9]+[.][0-9]+", t)]
    if not releases:
        raise SystemExit("Fetch release tags and history before checking the plugin version")
    latest = max(releases, key=number)
    changed = subprocess.check_output([
        "git", "diff", "--name-only", latest, "--", "skills", "tools/check_codex_update.py",
    ])
    if number(versions[0]) < number(latest):
        raise SystemExit(f"Plugin version older than {latest}")
    if changed and number(versions[0]) == number(latest) and "--allow-pending" not in sys.argv:
        raise SystemExit(f"Bump both plugin versions beyond {latest} for changed skills")


if "--check-version" in sys.argv:
    check_version()

files = list(Path("skills").glob("*/SKILL.md"))
assert len(files) == 12
with zipfile.ZipFile("skills.zip", "w", 8) as z:
    for f in files:
        s = f.read_text(encoding="utf8")
        assert (
            "name: " + f.parent.name + "\n" in s
            and "description: " in s
            and str(f) in Path("README.md").read_text(encoding="utf8")
        )
        for code in re.findall(r"```python\n(.*?)```", s, re.DOTALL):
            ast.parse(code)
        for child in f.parent.rglob("*"):
            if child.suffix in (".py", ".md", ".yaml"):
                z.write(child)
    z.write("LICENSE")
if "--check-release" in sys.argv:
    with urllib.request.urlopen(
        "https://pypi.org/pypi/quantdash/json", timeout=15
    ) as res:
        if json.load(res)["info"]["version"] != "0.1.0":
            raise SystemExit("Review SDK changes before updating examples")
print("Validated", len(files))
