"""Regression tests for lifecycle, review, and closeout gate bypasses."""

import contextlib
import importlib.util
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock


TOOL = Path(__file__).resolve().parents[1] / "scripts" / "ticket_tool.py"
SPEC = importlib.util.spec_from_file_location("ticket_tool_gates", TOOL)
ticket_tool = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(ticket_tool)

APPROVED = "# Review\n\n## Findings\n\n- none\n\n## Verdict\n\nAPPROVED\n"


class GateTestCase(unittest.TestCase):
    project_subdir = ""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name) / "repo"
        self.project = self.repo / self.project_subdir
        self.project.mkdir(parents=True)
        self.git("init", "-q")
        self.write("app.py", "value = 1\n")
        self.cli("init")
        self.commit("baseline")

    def git(self, *args):
        subprocess.run(
            ["git", "-c", "user.name=Tests", "-c", "user.email=tests@example.invalid",
             "-c", "core.autocrlf=false", *args],
            cwd=self.repo, check=True, capture_output=True,
        )

    def commit(self, message):
        self.git("add", ".")
        self.git("commit", "-q", "-m", message)

    def cli(self, command, *args, ok=True):
        """Run the CLI in-process; ok=None skips the exit-code assertion."""
        output = io.StringIO()
        argv = [str(TOOL), command, "--project", str(self.project), *args]
        with mock.patch("sys.argv", argv), contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            code = ticket_tool.main()
        if ok is not None:
            self.assertEqual(code == 0, ok, f"{command} exited {code}: {output.getvalue()}")
        return output.getvalue()

    def write(self, relative, text):
        path = self.project / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")

    def ticket(self, review=APPROVED, status="IN-REVIEW"):
        """Create a ticket whose artifacts are complete apart from the given review."""
        name = Path(self.cli("new", "--title", "T").strip().splitlines()[-1]).name
        readme = self.project / "Issue" / name / "README.md"
        text = readme.read_text(encoding="utf-8").replace("- [ ]", "- [x]")
        self.write(f"Issue/{name}/README.md", text.replace("**Status:** OPEN", f"**Status:** {status}"))
        self.write(f"Issue/{name}/spec.md", "# Spec\n\n## Acceptance Criteria\n\nAC1 works\n")
        self.write(f"Issue/{name}/diff-note.md", "# Diff\n\n## Tests run\n\nunit tests: ok\n")
        self.write(f"Issue/{name}/review.md", review)
        return name

    def freeze(self, name, *args, ok=True):
        return self.cli("review-freeze", "--ticket", name, *args, ok=ok)

    def close(self, name, ok=True):
        return self.cli("close", "--ticket", name, ok=ok)

    def manifest(self, name):
        path = self.project / "Issue" / name / "reviewed-files.json"
        return json.loads(path.read_text(encoding="utf-8"))


class ReviewVerdictTests(GateTestCase):
    def test_only_a_structured_approval_counts(self):
        rejected = {
            "negated": "## Verdict\n\nNOT APPROVED\n",
            "other text says pass": "- unit tests PASS\n\n## Verdict\n\nCHANGES REQUESTED\n",
            "prose only": "This would be APPROVED once fixed.\n",
            "conditional": "## Verdict\n\nAPPROVED once the tests are fixed\n",
            "conflicting status": "**Status:** PENDING\n\n## Verdict\n\nAPPROVED\n",
            "two verdicts": "## Verdict\n\nAPPROVED\n\n## Verdict\n\nCHANGES REQUESTED\n",
            "withdrawn in section": "## Verdict\n\nAPPROVED\n\nCHANGES REQUESTED after retest\n",
            "commented out": "## Verdict\n\n<!--\nAPPROVED\n-->\n",
        }
        for label, review in rejected.items():
            with self.subTest(label):
                self.assertFalse(ticket_tool.review_approved(review))
        accepted = {
            "section": APPROVED,
            "field": "**Verdict:** APPROVED\n",
            "with status and rationale": "**Status:** APPROVED\n\n## Verdict\n\n**PASS**\n\nApproved by the tech lead; all criteria met.\n",
        }
        for label, review in accepted.items():
            with self.subTest(label):
                self.assertTrue(ticket_tool.review_approved(review))

    def test_rejected_review_cannot_freeze_or_close(self):
        name = self.ticket("# Review\n\n## Verdict\n\nNOT APPROVED\n")
        self.write("app.py", "value = 2\n")
        self.freeze(name, ok=False)
        self.close(name, ok=False)

    def test_finding_needs_an_explicit_resolved_state(self):
        for line in (
            "- HIGH auth bypass, not fixed",
            "- HIGH: the fixed-width parser overflows",
            "- BLOCKER: socket is never closed",
            "| F1 | HIGH | OPEN | was RESOLVED earlier |",
            "- HIGH: RESOLVED; REOPENED",
        ):
            with self.subTest(line):
                self.assertIsNotNone(ticket_tool.review_has_unresolved_severity(line))
        for line in (
            "| F1 | HIGH | RESOLVED | auth bypass |",
            "- HIGH: auth bypass - RESOLVED",
            "- [FIXED] HIGH auth bypass",
        ):
            with self.subTest(line):
                self.assertIsNone(ticket_tool.review_has_unresolved_severity(line))


