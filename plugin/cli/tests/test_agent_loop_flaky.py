"""Tests for AGENT-LOOP-AC03: `flaky_runs` in `specone metrics summary`.

A flaky run is a failed `green` or `verify` run (not timed out) followed by
a passing `green` or `verify` run of the same command at the same commit and
`cwd`, both not dirty. Fixture spec IDs have no AC IDs of this repository's
specs in them.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

from tests.flow_support import spec_md, spec_rel, write_state
from tests.git_support import commit_all, git
from tests.support import make_project, run_cli
from tests.test_metrics_baseline import at, move

FLAKY_CMD = "python -m unittest tests.test_flaky"
STEADY_CMD = "python -m unittest tests.test_steady"
REDGREEN_CMD = "python -m unittest tests.test_redgreen"
PROVEN_CMD = "python -m unittest tests.test_proven"
COMMIT = "a" * 40

DONE = [
    move(None, "draft", at("10:00")),
    move("draft", "approved", at("10:01")),
    move("approved", "implementing", at("10:02")),
    move("implementing", "verifying", at("10:03")),
    move("verifying", "done", at("10:04")),
]
NOT_DONE = DONE[:3]


def a_run(phase: str, command: str, *, matched: bool, **fields: Any) -> dict[str, Any]:
    """Builds one run record at COMMIT in `.`, clean and not timed out."""
    failing = (phase == "red") == matched
    run: dict[str, Any] = {
        "phase": phase,
        "command": command,
        "cwd": ".",
        "exit_code": 1 if failing else 0,
        "timed_out": False,
        "matched": matched,
        "commit": COMMIT,
        "dirty": False,
        "duration_s": 0.1,
        "started_at": at("10:03"),
        "output_tail": "",
        "move_index": 3,
        "collection_error": False,
    }
    run.update(fields)
    return run


def runs_a() -> list[dict[str, Any]]:
    """Spec A: a flaky pair, a failed-then-failed pair, a proven_by copy after a failure."""
    return [
        a_run("green", FLAKY_CMD, matched=False),
        a_run("verify", FLAKY_CMD, matched=True),
        a_run("green", STEADY_CMD, matched=False),
        a_run("verify", STEADY_CMD, matched=False),
        a_run("verify", PROVEN_CMD, matched=False),
        a_run("verify", PROVEN_CMD, matched=True, proven_by="FLAKYB"),
    ]


def runs_b() -> list[dict[str, Any]]:
    """Spec B: the same flaky pair, and a red run then a passing green run."""
    return [
        a_run("verify", FLAKY_CMD, matched=False),
        a_run("green", FLAKY_CMD, matched=True),
        a_run("red", REDGREEN_CMD, matched=False),
        a_run("green", REDGREEN_CMD, matched=True),
    ]


class FlakyCase(unittest.TestCase):
    """Helpers: projects with two `done` specs holding runs."""

    def project(self) -> Path:
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        ids = ("FLAKYA", "FLAKYB")
        make_project(root, {spec_rel(i): spec_md(i, acs=1) for i in ids})
        return root

    def write_runs(self, root: Path) -> None:
        write_state(root, "FLAKYA", state="done", history=DONE, runs=runs_a())
        write_state(root, "FLAKYB", state="done", history=DONE, runs=runs_b())

    def summary(self, root: Path, *args: str) -> dict[str, Any]:
        _code, out, err = run_cli(["metrics", "summary", *args, "--root", str(root), "--json"])
        try:
            payload: dict[str, Any] = json.loads(out)
        except json.JSONDecodeError:
            self.fail(f"stdout is not JSON: {out}{err}")
        return payload

    def check_item(self, payload: dict[str, Any]) -> None:
        self.assertIn("flaky_runs", payload, "metrics summary has no flaky_runs")
        items = payload["flaky_runs"]
        self.assertIsInstance(items, list)
        self.assertEqual(len(items), 1, items)
        item = items[0]
        self.assertEqual(set(item), {"command", "commit", "specs", "failed", "passed"}, item)
        self.assertEqual(item["command"], FLAKY_CMD)
        self.assertEqual(item["commit"], COMMIT)
        self.assertEqual(sorted(item["specs"]), ["FLAKYA", "FLAKYB"])


class FlakyRunsAC03Test(FlakyCase):
    """AGENT-LOOP-AC03: flaky runs are listed in the metrics summary."""

    def test_AGENT_LOOP_AC03_summary_lists_one_flaky_command(self) -> None:
        # AGENT-LOOP-AC03: one failed-then-passing pair (in two specs) gives one
        # item; failed-then-failed, red-then-green and a proven_by copy give none.
        root = self.project()
        self.write_runs(root)
        self.check_item(self.summary(root))

    def test_AGENT_LOOP_AC03_text_names_flaky_command_count(self) -> None:
        # AGENT-LOOP-AC03: the text adds `flaky: <n> commands` when n is above 0.
        root = self.project()
        self.write_runs(root)
        _code, out, _err = run_cli(["metrics", "summary", "--root", str(root)])
        self.assertIn("flaky: 1 commands", " ".join(out.split()))

    def test_AGENT_LOOP_AC03_since_lists_flaky_runs(self) -> None:
        # AGENT-LOOP-AC03: `--since` summaries add flaky_runs too.
        root = self.project()
        write_state(root, "FLAKYA", state="implementing", history=NOT_DONE)
        write_state(root, "FLAKYB", state="implementing", history=NOT_DONE)
        git(root, "init", "-q", "-b", "main")
        commit_all(root, "at the ref")
        git(root, "tag", "v1")
        self.write_runs(root)
        self.check_item(self.summary(root, "--since", "v1"))

    def test_AGENT_LOOP_AC03_unreadable_spec_not_in_flaky_runs(self) -> None:
        # AGENT-LOOP-AC03: flaky_runs covers only the specs the summary
        # summarizes; a done spec whose metrics file is unreadable is listed in
        # `unreadable` and its flaky pair is not counted.
        root = self.project()
        write_state(root, "FLAKYA", state="done", history=DONE, runs=[])
        write_state(root, "FLAKYB", state="done", history=DONE, runs=runs_b())
        (root / spec_rel("FLAKYB", "metrics.json")).write_text("{not json", encoding="utf-8")
        payload = self.summary(root)
        self.assertIn("FLAKYB", [item["id"] for item in payload.get("unreadable", [])])
        self.assertIn("flaky_runs", payload, "metrics summary has no flaky_runs")
        self.assertEqual(payload["flaky_runs"], [], "unreadable spec counted in flaky_runs")

    def test_AGENT_LOOP_AC03_pair_across_specs_is_flaky(self) -> None:
        # AGENT-LOOP-AC03: flaky_runs pairs runs "over the specs it summarizes":
        # a failed verify run in one done spec followed (later started_at) by a
        # passing verify run in another done spec, same command, commit and cwd,
        # both clean, gives one item naming both specs.
        root = self.project()
        failed = a_run("verify", FLAKY_CMD, matched=False, started_at=at("10:03"))
        passed = a_run("verify", FLAKY_CMD, matched=True, started_at=at("10:04"))
        write_state(root, "FLAKYA", state="done", history=DONE, runs=[failed])
        write_state(root, "FLAKYB", state="done", history=DONE, runs=[passed])
        self.check_item(self.summary(root))

    def test_AGENT_LOOP_AC03_pass_before_fail_across_specs_not_flaky(self) -> None:
        # AGENT-LOOP-AC03: a passing run in one spec that comes before a failed
        # run in another spec, with no later pass, is not a flaky pair.
        root = self.project()
        passed = a_run("verify", FLAKY_CMD, matched=True, started_at=at("10:03"))
        failed = a_run("verify", FLAKY_CMD, matched=False, started_at=at("10:04"))
        write_state(root, "FLAKYA", state="done", history=DONE, runs=[passed])
        write_state(root, "FLAKYB", state="done", history=DONE, runs=[failed])
        payload = self.summary(root)
        self.assertIn("flaky_runs", payload, "metrics summary has no flaky_runs")
        self.assertEqual(payload["flaky_runs"], [], "pass-then-fail counted as flaky")


if __name__ == "__main__":
    unittest.main()
