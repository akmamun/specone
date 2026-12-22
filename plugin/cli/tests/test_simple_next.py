"""Tests for SIMPLE-NEXT-AC01: `specone next` text prints one command line."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from specone.context import next_text
from tests.flow_support import json_out
from tests.support import make_project, run_cli
from tests.test_human_next_step import payload


class SimpleNextTextTest(unittest.TestCase):
    def test_SIMPLE_NEXT_AC01_human_step_prints_you_run(self) -> None:
        # COMMAND-CONSISTENCY-AC03: `re-approve` is human-only only for a done spec,
        # whose command is the CLI line; an active spec's re-approve runs the spec skill.
        done = payload("re-approve") | {"command": "specone approve X --by <name>"}
        self.assertEqual(
            next_text(done).splitlines(),
            ["re-approve: the reason", "  you run: specone approve X --by <name>"],
        )
        self.assertEqual(
            next_text(payload("re-approve")).splitlines()[1:], ["  run: /specone:spec X"]
        )
        for action in ("approve", "developer review"):
            lines = next_text(payload(action)).splitlines()
            self.assertEqual(
                lines,
                [f"{action}: the reason", "  you run: specone approve X --by <name>"],
                action,
            )

    def test_SIMPLE_NEXT_AC01_command_set_prints_one_run_line(self) -> None:
        lines = next_text(payload("build")).splitlines()
        self.assertEqual(lines, ["build: the reason", "  run: /specone:spec X"])

    def test_SIMPLE_NEXT_AC01_command_null_prints_cli_command(self) -> None:
        data = payload("build") | {"command": None}
        lines = next_text(data).splitlines()
        self.assertEqual(lines, ["build: the reason", "  run: specone approve X --by <name>"])

    def test_SIMPLE_NEXT_AC01_both_null_prints_only_reason(self) -> None:
        data = payload("build") | {"command": None, "cli_command": None}
        self.assertEqual(next_text(data), "build: the reason")

    def test_SIMPLE_NEXT_AC01_end_to_end_text_and_json(self) -> None:
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        root = make_project(tmp, {})
        code, out, _err = run_cli(["next", "--root", str(root)])
        self.assertEqual(code, 0, out)
        self.assertNotIn("  cli:", out, "cli line printed")
        self.assertNotIn("other tools", out, "other-tools note printed")
        self.assertIn("  run: /specone:spec <idea>", out.splitlines(), "no run line")
        code, data = json_out(["next", "--root", str(root)])
        self.assertEqual(code, 0, data)
        self.assertEqual(data["command"], "/specone:spec <idea>")
        self.assertTrue(str(data["cli_command"]).startswith("specone new"), "cli_command")


if __name__ == "__main__":
    unittest.main()
