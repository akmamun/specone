"""Tests for approving several specs in one command (spec: CLI-APPROVE, AC06).

`specone approve A B C` approves or refuses each ID on its own, by the rules
of the single-ID form, in the order given (design task 4.1). Fixture specs
`ALPHA`, `BETA` and `GAMMA` are built like `DEMO` in `test_approve.py`.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import Any

from tests.flow_support import (
    ac_ids,
    design_md,
    json_out,
    read_state,
    spec_md,
    spec_rel,
    state_file,
    write_state,
)
from tests.support import make_project, run_cli
from tests.test_approve import path_to
from tests.test_human_only import bash, denied

IDS = ("ALPHA", "BETA", "GAMMA")


class ApproveManyCase(unittest.TestCase):
    """Base class: a temporary project with three specs in `spec_review`."""

    def project(self) -> Path:
        """Writes the three specs, each in `spec_review` with a full-lane history.

        Returns:
            The resolved project root.
        """
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        files: dict[str, str | bytes] = {}
        for spec_id in IDS:
            files[spec_rel(spec_id)] = spec_md(spec_id)
            files[spec_rel(spec_id, "design.md")] = design_md(spec_id, ac_ids(spec_id, 2))
        root = make_project(tmp, files)
        for spec_id in IDS:
            write_state(root, spec_id, state="spec_review", history=path_to("spec_review"))
        return root

    def states(self, root: Path) -> dict[str, str]:
        """Returns the state of each fixture spec."""
        return {spec_id: read_state(root, spec_id)["state"] for spec_id in IDS}

    def lines(self, out: str) -> list[str]:
        """Returns the non-empty, stripped lines of a text output."""
        return [line.strip() for line in out.splitlines() if line.strip()]

    def id_lines(self, out: str, spec_id: str) -> list[str]:
        """Returns the output lines that start with `<ID>: `."""
        return [line for line in self.lines(out) if line.startswith(f"{spec_id}: ")]


class ApproveManyAC06Test(ApproveManyCase):
    """CLI-APPROVE-AC06: several spec IDs in one command."""

    def test_CLI_APPROVE_AC06_two_ids_approved_one_line_each(self) -> None:
        # CLI-APPROVE-AC06: every ID approved -> one line per ID, in order, exit 0.
        root = self.project()
        code, out, err = run_cli(["approve", "ALPHA", "BETA", "--by", "anna", "--root", str(root)])
        self.assertEqual(code, 0, out + err)
        self.assertEqual(self.id_lines(out, "ALPHA"), ["ALPHA: approved by anna"], out)
        self.assertEqual(self.id_lines(out, "BETA"), ["BETA: approved by anna"], out)
        lines = self.lines(out)
        self.assertLess(
            lines.index("ALPHA: approved by anna"), lines.index("BETA: approved by anna")
        )
        states = self.states(root)
        self.assertEqual((states["ALPHA"], states["BETA"]), ("approved", "approved"))
        self.assertEqual(states["GAMMA"], "spec_review")
        self.assertEqual(read_state(root, "BETA")["approval"]["by"], "anna")

    def test_CLI_APPROVE_AC06_one_refused_other_still_approved(self) -> None:
        # CLI-APPROVE-AC06: a refused ID (here in draft) never stops the others; exit 1.
        root = self.project()
        write_state(root, "ALPHA", state="draft", history=path_to("draft"))
        code, out, err = run_cli(["approve", "ALPHA", "BETA", "--by", "anna", "--root", str(root)])
        self.assertEqual(code, 1, out + err)
        alpha = self.id_lines(out, "ALPHA")
        self.assertEqual(len(alpha), 1, out)
        self.assertTrue(alpha[0].startswith("ALPHA: refused"), out)
        self.assertIn("not_in_spec_review", out)
        self.assertEqual(self.id_lines(out, "BETA"), ["BETA: approved by anna"], out)
        states = self.states(root)
        self.assertEqual((states["ALPHA"], states["BETA"]), ("draft", "approved"))

    def test_CLI_APPROVE_AC06_unknown_id_refused_others_go_on(self) -> None:
        # CLI-APPROVE-AC06: an unknown ID is refused like any other; the rest go on.
        root = self.project()
        code, payload = json_out(
            ["approve", "ALPHA", "NOPE", "GAMMA", "--by", "anna", "--root", str(root)]
        )
        self.assertEqual(code, 1, payload)
        results = payload.get("results")
        self.assertIsInstance(results, list, payload)
        assert isinstance(results, list)
        self.assertEqual([r.get("id") for r in results], ["ALPHA", "NOPE", "GAMMA"], payload)
        self.assertEqual([r.get("approved") for r in results], [True, False, True], payload)
        states = self.states(root)
        self.assertEqual((states["ALPHA"], states["GAMMA"]), ("approved", "approved"))

    def test_CLI_APPROVE_AC06_refusal_codes_name_the_cause(self) -> None:
        # CLI-APPROVE-AC06: `unknown_spec` only for a missing spec; a broken state
        # file gets `state_unreadable`; the other IDs are still approved.
        root = self.project()
        state_file(root, "BETA").write_text("{not json", encoding="utf-8")
        code, payload = json_out(
            ["approve", "ALPHA", "BETA", "NOPE", "--by", "anna", "--root", str(root)]
        )
        self.assertEqual(code, 1, payload)
        results: Any = payload["results"]
        codes = {r["id"]: [x["code"] for x in r["refusals"]] for r in results}
        self.assertEqual(codes["ALPHA"], [], payload)
        self.assertEqual(codes["BETA"], ["state_unreadable"], payload)
        self.assertEqual(codes["NOPE"], ["unknown_spec"], payload)

    def test_CLI_APPROVE_AC06_json_results_in_order(self) -> None:
        # CLI-APPROVE-AC06: `--json` prints one object with `results`, the single-ID
        # result of each ID, in the order given.
        root = self.project()
        write_state(root, "GAMMA", state="draft", history=path_to("draft"))
        code, payload = json_out(["approve", "GAMMA", "ALPHA", "--by", "anna", "--root", str(root)])
        self.assertEqual(code, 1, payload)
        results: Any = payload.get("results")
        self.assertIsInstance(results, list, payload)
        self.assertEqual([r["id"] for r in results], ["GAMMA", "ALPHA"], payload)
        gamma, alpha = results
        self.assertFalse(gamma["approved"], gamma)
        self.assertIn("not_in_spec_review", [r["code"] for r in gamma["refusals"]])
        self.assertEqual(gamma["state"], "draft")
        self.assertTrue(alpha["approved"], alpha)
        self.assertEqual(alpha["refusals"], [])
        self.assertEqual(alpha["state"], "approved")
        self.assertEqual(alpha["approval"]["by"], "anna")

    def test_CLI_APPROVE_AC06_usage_errors_approve_nothing(self) -> None:
        # CLI-APPROVE-AC06: a repeated ID, an empty `--by`, or `--pr` with more than
        # one ID is a usage error (exit 2) before anything is approved.
        cases = {
            "repeated id": ["approve", "ALPHA", "BETA", "ALPHA", "--by", "anna"],
            "empty by": ["approve", "ALPHA", "BETA", "--by", ""],
            "blank by": ["approve", "ALPHA", "BETA", "--by", "   "],
            "pr with two ids": ["approve", "ALPHA", "BETA", "--pr", "7"],
        }
        for name, argv in cases.items():
            with self.subTest(case=name):
                root = self.project()
                code, out, err = run_cli([*argv, "--root", str(root)])
                self.assertEqual(code, 2, f"{name}: {out}{err}")
                self.assertEqual(set(self.states(root).values()), {"spec_review"}, name)

    def test_CLI_APPROVE_AC06_guard_blocks_several_ids(self) -> None:
        # CLI-APPROVE-AC06 with HUMAN-ONLY: the hook refuses the several-ID form from
        # an agent exactly like the single-ID form.
        for command in (
            "specone approve ALPHA BETA --by me",
            "specone approve ALPHA BETA GAMMA",
            ".specone/bin/specone approve ALPHA BETA --by me --json",
        ):
            with self.subTest(command=command):
                refused, reason = denied(bash(command))
                self.assertTrue(refused, command)
                self.assertIn("owner", reason)
                self.assertIn("`approve`", reason)


if __name__ == "__main__":
    unittest.main()
