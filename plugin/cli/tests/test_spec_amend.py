"""Tests for SPEC-AMEND: change an approved AC with one command.

`specone amend` is called through `specone.cli.main`, so a missing command is
an exit-code assertion failure, not an import error. Fixtures reuse the
temporary project and approve helpers of `test_approve.py`.

AC IDs of fixture specs are built from parts (`flow_support.ac_ids`) so that
tracing this repository does not count them as mentions of real ACs.
"""

from __future__ import annotations

import datetime
import io
import re
from pathlib import Path
from typing import Any
from unittest import mock

from tests.flow_support import (
    GWT,
    ac_ids,
    green_runs,
    read_state,
    spec_rel,
    state_file,
    write_state,
)
from tests.support import run_cli
from tests.test_approve import AC1, AC2, SPEC, ApproveCase, path_to

AC3 = ac_ids(SPEC, 3)[2]
SKILLS = Path(__file__).resolve().parents[2] / "skills"
REASON = "the owner asked for a softer error"
LATE_STATES = ("approved", "planned", "implementing", "reviewing", "verifying", "done")
TESTS_FILE = f"# {AC1}\n# {AC2}\n# {AC3}\ndef test_x():\n    pass\n"


def today_values() -> set[str]:
    """Returns today's date, local and UTC (the command may use either)."""
    return {
        datetime.date.today().isoformat(),
        datetime.datetime.now(datetime.UTC).date().isoformat(),
    }


def flat(text: str) -> str:
    """Collapses all whitespace runs to one space."""
    return " ".join(text.split())


class AmendCase(ApproveCase):
    """A temporary project with `DEMO` approved, then moved to a later state."""

    def late_project(self, state: str) -> Path:
        """Approves `DEMO` through the CLI, then puts it in a later state.

        Args:
            state: The state to leave it in, with the approval kept.

        Returns:
            The project root.
        """
        root = self.approved_project()
        approval = read_state(root, SPEC)["approval"]
        history = path_to(state)
        write_state(
            root,
            SPEC,
            state=state,
            approval=approval,
            history=history,
            runs=green_runs(len(history)),
        )
        (root / "tests").mkdir(exist_ok=True)
        (root / "tests" / "test_demo.py").write_text(TESTS_FILE, encoding="utf-8")
        return root

    def amend(self, root: Path, reason: str, *extra: str) -> tuple[int, str, str]:
        """Runs `specone amend DEMO --note -` with the reason on stdin.

        Args:
            root: The project root.
            reason: The stdin text.
            *extra: More arguments, such as `--json`.

        Returns:
            The exit code, stdout and stderr.
        """
        with mock.patch("sys.stdin", io.StringIO(reason)):
            return run_cli(["amend", SPEC, "--note", "-", "--root", str(root), *extra])

    def spec_text(self, root: Path) -> str:
        """Returns `DEMO`'s spec.md text."""
        return (root / spec_rel(SPEC)).read_text(encoding="utf-8")

    def history_lines(self, root: Path) -> list[str]:
        """Returns the list lines of the spec's `## History` section."""
        text = self.spec_text(root)
        section = text.split("## History", 1)[1]
        return [line.strip() for line in section.splitlines() if line.strip().startswith("- ")]

    def add_ac3(self, root: Path) -> None:
        """Adds a third AC to `DEMO`'s spec."""
        self.edit_spec(
            root,
            "## Constraints and non-goals",
            f"### {AC3}: Behaviour 3\n\n{GWT}\n## Constraints and non-goals",
        )


