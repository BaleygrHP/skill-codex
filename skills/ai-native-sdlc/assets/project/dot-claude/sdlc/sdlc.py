#!/usr/bin/env python3
"""AI-Native SDLC helper: feature artifacts, gates, checks, and the Claude Code guard hook.

Standard library only. Run `python .claude/sdlc/sdlc.py --help`.
"""

import argparse
import fnmatch
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ARTIFACTS = ("intent", "spec", "plan")
MARKER = "TODO(sdlc)"
FEATURE_BRANCH = re.compile(r"^(feature|design)/(F\d{3,}-[a-z0-9-]+)$")
GUARD_PATHS = (".claude/sdlc/*", ".claude/hooks/*", ".claude/settings*.json")
REQUIRED_FILES = (
    "CLAUDE.md",
    "REVIEW.md",
    "docs/SDLC.md",
    "docs/templates/intent.md",
    "docs/templates/spec.md",
    "docs/templates/plan.md",
    "docs/templates/incident.md",
    ".claude/settings.json",
    ".claude/hooks/guard.sh",
    ".claude/agents/reviewer.md",
    ".claude/agents/verifier.md",
    ".claude/skills/sdlc-feature/SKILL.md",
)
FILLED_FILES = ("CLAUDE.md", "REVIEW.md", ".github/workflows/sdlc.yml")


def load_config(root: Path) -> dict:
    return json.loads((root / ".claude/sdlc/config.json").read_text(encoding="utf-8"))


def git(root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=root, capture_output=True, encoding="utf-8", errors="replace"
    )
    return result.stdout.strip() if result.returncode == 0 else ""


def current_branch(root: Path) -> str:
    return git(root, "symbolic-ref", "--short", "-q", "HEAD")


def matches(path: str, patterns: list[str] | tuple[str, ...]) -> bool:
    return any(fnmatch.fnmatchcase(path, pattern) for pattern in patterns)


# --- feature artifacts -------------------------------------------------------


def field(text: str, label: str) -> str:
    match = re.search(rf"^\*\*{label}:\*\*[ \t]*(.*?)[ \t]*$", text, re.MULTILINE)
    return match.group(1) if match else ""


def is_approved(text: str) -> bool:
    return field(text, "Status").lower() == "approved"


def feature_errors(folder: Path, needed: tuple[str, ...] = ARTIFACTS) -> list[str]:
    """Explain why a feature may not move on to implementation or merge."""
    if not folder.is_dir():
        return [f"missing feature folder: {folder.name}"]
    errors, texts = [], {}
    for name in needed:
        path = folder / f"{name}.md"
        if not path.is_file():
            errors.append(f"{name}.md is missing")
            continue
        text = texts[name] = path.read_text(encoding="utf-8")
        if not is_approved(text):
            errors.append(f"{name}.md is not approved")
        elif not re.search(r"\w", field(text, "Approved by")):
            errors.append(f"{name}.md does not say who approved it")
        if MARKER in text:
            errors.append(f"{name}.md still contains {MARKER}")
    if "spec" in texts:
        criteria = set(re.findall(r"\bAC\d+\b", texts["spec"]))
        if not criteria:
            errors.append("spec.md has no acceptance criteria (AC1, AC2, ...)")
        if "plan" in texts:
            covered = set(re.findall(r"\bAC\d+\b", texts["plan"]))
            errors.extend(f"plan.md has no proof for {item}" for item in sorted(criteria - covered))
    return errors


def branch_errors(root: Path, config: dict, branch: str) -> list[str]:
    match = FEATURE_BRANCH.match(branch)
    if not match:
        if branch.startswith(("feature/", "design/")):
            return [f"branch must look like feature/F001-short-name, got {branch}"]
        return []
    needed = ARTIFACTS if match.group(1) == "feature" else ARTIFACTS[:2]
    return feature_errors(root / config["features_dir"] / match.group(2), needed)


