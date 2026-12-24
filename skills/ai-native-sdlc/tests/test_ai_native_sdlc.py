import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SKILL = Path(__file__).resolve().parents[1]
SCAFFOLD = SKILL / "scripts" / "scaffold.py"
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"}
# On Windows a bare "bash" can resolve to WSL; Claude Code uses Git Bash.
GIT = shutil.which("git")
GIT_BASH = Path(GIT).parents[1] / "bin" / "bash.exe" if sys.platform == "win32" else None
BASH = str(GIT_BASH) if GIT_BASH and GIT_BASH.is_file() else shutil.which("bash")


def run(*args, cwd, stdin=None):
    return subprocess.run([str(arg) for arg in args], cwd=cwd, input=stdin, capture_output=True, encoding="utf-8", env=ENV)


def scaffold(project, *extra, test="exit 0"):
    return run(sys.executable, SCAFFOLD, "--project", project, "--build", "none", "--test", test, "--lint", "none", *extra, cwd=project)


class SdlcTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.base.cleanup)
        cls.template = Path(cls.base.name) / "template"
        cls.template.mkdir()
        run("git", "init", "-q", "-b", "main", cwd=cls.template)
        for key, value in {"user.name": "Dana", "user.email": "tests@example.invalid", "core.autocrlf": "false"}.items():
            run("git", "config", key, value, cwd=cls.template)
        (cls.template / "tests").mkdir()
        (cls.template / "tests" / "test_app.py").write_text("old\n", encoding="utf-8")
        result = scaffold(cls.template)
        assert result.returncode == 0, result.stderr
        run("git", "add", ".", cwd=cls.template)
        run("git", "commit", "-qm", "setup", cwd=cls.template)

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve() / "app"
        shutil.copytree(self.template, self.root)

    def git(self, *args):
        result = run("git", *args, cwd=self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.strip()

    def sdlc(self, *args, ok=True):
        result = run(sys.executable, ".claude/sdlc/sdlc.py", *args, cwd=self.root)
        self.assertEqual(result.returncode == 0, ok, result.stdout + result.stderr)
        return result.stdout

    def hook(self, tool, tool_input, **extra):
        event = {"tool_name": tool, "tool_input": tool_input, "cwd": str(self.root), **extra}
        result = run(sys.executable, ".claude/sdlc/sdlc.py", "hook", cwd=self.root, stdin=json.dumps(event))
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)["hookSpecificOutput"]["permissionDecision"] if result.stdout else None

    def write_file(self, path):
        return self.hook("Write", {"file_path": str(self.root / path), "content": "x"})

    def shell(self, command, tool="Bash", **extra):
        return self.hook(tool, {"command": command}, **extra)

    def new_feature(self, *args):
        self.sdlc("new", "Đăng nhập bằng OTP", *args)
        return self.root / "docs/features/F001-dang-nhap-bang-otp"

    def approve(self, folder, *names):
        for name in names:
            path = folder / f"{name}.md"
            text = path.read_text(encoding="utf-8").replace("TODO(sdlc)", "done")
            text = text.replace("**Status:** Draft", "**Status:** Approved").replace("**Approved by:**", "**Approved by:** Dana")
            path.write_text(text, encoding="utf-8")


class ScaffoldTests(SdlcTestCase):
    def test_creates_every_file_with_values_filled_in(self):
        for name in ("CLAUDE.md", "REVIEW.md", ".claude/settings.json", ".claude/skills/sdlc-feature/SKILL.md",
                     ".claude/agents/reviewer.md", ".github/workflows/sdlc.yml", "evals/cases/.gitkeep"):
            self.assertTrue((self.root / name).is_file(), name)
        leftovers = [path for path in self.root.rglob("*") if path.name.startswith("dot-") or path.suffix == ".tmpl"]
        self.assertEqual(leftovers, [])
        self.assertNotIn("{{", (self.root / "CLAUDE.md").read_text(encoding="utf-8"))
        json.loads((self.root / ".claude/settings.json").read_text(encoding="utf-8"))

    def test_never_overwrites_and_dry_run_writes_nothing(self):
        with tempfile.TemporaryDirectory() as folder:
            project = Path(folder)
            (project / "CLAUDE.md").write_text("mine", encoding="utf-8")
            self.assertEqual(scaffold(project, "--dry-run").returncode, 0)
            self.assertEqual([path.name for path in project.iterdir()], ["CLAUDE.md"])
            result = scaffold(project)
            self.assertIn("KEEP    CLAUDE.md", result.stdout)
            self.assertEqual((project / "CLAUDE.md").read_text(encoding="utf-8"), "mine")

    def test_command_with_quotes_stays_valid_json(self):
        with tempfile.TemporaryDirectory() as folder:
            command = 'pytest -k "not slow" C:\\t'
            self.assertEqual(scaffold(Path(folder), test=command).returncode, 0)
            config = json.loads((Path(folder) / ".claude/sdlc/config.json").read_text(encoding="utf-8"))
            self.assertEqual(config["commands"]["test"], command)

    def test_doctor_passes_only_after_files_are_filled_in(self):
        self.assertIn("CLAUDE.md still contains", self.sdlc("doctor", ok=False))
        for name in ("CLAUDE.md", "REVIEW.md", ".github/workflows/sdlc.yml"):
            path = self.root / name
            path.write_text(path.read_text(encoding="utf-8").replace("TODO(sdlc)", "done"), encoding="utf-8")
        self.sdlc("doctor")
        (self.root / "CLAUDE.md").write_text("# Existing file, not merged\n", encoding="utf-8")
        self.assertIn("CLAUDE.md does not mention", self.sdlc("doctor", ok=False))
        (self.root / ".claude/settings.json").write_text("{}", encoding="utf-8")
        self.assertIn("guard hook", self.sdlc("doctor", ok=False))