class ReviewScopeTests(GateTestCase):
    def test_changed_content_needs_a_new_review_before_refreeze(self):
        name = self.ticket()
        self.write("app.py", "value = 2\n")
        self.freeze(name)
        self.freeze(name)  # Nothing changed: repeating the freeze is harmless.
        self.write("app.py", "value = 666\n")
        self.close(name, ok=False)
        self.assertIn("new review", self.freeze(name, ok=False))
        self.close(name, ok=False)
        self.write(f"Issue/{name}/review.md", APPROVED + "\nRound 2: re-reviewed value change.\n")
        self.freeze(name)
        self.close(name)

    def test_widened_scope_or_changed_evidence_needs_a_new_review(self):
        name = self.ticket()
        self.write("app.py", "value = 2\n")
        self.freeze(name)
        self.write("extra.py", "x = 1\n")
        self.freeze(name, ok=False)
        (self.project / "extra.py").unlink()
        self.write(f"Issue/{name}/diff-note.md", "# Diff\n\n## Tests run\n\nskipped\n")
        self.freeze(name, ok=False)

    def test_uncommitted_file_added_after_freeze_blocks_close(self):
        name = self.ticket()
        self.write("app.py", "value = 2\n")
        self.freeze(name)
        self.write("late.py", "x = 1\n")
        self.assertIn("late.py", self.close(name, ok=False))

    def test_unreviewed_file_committed_with_reviewed_change_blocks_close(self):
        name = self.ticket()
        self.write("app.py", "value = 2\n")
        self.freeze(name)
        self.write("late.py", "x = 1\n")
        self.commit("reviewed change plus extra file")
        self.assertIn("late.py", self.close(name, ok=False))
        self.freeze(name, "--no-discover", "--path", "app.py")
        self.assertIn("late.py", self.close(name, ok=False))

    def test_unrelated_commit_after_freeze_does_not_block_close(self):
        name = self.ticket()
        self.write("app.py", "value = 2\n")
        self.freeze(name)
        self.commit("reviewed change")
        self.write("other.py", "x = 1\n")
        self.commit("unrelated")
        self.close(name)

    def test_deliberately_excluded_file_is_recorded_and_does_not_block_close(self):
        name = self.ticket()
        self.write("app.py", "value = 2\n")
        self.write("other_ticket.py", "x = 1\n")
        self.assertIn("other_ticket.py", self.freeze(name, "--no-discover", "--path", "app.py"))
        self.assertEqual(self.manifest(name)["out_of_scope"], ["other_ticket.py"])
        self.close(name)

    def test_non_ascii_paths_are_hashed_and_protected(self):
        self.write("tracked/đã-có.py", "value = 1\n")
        self.commit("add tracked file")
        name = self.ticket()
        self.write("tracked/đã-có.py", "value = 2\n")
        self.write("tài-liệu.py", "value = 1\n")
        self.freeze(name)
        entries = {item["path"]: item["expected"] for item in self.manifest(name)["files"]}
        self.assertEqual(entries, {"tracked/đã-có.py": "present", "tài-liệu.py": "present"})
        self.write("tài-liệu.py", "value = 666\n")
        self.close(name, ok=False)

    def test_explicit_path_that_never_existed_is_rejected(self):
        name = self.ticket()
        self.assertIn("typo.py", self.freeze(name, "--no-discover", "--path", "typo.py", ok=False))


class NestedProjectTests(GateTestCase):
    project_subdir = "services/api"

    def test_changes_are_discovered_relative_to_the_project(self):
        name = self.ticket()
        self.write("app.py", "value = 2\n")
        self.freeze(name)
        self.assertEqual(
            [(item["path"], item["expected"]) for item in self.manifest(name)["files"]],
            [("app.py", "present")],
        )
        self.commit("reviewed change")
        self.close(name)


