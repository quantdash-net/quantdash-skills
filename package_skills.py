"""Build individual MIT skill bundles and a skills-only plugin from tracked sources."""
import hashlib
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo

root = Path(__file__).resolve().parent
out = root / "dist"
out.mkdir(exist_ok=True)
manifest = Path(".claude-plugin/plugin.json")
skills = sorted(Path(p) for p in subprocess.check_output(
    ["git", "ls-files", "skills"], cwd=root, text=True).splitlines())
bundles = {p.parent.name: [(s, s.relative_to(p.parent)) for s in skills
                           if p.parent in s.parents] for p in skills if p.name == "SKILL.md"}
assert len(bundles) == 12
bundles["quantdash-skills"] = [(p, p) for p in [manifest, Path(".codex-plugin/plugin.json"), Path("README.md"), *skills]]
checksums = []
for name, files in bundles.items():
    archive = out / (name + ".zip")
    with ZipFile(archive, "w") as z:
        for src, dst in [*files, (Path("LICENSE"), Path("LICENSE"))]:
            data = subprocess.check_output(["git", "show", f"HEAD:{src.as_posix()}"], cwd=root)
            z.writestr(ZipInfo(dst.as_posix()), data, compress_type=ZIP_DEFLATED)
    with ZipFile(archive) as z:
        assert z.testzip() is None
        if name == "quantdash-skills":
            assert json.loads(z.read(manifest.as_posix()))["name"] == name
            assert len([x for x in z.namelist() if x.endswith("/SKILL.md")]) == 12
            assert json.loads(z.read(".codex-plugin/plugin.json"))["version"] == json.loads(z.read(manifest.as_posix()))["version"]
        else:
            assert f"name: {name}\n" in z.read("SKILL.md").decode()
    checksums.append(hashlib.sha256(archive.read_bytes()).hexdigest() + "  " + archive.name)
(out / "SHA256SUMS").write_text("\n".join(checksums) + "\n")
print("Validated", len(checksums), "bundles")