class AmendAC01Test(AmendCase):
    """SPEC-AMEND-AC01: amend records the change and asks for approval."""

    def check_amended(self, root: Path, origin: str, changed: list[str]) -> dict[str, Any]:
        """Runs amend and checks History, state, note and printed output."""
        unchanged = [ac for ac in (AC1, AC2, AC3) if ac not in changed]
        before = self.history_lines(root)
        code, out, err = self.amend(root, REASON + "\n")
        self.assertEqual(code, 0, f"specone amend failed: exit {code}; {out}{err}")
        # One History line: `- <today>: <AC IDs> amended: <reason>`.
        after = self.history_lines(root)
        self.assertEqual(after[: len(before)], before)
        added = after[len(before) :]
        self.assertEqual(len(added), 1, added)
        match = re.fullmatch(r"- (\d{4}-\d{2}-\d{2}): (.+) amended: (.+)", added[0])
        self.assertIsNotNone(match, added[0])
        assert match is not None
        self.assertIn(match.group(1), today_values())
        self.assertEqual(match.group(3), REASON)
        for ac in changed:
            self.assertIn(ac, match.group(2))
        for ac in unchanged:
            self.assertNotIn(ac, match.group(2))
        # The spec is back in spec_review, with the reason as the note.
        data = read_state(root, SPEC)
        self.assertEqual(data["state"], "spec_review", origin)
        self.assertIsNone(data["approval"])
        last = data["history"][-1]
        self.assertEqual(last["to"], "spec_review")
        self.assertEqual(last["note"], REASON)
        if origin == "done":
            moves = [(h["from"], h["to"]) for h in data["history"][-2:]]
            self.assertEqual(moves, [("done", "draft"), ("draft", "spec_review")])
        else:
            self.assertEqual(last["from"], origin)
        # Prints the changed AC IDs and the approve command from `specone next`.
        for ac in changed:
            self.assertIn(ac, out)
        self.assertTrue(
            "specone approve" in out or "/specone:approve" in out,
            f"no approve command printed: {out!r}",
        )
        return data

    def test_SPEC_AMEND_AC01_edited_ac_from_each_late_state(self) -> None:
        # SPEC-AMEND-AC01: an edited AC in any approved-or-later state.
        for origin in LATE_STATES:
            with self.subTest(origin=origin):
                root = self.late_project(origin)
                marker = f"### {AC1}: Behaviour 1\n\n{GWT}"
                self.edit_spec(
                    root, marker, marker.replace("**Then** it works", "**Then** it warns")
                )
                self.check_amended(root, origin, [AC1])

    def test_SPEC_AMEND_AC01_added_ac_is_named(self) -> None:
        # SPEC-AMEND-AC01: an added AC counts as changed and is named in History.
        root = self.late_project("implementing")
        self.add_ac3(root)
        self.check_amended(root, "implementing", [AC3])

    def test_SPEC_AMEND_AC01_changed_and_added_acs_both_named(self) -> None:
        # SPEC-AMEND-AC01: the History line names the changed and the added ACs.
        root = self.late_project("done")
        marker = f"### {AC2}: Behaviour 2\n\n{GWT}"
        self.edit_spec(root, marker, marker.replace("**Given** a thing", "**Given** two things"))
        self.add_ac3(root)
        self.check_amended(root, "done", [AC2, AC3])

    def test_SPEC_AMEND_AC01_no_change_exits_1_writes_nothing(self) -> None:
        # SPEC-AMEND-AC01: no AC changed since approval -> exit 1, nothing written.
        root = self.late_project("implementing")
        spec_before = (root / spec_rel(SPEC)).read_bytes()
        state_before = state_file(root, SPEC).read_bytes()
        code, out, err = self.amend(root, REASON)
        self.assertEqual(code, 1, f"exit {code}; {out}{err}")
        self.assertIn("no AC changed since approval", flat(out + err))
        self.assertEqual((root / spec_rel(SPEC)).read_bytes(), spec_before)
        self.assertEqual(state_file(root, SPEC).read_bytes(), state_before)

    def test_SPEC_AMEND_AC01_empty_reason_exits_2(self) -> None:
        # SPEC-AMEND-AC01: an empty reason is a usage error (exit 2), nothing written.
        root = self.late_project("approved")
        marker = f"### {AC1}: Behaviour 1\n\n{GWT}"
        self.edit_spec(root, marker, marker.replace("**Then** it works", "**Then** it warns"))
        spec_before = (root / spec_rel(SPEC)).read_bytes()
        state_before = state_file(root, SPEC).read_bytes()
        code, out, err = self.amend(root, "")
        self.assertNotIn("invalid choice", err, "the amend command is missing")
        self.assertEqual(code, 2, f"exit {code}; {out}{err}")
        self.assertEqual((root / spec_rel(SPEC)).read_bytes(), spec_before)
        self.assertEqual(state_file(root, SPEC).read_bytes(), state_before)

    def test_SPEC_AMEND_AC01_invalid_spec_from_done_changes_nothing(self) -> None:
        # SPEC-AMEND-AC01: a spec that fails validation is refused before any write,
        # so a spec in done is never left in draft without a History line.
        root = self.late_project("done")
        marker = f"### {AC1}: Behaviour 1\n\n{GWT}"
        self.edit_spec(root, marker, marker.replace("- **When** it runs\n", ""))
        spec_before = (root / spec_rel(SPEC)).read_bytes()
        state_before = state_file(root, SPEC).read_bytes()
        code, out, err = self.amend(root, REASON)
        self.assertEqual(code, 1, f"exit {code}; {out}{err}")
        self.assertIn("gwt_missing", flat(out + err))
        self.assertEqual((root / spec_rel(SPEC)).read_bytes(), spec_before)
        self.assertEqual(state_file(root, SPEC).read_bytes(), state_before)

    def test_SPEC_AMEND_AC01_reason_secrets_masked_in_history(self) -> None:
        # SPEC-AMEND-AC01: the reason goes into the committed spec.md with secrets masked.
        root = self.late_project("implementing")
        marker = f"### {AC1}: Behaviour 1\n\n{GWT}"
        self.edit_spec(root, marker, marker.replace("**Then** it works", "**Then** it warns"))
        secret = "hunter2" * 2
        code, out, err = self.amend(root, f"rotated api_key={secret} for the fix")
        self.assertEqual(code, 0, f"exit {code}; {out}{err}")
        self.assertNotIn(secret, self.spec_text(root))
        self.assertIn("***", self.history_lines(root)[-1])

    def test_SPEC_AMEND_AC01_history_line_keeps_crlf(self) -> None:
        # SPEC-AMEND-AC01: one History line is added; every other line keeps its end.
        for history in (True, False):
            with self.subTest(history=history):
                root = self.late_project("done")
                self.add_ac3(root)
                path = root / spec_rel(SPEC)
                text = self.spec_text(root)
                if not history:
                    text = text.split("## History", 1)[0]
                before = text.replace("\n", "\r\n").encode("utf-8")
                path.write_bytes(before)
                code, _out, err = self.amend(root, REASON)
                self.assertEqual(code, 0, err)
                after = path.read_bytes()
                self.assertIn(REASON.encode(), after)
                self.assertNotIn(b"\n", after.replace(b"\r\n", b""))
                kept = [line for line in after.splitlines() if REASON.encode() not in line]
                if history:
                    self.assertEqual(kept, before.splitlines())

    def test_SPEC_AMEND_AC01_failed_history_write_names_the_line(self) -> None:
        # SPEC-AMEND-AC01: the state has moved, so a spec.md that cannot be
        # written gives an error with the exact History line to add by hand.
        root = self.late_project("done")
        self.add_ac3(root)
        before = self.spec_text(root)
        full = OSError(28, "No space left on device")
        with mock.patch("specone.amend.write_text_atomic", side_effect=full):
            code, out, err = self.amend(root, REASON)
        self.assertEqual(code, 1, out)
        self.assertNotIn("internal error", err)
        self.assertRegex(err, rf"- \d{{4}}-\d\d-\d\d: {AC3} amended: {REASON}")
        self.assertIn(spec_rel(SPEC), err)
        self.assertIn("spec_review", err)
        self.assertEqual(self.spec_text(root), before)
        self.assertEqual(read_state(root, SPEC)["state"], "spec_review")


