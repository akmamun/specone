"""Tests for the `spec_test_same_as_app` validate warning (spec: AGENT-LOOP).

A spec whose front matter `test` equals its app's `test`, while the app sets
`check` (which already runs that test), gets a warning from `specone
validate` while the spec is in `draft`, `spec_review` or `approved`; never an
error, and none in later states.
"""

from __future__ import annotations

import json
import re
import tempfile
import unittest
from pathlib import Path
from typing import Any

from tests.flow_support import write_state
from tests.support import make_project, run_cli
from tests.test_validate import issues_of, spec_file, spec_text

CODE = "spec_test_same_as_app"
SPEC = "ALPHA"
APP_TEST = "python -m unittest"
APP = f'[[apps]]\nname = "app"\npath = "."\ntest = "{APP_TEST}"\n'
DOCS = Path(__file__).resolve().parents[3] / "docs"


class SpecTestSameAsAppTest(unittest.TestCase):
    """AGENT-LOOP-AC05: validate warns about a spec test that check already runs."""

    def run_case(
        self, *, state: str, spec_test: str = APP_TEST, check: bool = True
    ) -> list[dict[str, Any]]:
        """Writes one spec in a state, runs `specone validate --json`, returns its issues.

        Args:
            state: The workflow state (also the front matter status).
            spec_test: The spec's front matter `test`.
            check: Whether the app sets `check`.

        Returns:
            The `spec_test_same_as_app` issues.
        """
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        config = APP + ('check = "make check"\n' if check else "")
        extra = f'app: app\ntests: ["tests/"]\ntest: "{spec_test}"\n'
        root = make_project(
            tmp,
            {
                ".specone/config.toml": config,
                spec_file(SPEC.lower()): spec_text(SPEC, status=state, extra_front=extra),
            },
        )
        write_state(root, SPEC, state=state)
        _code, out, err = run_cli(["validate", "--root", str(root), "--json"])
        try:
            payload = json.loads(out)
        except ValueError:
            self.fail(f"validate stdout is not JSON; stderr: {err!r}")
        return issues_of(payload, CODE)

    def test_AGENT_LOOP_AC05_warning_in_early_states_never_error(self) -> None:
        """AGENT-LOOP-AC05: draft, spec_review and approved get one warning."""
        for state in ("draft", "spec_review", "approved"):
            with self.subTest(state=state):
                found = self.run_case(state=state, spec_test=f"  {APP_TEST} ")
                self.assertEqual(len(found), 1, f"no {CODE} warning in {state}")
                self.assertEqual(found[0]["severity"], "warning", found[0])

    def test_AGENT_LOOP_AC05_no_warning_late_state_no_check_or_other_test(self) -> None:
        """AGENT-LOOP-AC05: none in implementing/done, without check, or for another test."""
        cases = (
            ("implementing", {"state": "implementing"}),
            ("done", {"state": "done"}),
            ("no check", {"state": "draft", "check": False}),
            ("other test", {"state": "draft", "spec_test": "python -m unittest tests.test_a"}),
        )
        for label, kwargs in cases:
            with self.subTest(case=label):
                self.assertEqual(self.run_case(**kwargs), [], label)

    def test_AGENT_LOOP_AC05_cli_json_validate_row_names_code(self) -> None:
        """AGENT-LOOP-AC05: the specone.validate/1 row of docs/cli-json.md names the code."""
        text = (DOCS / "cli-json.md").read_text(encoding="utf-8")
        rows = [line for line in text.splitlines() if re.match(r"\|\s*`specone\.validate/1`", line)]
        self.assertTrue(rows, "no specone.validate/1 row in docs/cli-json.md")
        self.assertIn(CODE, rows[0], "validate row does not name spec_test_same_as_app")


if __name__ == "__main__":
    unittest.main()
