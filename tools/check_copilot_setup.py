"""Verify the offline, pinned skill bundle before assigned issue work."""

import hashlib
import json
from pathlib import Path
import re
import sys


EXPECTED_SKILLS = {
    "microsoft/hve-squad": {
        "rpi", "rpi-research", "rpi-plan", "rpi-plan-critique",
        "rpi-implement", "rpi-review", "rpi-refine",
    },
    "Azure/aigateway": {"use-ai-gateway", "manage-ai-gateway"},
}
LOCAL_ENTRYPOINTS = (
    ".github/copilot-instructions.md",
    ".github/agents/rpi-ai-gateway.agent.md",
    ".github/skills/assigned-issue/SKILL.md",
    ".github/github-app.yml",
    ".github/workflows/copilot-setup-steps.yml",
)


def checked_path(root, relative):
    """Keep manifest and Markdown references inside the non-symlink repository."""
    relative = Path(relative)
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError(f"Unsafe bundle path: {relative}")
    path = root / relative
    for parent in (path, *path.parents):
        if parent == root:
            break
        if parent.is_symlink():
            raise ValueError(f"Symlink bundle path: {relative}")
    path.resolve().relative_to(root.resolve())
    return path


def validate(root):
    root = Path(root).resolve()
    errors = []
    try:
        lock_path = checked_path(root, ".github/skills/upstream-lock.json")
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        if lock["version"] != 1:
            raise ValueError("Unsupported skill lock version")
        sources = {}
        required = set()
        for source in lock["sources"]:
            repo = source["repository"]
            if repo in sources or repo not in EXPECTED_SKILLS:
                raise ValueError(f"Unexpected or duplicate upstream source: {repo}")
            if not re.fullmatch(r"[0-9a-f]{40}", source["revision"]):
                raise ValueError(f"Unpinned upstream revision: {repo}")
            if set(source["skills"]) != EXPECTED_SKILLS[repo]:
                raise ValueError(f"Incomplete upstream skill selection: {repo}")
            sources[repo] = source
            required.update(f".github/skills/{name}/SKILL.md" for name in source["skills"])
            required.add(f".github/skills/licenses/{repo.split('/')[1]}.txt")
        if set(sources) != set(EXPECTED_SKILLS):
            raise ValueError("Missing upstream source")
        required.update((
            ".github/instructions/copilot-tracking.instructions.md",
            ".github/instructions/copilot-tracking-location.instructions.md",
        ))
        seen = set()
        for entry in lock["files"]:
            relative = entry["path"]
            if relative in seen:
                raise ValueError(f"Duplicate locked file: {relative}")
            seen.add(relative)
            if entry["source"] not in sources:
                raise ValueError(f"Unknown source for {relative}")
            path = checked_path(root, relative)
            content = path.read_bytes()
            if hashlib.sha256(content).hexdigest() != entry["sha256"]:
                errors.append(f"Modified upstream file: {relative}")
        for relative in sorted(required - seen):
            errors.append(f"Missing lock entry: {relative}")
        for source in sources.values():
            for name in source["skills"]:
                directory = checked_path(root, f".github/skills/{name}")
                for asset in directory.rglob("*"):
                    if asset.is_file() and asset.relative_to(root).as_posix() not in seen:
                        errors.append(f"Untracked upstream asset: {asset.relative_to(root)}")
        for relative in LOCAL_ENTRYPOINTS:
            if not checked_path(root, relative).is_file():
                errors.append(f"Missing assignment entrypoint: {relative}")
        skills_root = checked_path(root, ".github/skills")
        for skill in sorted(skills_root.iterdir()):
            if not skill.is_dir() or skill.name == "licenses":
                continue
            body = checked_path(root, f".github/skills/{skill.name}/SKILL.md")
            text = body.read_text(encoding="utf-8-sig")
            frontmatter = re.match(r"\A---\r?\n(.*?)\r?\n---", text, re.S)
            if not frontmatter:
                errors.append(f"Missing skill frontmatter: {body.relative_to(root)}")
                continue
            metadata = frontmatter.group(1)
            if not re.search(rf"(?m)^name:\s*{re.escape(skill.name)}\s*$", metadata):
                errors.append(f"Skill name mismatch: {body.relative_to(root)}")
            if not re.search(r"(?m)^description:\s*\S", metadata):
                errors.append(f"Missing skill description: {body.relative_to(root)}")
            for markdown in sorted(skill.rglob("*.md")):
                checked_path(root, str(markdown.relative_to(root)))
                for target in re.findall(r"\]\(([^)]+)\)", markdown.read_text(encoding="utf-8-sig")):
                    target = target.split("#", 1)[0]
                    # Check bundled assets, not illustrative workspace paths in templates.
                    if not target.startswith(("references/", "templates/", "../")):
                        continue
                    if "{{" in target or target.startswith("../../../"):
                        continue
                    resolved = (markdown.parent / target).resolve()
                    relative = resolved.relative_to(root)
                    if not checked_path(root, relative).is_file():
                        errors.append(f"Missing skill reference: {markdown.relative_to(root)} -> {target}")
    except (OSError, ValueError, KeyError, TypeError) as error:
        errors.append(f"Bundle verification failed: {error}")
    return errors


def main():
    errors = validate(Path(__file__).resolve().parents[1])
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        print("Stop assigned issue work; restore or review the pinned bundle.", file=sys.stderr)
        return 1
    print("Copilot assignment bundle verified (offline; no Azure credentials or calls).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
