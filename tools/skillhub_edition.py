"""Build the Tencent SkillHub edition without changing the shared skill bundle."""
import json


def tencent_files(payload, files):
    # Keep the store's copy self-describing, as required by SkillHub CLI.
    fields = ("slug", "version", "displayName")
    doc = files["SKILL.md"].decode()
    if not doc.startswith("---\n"):
        raise ValueError("Missing skill metadata")
    front, body = doc[4:].split("\n---\n", 1)
    lines = [line for line in front.splitlines() if line.partition(":")[0] not in fields]
    # Published manifests through 0.2.4 must still verify byte-for-byte.
    if tuple(map(int, payload["version"].split("."))) > (0, 2, 4):
        slug = payload["slug"]
        # bundle() verifies the first field against the source directory.
        name_fields = [i for i, line in enumerate(lines) if line.partition(":")[0].strip() == "name"]
        if name_fields != [0] or slug != "quantdash-" + lines[0].removeprefix("name: "):
            raise ValueError("SkillHub slug does not match the source skill")
        lines[0] = f"name: {slug}"
    lines.extend(f"{k}: {json.dumps(payload[k], ensure_ascii=False)}" for k in fields)
    files = dict(files)
    # SkillHub may reject LICENSE* attachments. Keep the complete notice inline.
    license_text = files.pop("LICENSE.md").decode().strip()
    body = body.rstrip() + "\n\n## License\n\n```text\n" + license_text + "\n```\n"
    files["SKILL.md"] = ("---\n" + "\n".join(lines) + "\n---\n" + body).encode()
    return files
