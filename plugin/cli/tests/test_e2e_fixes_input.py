"""Tests for refusals of input that cannot be right (spec: E2E-FIXES, AC07).

`specone testrun --phase red|green` runs only in `implementing`; `--phase
verify` runs in any state. `specone new --app` refuses an app that
`[[apps]]` does not list, as `specone adopt --app` does.
"""

from __future__ import annotations

from pathlib import Path

from tests.flow_support import read_state, write_state
from tests.support import make_project
from tests.test_workflow import SPEC, WorkflowCase, path_to, py_cmd

CONFIG = (
    '[[apps]]\nname = "web"\npath = "."\ntest = "python -m unittest"\n'
    '[[apps]]\nname = "api"\npath = "."\ntest = "python -m unittest"\n'
)


class TestrunStateAC07Test(WorkflowCase):
    """E2E-FIXES-AC07: red and green runs count only in implementing."""

    def marker_cmd(self) -> tuple[Path, str]:
        """Returns a marker file and a command that creates it."""
        marker = self.tmp() / "ran.txt"
        return marker, py_cmd(f"open(r'{marker}', 'w').close()")

    def test_E2E_FIXES_AC07_red_green_outside_implementing_refused(self) -> None:
        # E2E-FIXES-AC07: exit 1 before running anything, records nothing, names the move.
        for phase, state in (("red", "approved"), ("green", "reviewing"), ("red", "planned")):
            with self.subTest(phase=phase, state=state):
                root = self.project()
                write_state(root, SPEC, state=state, history=path_to(state))
                before = read_state(root, SPEC)
                marker, command = self.marker_cmd()
                code, payload = self.cli(root, "testrun", SPEC, "--phase", phase, "--cmd", command)
                self.assertEqual(code, 1, payload)
                self.assertFalse(marker.exists(), "the test command ran")
                self.assertEqual(read_state(root, SPEC), before, "the state changed")
                message = " ".join(str(payload.get("error", "")).split())
                self.assertIn("red and green runs count only in implementing", message, payload)
                self.assertIn(f"the spec is in {state}", message, payload)

    def test_E2E_FIXES_AC07_verify_runs_in_any_state(self) -> None:
        # E2E-FIXES-AC07: `--phase verify` runs outside implementing as today.
        root = self.project()
        write_state(root, SPEC, state="approved", history=path_to("approved"))
        marker, command = self.marker_cmd()
        code, payload = self.cli(root, "testrun", SPEC, "--phase", "verify", "--cmd", command)
        self.assertEqual(code, 0, payload)
        self.assertTrue(marker.exists())

    def test_E2E_FIXES_AC07_red_in_implementing_still_runs(self) -> None:
        # E2E-FIXES-AC07: the refusal is only for states other than implementing.
        root = self.project()
        write_state(root, SPEC, state="implementing", history=path_to("implementing"))
        marker, _ = self.marker_cmd()
        command = py_cmd(f"import sys; open(r'{marker}', 'w').close(); sys.exit(1)")
        code, payload = self.cli(root, "testrun", SPEC, "--phase", "red", "--cmd", command)
        self.assertEqual(code, 0, payload)
        self.assertTrue(marker.exists())


class NewAppAC07Test(WorkflowCase):
    """E2E-FIXES-AC07: `specone new --app` refuses an unknown app."""

    def assert_nothing_written(self, root: Path, before: set[Path]) -> None:
        """Checks that no file was added under the project."""
        after = {p for p in root.rglob("*") if p.is_file()}
        self.assertEqual(after - before, set())

    def test_E2E_FIXES_AC07_new_unknown_app_lists_known_apps(self) -> None:
        # E2E-FIXES-AC07: exit 1, no file, the known app names listed.
        root = make_project(self.tmp(), {".specone/config.toml": CONFIG})
        before = {p for p in root.rglob("*") if p.is_file()}
        code, payload = self.cli(root, "new", "LOGIN", "--title", "Sign in", "--app", "mobile")
        self.assertEqual(code, 1, payload)
        self.assert_nothing_written(root, before)
        self.assertFalse((root / "specs/features/login").exists())
        message = str(payload.get("error", ""))
        self.assertIn("mobile", message, payload)
        self.assertIn("web", message, payload)
        self.assertIn("api", message, payload)

    def test_E2E_FIXES_AC07_new_app_without_apps_is_refused(self) -> None:
        # E2E-FIXES-AC07: with no [[apps]] every --app value is refused; says there are none.
        root = make_project(self.tmp(), {".specone/config.toml": ""})
        before = {p for p in root.rglob("*") if p.is_file()}
        code, payload = self.cli(root, "new", "LOGIN", "--title", "Sign in", "--app", "web")
        self.assertEqual(code, 1, payload)
        self.assert_nothing_written(root, before)
        self.assertIn("none", str(payload.get("error", "")).lower(), payload)