class FeatureTests(SdlcTestCase):
    def test_feature_passes_check_only_when_approved_and_traceable(self):
        folder = self.new_feature()
        self.assertEqual(self.git("branch", "--show-current"), f"feature/{folder.name}")
        self.assertIn("intent.md is not approved", self.sdlc("check", ok=False))
        self.approve(folder, "intent", "spec", "plan")
        self.sdlc("check")
        spec = folder / "spec.md"
        spec.write_text(spec.read_text(encoding="utf-8") + "\nAC2 locks after five tries\n", encoding="utf-8")
        self.assertIn("no proof for AC2", self.sdlc("check", ok=False))

    def test_high_risk_branch_needs_intent_and_spec_only(self):
        folder = self.new_feature("--high-risk")
        self.approve(folder, "intent", "spec")
        self.sdlc("check")
        self.sdlc("check", "--branch", f"feature/{folder.name}", ok=False)

    def test_numbers_continue_across_branches(self):
        self.git("branch", "feature/F007-elsewhere")
        self.assertIn("F008-next", self.sdlc("new", "Next"))

    def test_malformed_feature_branch_fails_and_small_change_passes(self):
        self.sdlc("check", "--branch", "feature/login", ok=False)
        self.sdlc("check", "--branch", "feature/F009-missing", ok=False)
        self.sdlc("check", "--branch", "chore/typo")

    def test_verify_reports_command_result(self):
        self.sdlc("verify")
        config = self.root / ".claude/sdlc/config.json"
        config.write_text(config.read_text(encoding="utf-8").replace("exit 0", "exit 3"), encoding="utf-8")
        self.assertIn("test exited with 3", self.sdlc("verify", ok=False))
        config.write_text(config.read_text(encoding="utf-8").replace("exit 3", "none"), encoding="utf-8")
        self.assertIn("nothing to verify", self.sdlc("verify", ok=False))

    def test_eval_runs_cases_in_a_disposable_worktree(self):
        self.assertIn("no cases", self.sdlc("eval", ok=False))
        tools = self.root.parent / "bin"
        tools.mkdir()
        if sys.platform == "win32":
            (tools / "claude.cmd").write_text("@echo off\nmore > prompt.txt\n", encoding="utf-8")
        else:
            (tools / "claude").write_text("#!/bin/sh\ncat > prompt.txt\n", encoding="utf-8")
            (tools / "claude").chmod(0o755)
        for name, check in {"good": "git ls-files --others --error-unmatch prompt.txt", "bad": "exit 1"}.items():
            case = {"prompt": "p", "allowed_tools": ["Read"], "check": check}
            (self.root / f"evals/cases/{name}.json").write_text(json.dumps(case), encoding="utf-8")
        with mock.patch.dict(ENV, PATH=f"{tools}{os.pathsep}{os.environ['PATH']}"):
            output = self.sdlc("eval", ok=False)
        self.assertIn("PASS  good", output)
        self.assertIn("FAIL  bad", output)
        self.assertFalse((self.root / "prompt.txt").exists())
        self.assertEqual(len(self.git("worktree", "list").splitlines()), 1)