class LifecycleTests(GateTestCase):
    def test_template_artifacts_do_not_advance(self):
        name = Path(self.cli("new", "--title", "T").strip().splitlines()[-1]).name
        self.assertIn("placeholder", self.cli("status", "--ticket", name, "--to", "SPEC-READY", ok=False))
        self.write(f"Issue/{name}/spec.md", "# Spec\n\n## Acceptance Criteria\n\nAC1 works\n")
        self.cli("status", "--ticket", name, "--to", "SPEC-READY")
        self.cli("status", "--ticket", name, "--to", "IN-PROGRESS")
        self.assertIn("diff-note", self.cli("status", "--ticket", name, "--to", "IN-REVIEW", ok=False))

    def test_close_requires_in_review(self):
        for status in ("OPEN", "IN-PROGRESS"):
            with self.subTest(status):
                name = self.ticket(status=status)
                self.freeze(name, "--allow-empty")
                self.assertIn("IN-REVIEW", self.close(name, ok=False))


class AuditTests(GateTestCase):
    def closed_ticket(self, content):
        name = self.ticket()
        self.write("app.py", content)
        self.freeze(name)
        self.commit("reviewed change")
        self.close(name)
        self.commit("close")
        return name

    def test_audit_detects_change_after_done_and_can_report_only(self):
        name = self.closed_ticket("value = 2\n")
        self.cli("audit", "--ticket", name)
        self.write("app.py", "value = 666\n")
        self.assertIn("review debt", self.cli("audit", "--ticket", name, ok=False))
        self.assertIn("review debt", self.cli("audit", "--ticket", name, "--report-only"))

    def test_later_reviewed_ticket_supersedes_shared_file(self):
        first = self.closed_ticket("value = 2\n")
        self.closed_ticket("value = 3\n")
        self.cli("audit")
        self.write(f"Issue/{first}/spec.md", "# Spec\n\n## Acceptance Criteria\n\nrewritten\n")
        self.cli("audit", "--ticket", first, ok=False)

    def test_unapproved_ticket_does_not_supersede(self):
        first = self.closed_ticket("value = 2\n")
        second = self.ticket()
        self.write("app.py", "value = 3\n")
        self.freeze(second)
        self.cli("audit", "--ticket", first)
        self.write(f"Issue/{second}/review.md", "## Verdict\n\nCHANGES REQUESTED\n")
        self.cli("audit", "--ticket", first, ok=False)

    def test_audit_flags_template_spec_behind_a_manual_status_edit(self):
        name = Path(self.cli("new", "--title", "T").strip().splitlines()[-1]).name
        self.cli("audit", "--ticket", name)
        readme = self.project / "Issue" / name / "README.md"
        ticket_tool.write_metadata_field(readme, "Status", "IN-PROGRESS")
        self.assertIn("placeholder", self.cli("audit", "--ticket", name, ok=False))


class FlowTests(GateTestCase):
    CLOSEOUT = "# Closeout\n\n## Final Evidence\n\nintegration run 12\n\n## Final Decision\n\n{}\n"

    def flow(self):
        return Path(self.cli("flow-new", "--title", "F").strip().splitlines()[-1]).name

    def link(self, flow, ticket, *args):
        self.cli("flow-link", "--flow", flow, "--ticket", ticket, "--milestone", "M1", *args)

    def test_flow_without_required_ticket_cannot_close(self):
        flow = self.flow()
        self.write(f"FLOW/{flow}/closeout.md", self.CLOSEOUT.format("APPROVED"))
        self.assertIn("no required ticket", self.cli("flow-close", "--flow", flow, ok=False))
        self.link(flow, self.ticket(), "--optional")
        self.assertIn("no required ticket", self.cli("flow-close", "--flow", flow, ok=False))

    def test_flow_closeout_needs_structured_decision_and_no_tbd(self):
        flow = self.flow()
        name = self.ticket()
        self.link(flow, name)
        self.freeze(name, "--allow-empty")
        self.close(name)
        closeout = f"FLOW/{flow}/closeout.md"
        for text in (
            self.CLOSEOUT.format("NOT APPROVED"),
            "# Closeout\n\nmigration is not DONE\n",
            self.CLOSEOUT.format("APPROVED").replace("integration run 12", "TBD"),
        ):
            with self.subTest(text):
                self.write(closeout, text)
                self.assertIn("closeout.md", self.cli("flow-close", "--flow", flow, ok=False))
        self.write(closeout, self.CLOSEOUT.format("APPROVED"))
        self.cli("flow-close", "--flow", flow)

    def test_ticket_awaiting_review_is_listed_as_waiting(self):
        flow = self.flow()
        name = self.ticket("# Review\n\n## Verdict\n\nPENDING\n")
        self.link(flow, name)
        wave = (self.project / "FLOW" / flow / "current-wave.md").read_text(encoding="utf-8")
        waiting = wave.split("## WAITING FOR REVIEW")[1].split("## CHANGES REQUESTED")[0]
        self.assertIn(name, waiting)
        self.assertIn("review has no final", waiting)


if __name__ == "__main__":
    unittest.main()
