import ast
import json
import re
import sys
import urllib.request
import zipfile
from pathlib import Path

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