class GuardTests(SdlcTestCase):
    def test_code_is_blocked_until_plan_is_approved(self):
        self.assertEqual(self.write_file("src/app.py"), "deny")
        folder = self.new_feature()
        self.assertEqual(self.write_file("src/app.py"), "deny")
        self.assertIsNone(self.write_file("docs/notes.md"))
        self.approve(folder, "intent", "spec", "plan")
        self.assertIsNone(self.write_file("src/new/app.py"))

    def test_design_branch_never_allows_code(self):
        self.approve(self.new_feature("--high-risk"), "intent", "spec", "plan")
        self.assertEqual(self.write_file("src/app.py"), "deny")

    def test_approving_a_document_asks_the_user(self):
        intent = self.new_feature() / "intent.md"
        edit = {"file_path": str(intent), "old_string": "**Status:** Draft"}
        self.assertEqual(self.hook("Edit", {**edit, "new_string": "**Status:** Approved"}), "ask")
        self.assertIsNone(self.hook("Edit", {**edit, "new_string": "**Status:** Draft "}))
        self.approve(intent.parent, "intent")
        self.assertEqual(self.hook("Edit", {"file_path": str(intent), "old_string": "done", "new_string": "new"}), "ask")
        self.assertEqual(self.shell(f"sed -i s/Draft/Approved/ docs/features/{intent.parent.name}/intent.md"), "ask")

    def test_committed_test_is_protected_during_a_fix(self):
        self.git("switch", "-qc", "fix/login")
        self.assertEqual(self.write_file("tests/test_app.py"), "ask")
        self.assertIsNone(self.write_file("tests/test_new.py"))
        self.assertIsNone(self.write_file("src/app.py"))

    def test_guard_rails_protect_themselves_and_ignore_other_folders(self):
        for name in (".claude/sdlc/sdlc.py", ".claude/settings.json", ".claude/settings.local.json"):
            self.assertEqual(self.write_file(name), "ask", name)
        self.assertIsNone(self.hook("Write", {"file_path": str(self.root.parent / "other.py"), "content": "x"}))

    def test_edits_in_a_worktree_use_that_worktrees_branch(self):
        tree = self.root.parent / "tree"
        self.git("worktree", "add", "-q", "-b", "chore/x", str(tree))
        self.assertIsNone(self.hook("Write", {"file_path": str(tree / "src/app.py"), "content": "x"}))

    def test_shell_commands(self):
        cases = {
            "git push origin main": "deny",
            "git push": "deny",
            "git add . && git push -u origin HEAD:main": "deny",
            "git -C . push origin +refs/heads/main": "deny",
            "gh pr merge 12 --squash": "deny",
            "npm run deploy -- --env production": "deny",
            "git push -u origin feature/main": None,
            "git push origin feature/F001-main": None,
            "git stash push main": None,
            "npm run deploy -- --env staging": None,
            "grep Approved docs/features/F001-x/spec.md": None,
        }
        for command, expected in cases.items():
            with self.subTest(command):
                self.assertEqual(self.shell(command), expected)
        self.assertEqual(self.shell("git push origin main", tool="PowerShell"), "deny")
        self.git("switch", "-qc", "chore/x")
        self.assertIsNone(self.shell("git push"))

    def test_reviewer_is_limited_to_read_only_git(self):
        for command in ("git diff main...HEAD", "git log --oneline -5"):
            self.assertIsNone(self.shell(command, agent_type="reviewer"), command)
        for command in ("rm x", "git diff --output=x", "git diff | tee x", "git commit -m x", "git show $(rm x)"):
            self.assertEqual(self.shell(command, agent_type="reviewer"), "deny", command)

    def test_configured_hook_command_blocks_and_fails_closed(self):
        settings = json.loads((self.root / ".claude/settings.json").read_text(encoding="utf-8"))
        command = settings["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
        command = command.replace("${CLAUDE_PROJECT_DIR}", self.root.as_posix())
        event = {"tool_name": "Bash", "tool_input": {"command": "git push origin main"}, "cwd": str(self.root)}
        result = run(BASH, "-c", command, cwd=self.root, stdin=json.dumps(event))
        self.assertIn('"deny"', result.stdout, result.stderr)
        crashed = run(BASH, "-c", command, cwd=self.root, stdin="not json")
        self.assertEqual(crashed.returncode, 2)
        self.assertIn("blocked", crashed.stderr)
        no_python = run(BASH, "-c", f"PATH=/nowhere; . {(self.root / '.claude/hooks/guard.sh').as_posix()}", cwd=self.root, stdin="{}")
        self.assertEqual(no_python.returncode, 2)


if __name__ == "__main__":
    unittest.main()
