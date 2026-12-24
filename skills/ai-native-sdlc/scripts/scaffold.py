#!/usr/bin/env python3
"""Copy the AI-Native SDLC files into a project without overwriting anything."""

import argparse
import json
import subprocess
import sys
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets" / "project"
COMMANDS = ("build", "test", "lint")


def detect_default_branch(project: Path) -> str:
    def git(*args: str) -> str:
        result = subprocess.run(["git", *args], cwd=project, capture_output=True, encoding="utf-8")
        return result.stdout.strip() if result.returncode == 0 else ""

    remote = git("symbolic-ref", "--short", "refs/remotes/origin/HEAD")
    if remote:
        return remote.split("/", 1)[1]
    for name in ("main", "master"):
        if git("rev-parse", "--verify", "-q", f"refs/heads/{name}"):
            return name
    return git("symbolic-ref", "--short", "HEAD") or "main"


def target_path(source: Path) -> Path:
    """Map asset names to project names.

    Assets avoid the names `.claude`, `CLAUDE.md`, and `SKILL.md` so that agents do
    not load them as live configuration from inside this skill.
    """
    parts = [f".{part[4:]}" if part.startswith("dot-") else part for part in source.relative_to(ASSETS).parts]
    return Path(*parts[:-1], parts[-1].removesuffix(".tmpl"))


def render(source: Path, args: argparse.Namespace) -> str:
    text = source.read_text(encoding="utf-8")
    values = {"PROJECT_NAME": args.name, "DEFAULT_BRANCH": args.default_branch}
    values |= {name.upper(): getattr(args, name) for name in COMMANDS}
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", json.dumps(value)[1:-1] if ".json" in source.suffixes else value)
    return text


def main() -> int:
    sys.stdout.reconfigure(errors="backslashreplace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path.cwd())
    parser.add_argument("--name", help="defaults to the folder name")
    parser.add_argument("--default-branch")
    for name in COMMANDS:
        parser.add_argument(f"--{name}", required=True, help="command, or 'none' if the project has none")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    args.project = args.project.expanduser().resolve()
    if not args.project.is_dir():
        parser.error(f"not a directory: {args.project}")
    if args.project == ASSETS.parents[1] or ASSETS.parents[1] in args.project.parents:
        parser.error("refusing to scaffold inside the skill itself")
    args.name = args.name or args.project.name
    args.default_branch = args.default_branch or detect_default_branch(args.project)

    kept = 0
    for source in sorted(path for path in ASSETS.rglob("*") if path.is_file()):
        relative = target_path(source)
        target = args.project / relative
        if target.exists():
            kept += 1
            print(f"KEEP    {relative.as_posix()}  (template: {source})")
            continue
        print(f"CREATE  {relative.as_posix()}")
        if not args.dry_run:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(render(source, args), encoding="utf-8", newline="\n")
    print(f"default branch: {args.default_branch}" + (" (dry run, nothing written)" if args.dry_run else ""))
    if kept:
        print(f"{kept} existing file(s) kept unchanged; merge the missing parts by hand.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