class AmendAC02Test(AmendCase):
    """SPEC-AMEND-AC02: after approval the build resumes."""

    def test_SPEC_AMEND_AC02_next_after_reapproval_and_new_red_green(self) -> None:
        root = self.late_project("implementing")
        marker = f"### {AC1}: Behaviour 1\n\n{GWT}"
        self.edit_spec(root, marker, marker.replace("**Then** it works", "**Then** it warns"))
        code, out, err = self.amend(root, REASON)
        self.assertEqual(code, 0, f"specone amend failed: exit {code}; {out}{err}")
        code, payload = self.approve(root, by="bob")
        self.assertEqual(code, 0, payload)
        code, payload = self.cli(root, "next", SPEC)
        self.assertEqual(code, 0, payload)
        self.assertEqual(payload["command"], f"/specone:spec {SPEC}")
        for to in ("planned", "implementing"):
            code, payload = self.cli(root, "state", "set", SPEC, to)
            self.assertEqual(code, 0, payload)
        # The old red and green runs do not count: leaving implementing is refused.
        code, payload = self.cli(root, "state", "set", SPEC, "reviewing")
        self.assertEqual(code, 1, payload)
        self.assertIn("red_green_missing", self.codes(payload["refusals"]))
        # A new red run and a later green run let it leave.
        data = read_state(root, SPEC)
        data["runs"] = data["runs"] + green_runs(len(data["history"]))
        write_state(root, SPEC, **{k: v for k, v in data.items() if k != "id"})
        code, payload = self.cli(root, "state", "set", SPEC, "reviewing")
        self.assertEqual(code, 0, payload)

    def test_SPEC_AMEND_AC02_skills_run_amend_and_never_show_it(self) -> None:
        # SPEC-AMEND-AC02: the spec and fix skills run `specone amend`, never shown to the user.
        for rel in ("spec/reopen.md", "fix/SKILL.md"):
            with self.subTest(skill=rel):
                text = flat((SKILLS / rel).read_text(encoding="utf-8"))
                self.assertTrue("specone amend" in text, f"{rel} does not run `specone amend`")
                sentences = [s for s in re.split(r"(?<=[.;])\s", text) if "specone amend" in s]
                hidden = [
                    s
                    for s in sentences
                    if "never" in s.lower() and "show" in s.lower() and "user" in s.lower()
                ]
                self.assertTrue(
                    hidden, f"{rel} does not say to never show `specone amend` to the user"
                )
