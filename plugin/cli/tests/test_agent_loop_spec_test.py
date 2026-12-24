"""Tests for verifying once when `check` already runs the spec's test (spec: AGENT-LOOP).

AGENT-LOOP-AC05 (Then and first And): `specone context <ID> --json` gives
`app.spec_test_in_check: true` when the app sets `check` and the spec's front
matter `test` equals the app's `test` after trimming spaces, false otherwise;
the done gate then needs no verify run of that `test`, while a differing spec
`test` is still needed (VERIFY-CHECK-AC02, AC03). The verify skill's step 1
names `spec_test_in_check`.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from tests.flow_support import read_state, spec_md
from tests.test_skill_verify import SKILL
from tests.test_workflow import (
    AC1,
    AC2,
    CHECK_CONFIG,
    SPEC,
    GuardHelpers,
    state_file,
    verify_run,
    with_test,
)

APP_TEST = "python -m unittest"  # the app `test` in CHECK_CONFIG
NO_CHECK_CONFIG = '[[apps]]\nname = "app"\npath = "."\ntest = "python -m unittest"\n'


class AgentLoopSpecTestInCheckTest(GuardHelpers):
    """AGENT-LOOP-AC05: the spec's `test` is not run twice when `check` runs it."""

    def demo(self, *, test: str | None, config: str = CHECK_CONFIG) -> Path:
        """Writes DEMO with every AC tested.

        Args:
            test: The spec's front matter `test`; none when None.
            config: The `.specone/config.toml` text.

        Returns:
            The project root.
        """
        spec = spec_md(SPEC) if test is None else with_test(spec_md(SPEC), test)
        return self.project(
            spec=spec, config=config, extra={"tests/test_demo.py": f"# covers {AC1} and {AC2}\n"}
        )

    def set_runs(self, root: Path, runs: list[dict[str, Any]]) -> None:
        """Replaces DEMO's recorded runs.

        Args:
            root: The project root.
            runs: The new runs.
        """
        state = read_state(root, SPEC)
        state["runs"] = runs
        state_file(root, SPEC).write_text(json.dumps(state), encoding="utf-8")

    def in_check(self, root: Path) -> Any:
        """Returns `app.spec_test_in_check` from `specone context`.

        Args:
            root: The project root.

        Returns:
            The value, or a marker string when the key is missing.
        """
        code, payload = self.cli(root, "context", SPEC)
        self.assertEqual(code, 0, payload)
        return payload["app"].get("spec_test_in_check", "<missing>")

    def test_AGENT_LOOP_AC05_context_true_when_spec_test_equals_app_test(self) -> None:
        # AGENT-LOOP-AC05: app sets `check`, spec `test` equals app `test` after trimming.
        for test in (APP_TEST, f"  {APP_TEST}  "):
            with self.subTest(test=test):
                self.assertIs(self.in_check(self.demo(test=test)), True)

    def test_AGENT_LOOP_AC05_context_false_in_every_other_case(self) -> None:
        # AGENT-LOOP-AC05: false when the test differs, no check is set, or no spec test.
        cases = {
            "differs": self.demo(test="pytest -q"),
            "no check": self.demo(test=APP_TEST, config=NO_CHECK_CONFIG),
            "no spec test": self.demo(test=None),
        }
        for name, root in cases.items():
            with self.subTest(case=name):
                self.assertIs(self.in_check(root), False)

    def test_AGENT_LOOP_AC05_done_needs_no_verify_run_of_same_test(self) -> None:
        # AGENT-LOOP-AC05: a passing check verify run is enough; no verify run of
        # the spec `test` that equals the app `test` is needed.
        root = self.demo(test=f" {APP_TEST} ")
        self.ready_for_done(root)
        self.set_runs(root, [verify_run("make check")])
        code, payload = self.move(root, SPEC, "done")
        codes = self.codes(payload.get("refusals", []))
        self.assertNotIn("done_verify_missing", codes, payload)
        self.assertEqual(code, 0, payload)
        self.assertEqual(read_state(root, SPEC)["state"], "done")

    def test_AGENT_LOOP_AC05_differing_spec_test_still_needed(self) -> None:
        # AGENT-LOOP-AC05 (first And, as VERIFY-CHECK-AC03): a differing spec
        # `test` still needs its own verify run.
        root = self.demo(test="pytest -q")
        self.ready_for_done(root)
        self.set_runs(root, [verify_run("make check")])
        code, payload = self.move(root, SPEC, "done")
        self.assertEqual(code, 1, payload)
        self.assertIn("`pytest -q`", self.refusal(payload, "done_verify_missing")["message"])

    def test_AGENT_LOOP_AC05_verify_skill_step_one_reads_spec_test_in_check(self) -> None:
        # AGENT-LOOP-AC05: the verify skill runs only `check` and `validate` when
        # `spec_test_in_check` is true; its step 1 names the field.
        text = SKILL.read_text(encoding="utf-8")
        match = re.search(r"^1\. \*\*Commands\.\*\*(.*?)^2\. ", text, re.S | re.M)
        self.assertIsNotNone(match, "verify skill step 1 not found")
        assert match is not None
        self.assertIn("`spec_test_in_check`", " ".join(match.group(1).split()))