def slugify(title: str) -> str:
    text = unicodedata.normalize("NFKD", title.lower().replace("đ", "d"))
    text = "".join(char for char in text if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")[:50].strip("-") or "feature"


def command_new(args: argparse.Namespace) -> int:
    config = load_config(ROOT)
    features = ROOT / config["features_dir"]
    # Look at branches too, so work in progress elsewhere keeps its number.
    known = [path.name for path in features.glob("F*")] if features.is_dir() else []
    known += git(ROOT, "for-each-ref", "--format=%(refname)", "refs/heads", "refs/remotes").splitlines()
    numbers = [int(number) for name in known for number in re.findall(r"(?:^|/)F(\d{3,})-", name)]
    name = f"F{max(numbers, default=0) + 1:03d}-{slugify(args.title)}"
    prefix = "design" if args.high_risk else "feature"
    if subprocess.run(["git", "switch", "-c", f"{prefix}/{name}"], cwd=ROOT).returncode:
        return 1
    folder = features / name
    folder.mkdir(parents=True)
    owner = git(ROOT, "config", "user.name") or MARKER
    for artifact in ARTIFACTS:
        text = (ROOT / f"docs/templates/{artifact}.md").read_text(encoding="utf-8")
        for key, value in {"TITLE": args.title, "OWNER": owner, "DATE": date.today().isoformat()}.items():
            text = text.replace("{{" + key + "}}", value)
        (folder / f"{artifact}.md").write_text(text, encoding="utf-8", newline="\n")
    print(f"{folder.relative_to(ROOT).as_posix()} on branch {prefix}/{name}")
    return 0


def report(errors: list[str], success: str) -> int:
    for error in errors:
        print(f"FAIL  {error}")
    if not errors:
        print(f"OK    {success}")
    return 1 if errors else 0


def command_check(args: argparse.Namespace) -> int:
    branch = args.branch or current_branch(ROOT)
    errors = branch_errors(ROOT, load_config(ROOT), branch)
    kind = "feature artifacts are approved" if FEATURE_BRANCH.match(branch) else "no feature artifacts required"
    return report(errors, f"{branch}: {kind}")


# --- verification ------------------------------------------------------------


def command_verify(args: argparse.Namespace) -> int:
    commands = load_config(ROOT)["commands"]
    failures = [f"no {name} command configured" for name, value in commands.items() if not value]
    active = {name: value for name, value in commands.items() if value and value != "none"}
    if not active:
        failures.append("nothing to verify: every command is 'none'")
    for name, command in active.items():
        print(f"==> {name}: {command}", flush=True)
        code = subprocess.run(command, shell=True, cwd=ROOT).returncode
        if code:
            failures.append(f"{name} exited with {code}")
    return report(failures, "all configured checks passed: " + ", ".join(active))


def command_doctor(args: argparse.Namespace) -> int:
    errors = [f"missing {name}" for name in REQUIRED_FILES if not (ROOT / name).is_file()]
    for name in FILLED_FILES:
        path = ROOT / name
        if path.is_file() and MARKER in path.read_text(encoding="utf-8"):
            errors.append(f"{name} still contains {MARKER}")
    claude_md = ROOT / "CLAUDE.md"
    if claude_md.is_file() and "sdlc-feature" not in claude_md.read_text(encoding="utf-8"):
        errors.append("CLAUDE.md does not mention the /sdlc-feature workflow; merge the template sections")
    commands = load_config(ROOT)["commands"]
    errors += [f"no {name} command configured; use 'none' if there is none" for name, value in commands.items() if not value]
    settings = ROOT / ".claude/settings.json"
    if settings.is_file():
        hooks = json.loads(settings.read_text(encoding="utf-8")).get("hooks", {})
        if "guard.sh" not in json.dumps(hooks.get("PreToolUse", [])):
            errors.append(".claude/settings.json does not run the guard hook")
    if not git(ROOT, "rev-parse", "--git-dir"):
        errors.append("not a Git repository")
    if not (ROOT / ".github/workflows/sdlc.yml").is_file():
        print("NOTE  no .github/workflows/sdlc.yml; make sure other CI runs `check` and `verify`")
    return report(errors, "setup is complete")


def command_eval(args: argparse.Namespace) -> int:
    """Run each case with Claude Code in a disposable worktree, then its check command."""
    cases = sorted((ROOT / "evals/cases").glob("*.json"))
    claude = shutil.which("claude")
    if not cases or not claude:
        return report(["no cases in evals/cases" if not cases else "claude is not on PATH"], "")
    failures = []
    for case in cases:
        spec = json.loads(case.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as folder:
            tree = Path(folder) / "repo"
            subprocess.run(["git", "worktree", "add", "-q", "--detach", str(tree), "HEAD"], cwd=ROOT, check=True)
            try:
                run = subprocess.run(
                    [claude, "-p", "--allowedTools", ",".join(spec["allowed_tools"])],
                    cwd=tree, input=spec["prompt"], encoding="utf-8", timeout=spec.get("timeout_seconds", 900),
                )
                passed = run.returncode == 0 and subprocess.run(spec["check"], shell=True, cwd=tree).returncode == 0
            except subprocess.TimeoutExpired:
                passed = False
            finally:
                subprocess.run(["git", "worktree", "remove", "--force", str(tree)], cwd=ROOT)
        print(f"{'PASS' if passed else 'FAIL'}  {case.stem}", flush=True)
        if not passed:
            failures.append(case.stem)
    return report(failures, f"{len(cases)} eval(s) passed")


# --- guard hook --------------------------------------------------------------


def repository_root(path: Path) -> Path | None:
    """Return the managed checkout containing a path; it may be a worktree."""
    for parent in (path, *path.parents):
        if (parent / ".git").exists():
            return parent if (parent / ".claude/sdlc/config.json").is_file() else None
    return None


def text_after_edit(path: Path, tool_input: dict) -> str:
    if "content" in tool_input:
        return tool_input["content"]
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    old, new = tool_input.get("old_string", ""), tool_input.get("new_string", "")
    return text.replace(old, new, -1 if tool_input.get("replace_all") else 1)


def guard_edit(tool_input: dict, cwd: Path) -> tuple[str, str] | None:
    path = (cwd / (tool_input.get("file_path") or tool_input["notebook_path"])).resolve()
    root = repository_root(path.parent)
    if root is None:
        return None
    config = load_config(root)
    relative = path.relative_to(root).as_posix()
    if matches(relative, GUARD_PATHS):
        return "ask", f"{relative} controls the SDLC guard rails. Allow this change?"
    if relative.startswith(config["features_dir"] + "/") and path.stem in ARTIFACTS:
        if is_approved(text_after_edit(path, tool_input)):
            return "ask", f"Approve this version of {relative}? Allowing the edit records your approval."
        return None
    if matches(relative, config["process_paths"]):
        return None
    branch = current_branch(root)
    if branch == config["default_branch"]:
        return "deny", (
            f"Do not edit code on {branch}. Start a feature with `sdlc.py new \"<title>\"`, "
            "or create a fix/<name> or chore/<name> branch for a small change."
        )
    if branch.startswith("design/"):
        return "deny", "A design/ branch holds only intent and spec. Merge it, then implement on feature/."
    errors = branch_errors(root, config, branch)
    if errors:
        return "deny", "Implementation needs an approved intent, spec, and plan: " + "; ".join(errors)
    if (
        branch.startswith("fix/")
        and matches(relative, config["test_paths"])
        and git(root, "ls-tree", "--name-only", "HEAD", "--", relative)
    ):
        return "ask", f"{relative} is a committed test. Changing it during a fix can weaken the check. Allow?"
    return None


def pushes_to_default(command: str, default: str, branch: str) -> bool:
    for segment in re.split(r"[;&|\n]+", command):
        match = re.search(r"\bgit\b(?:\s+-\S+(?:\s+[^-\s]\S*)?)*\s+push\b(.*)", segment)
        if not match:
            continue
        words = [word.strip("\"'") for word in match.group(1).split()]
        targets = [word for word in words if not word.startswith("-")][1:]
        if {"--all", "--mirror"} & set(words):
            return True
        if not targets or targets == ["HEAD"]:
            if branch == default:
                return True
        elif any(target.lstrip("+").split(":")[-1] in (default, f"refs/heads/{default}") for target in targets):
            return True
    return False


def guard_shell(command: str, agent: str, cwd: Path) -> tuple[str, str] | None:
    if agent == "reviewer" and (
        not re.match(r"\s*git\s+(diff|log|show|status|blame)\b", command)
        or re.search(r"[;&|<>`\n]|\$\(|--output|--ext-diff", command)
    ):
        return "deny", "The reviewer is read-only: use a single git diff, log, show, status, or blame command."
    root = repository_root(cwd)
    if root is None:
        return None
    config = load_config(root)
    if "push" in command and pushes_to_default(command, config["default_branch"], current_branch(root)):
        return "deny", f"Pushing to {config['default_branch']} is reserved for merged pull requests."
    if re.search(r"\bgh\s+pr\s+merge\b|\bgh\s+api\b.*/merge\b", command):
        return "deny", "A person merges pull requests; that is the final approval."
    if any(re.search(pattern, command, re.IGNORECASE) for pattern in config["production_patterns"]):
        return "deny", "Production releases need a person. Prepare the command and let the release owner run it."
    if (
        config["features_dir"] in command.replace("\\", "/")
        and re.search(r"\bapproved\b", command, re.IGNORECASE)
        and re.search(r">|\bsed\b|\btee\b|\bpython|\bperl\b|Set-Content|Out-File|-replace", command, re.IGNORECASE)
    ):
        return "ask", "This command may mark a feature document as approved. Do you approve it?"
    return None


def command_hook(args: argparse.Namespace) -> int:
    event = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    tool_input, cwd = event["tool_input"], Path(event.get("cwd") or ROOT)
    if event["tool_name"] in ("Bash", "PowerShell"):
        decision = guard_shell(tool_input["command"], event.get("agent_type") or "", cwd)
    else:
        decision = guard_edit(tool_input, cwd)
    if decision:
        output = {"hookEventName": "PreToolUse", "permissionDecision": decision[0], "permissionDecisionReason": decision[1]}
        print(json.dumps({"hookSpecificOutput": output}))
    return 0


def main() -> int:
    sys.stdout.reconfigure(errors="backslashreplace")
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    new = commands.add_parser("new", help="create a feature branch with intent, spec, and plan")
    new.add_argument("title")
    new.add_argument("--high-risk", action="store_true", help="review intent and spec in their own PR first")
    new.set_defaults(run=command_new)
    check = commands.add_parser("check", help="check the feature artifacts required by a branch")
    check.add_argument("--branch", help="defaults to the current branch")
    check.set_defaults(run=command_check)
    for name, run, text in (
        ("verify", command_verify, "run the configured build, test, and lint commands"),
        ("doctor", command_doctor, "check that the setup is complete"),
        ("eval", command_eval, "run evals/cases with Claude Code; uses paid model calls"),
        ("hook", command_hook, "PreToolUse guard; reads the event from stdin"),
    ):
        commands.add_parser(name, help=text).set_defaults(run=run)
    args = parser.parse_args()
    if args.command != "hook":
        return args.run(args)
    try:
        return args.run(args)
    except Exception as error:  # A guard that crashes must block, not wave the call through.
        print(f"SDLC guard failed, so the action is blocked: {error!r}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
