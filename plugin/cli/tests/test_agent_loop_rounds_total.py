"""Tests for AGENT-LOOP-AC06 (second And): per-stay `verify_rounds_total`.

`metrics record` counts the stays in `verifying` that hold a failed or
timed-out `verify` run (not a `proven_by` copy) or that ended with a move to
`implementing` noted `verify failed:`, once per stay, over the whole history.
The docs describe the same rule. AC IDs of fixture specs are built from parts
(`flow_support.ac_ids`) so that tracing this repository does not count them.
"""

from __future__ import annotations

import json
import re
import tempfile
import unittest
from pathlib import Path
from typing import Any

from tests.flow_support import spec_md, spec_rel, write_state
from tests.support import make_project, run_cli

CLI_DIR = Path(__file__).resolve().parents[1]
REPO = CLI_DIR.parents[1]
SPEC = "DEMO"


def at(clock: str) -> str:
    """Returns a time stamp on 2026-12-01 at `clock` (HH:MM) UTC."""
    return f"2026-12-01T{clock}:00Z"


def move(frm: str | None, to: str, clock: str, note: str = "") -> dict[str, Any]:
    """Builds one history entry.

    Args:
        frm: The state before (None for the first entry).
        to: The state after.
        clock: The time (HH:MM).
        note: The move note.

    Returns:
        A history entry as in the state file contract.
    """
    return {
        "from": frm,
        "to": to,
        "at": at(clock),
        "by": "specone",
        "note": note,
        "rework": frm == "verifying" and to == "implementing",
        "forced": False,
    }


def verify_run(
    move_index: int, exit_code: int | None = 1, *, timed_out: bool = False, **extra: Any
) -> dict[str, Any]:
    """Builds one `verify` run record.

    Args:
        move_index: `len(history)` when the run was recorded.
        exit_code: The exit code (None for a timed-out run).
        timed_out: Whether the run timed out.
        **extra: More fields, such as `proven_by`.

    Returns:
        A run dict as in the state file contract.
    """
    return {
        "phase": "verify",
        "command": "python -m unittest",
        "cwd": ".",
        "exit_code": exit_code,
        "timed_out": timed_out,
        "matched": True,
        "commit": None,
        "dirty": None,
        "duration_s": 0.5,
        "started_at": at("10:00"),
        "output_tail": "",
        "move_index": move_index,
        **extra,
    }


def record(root: Path) -> dict[str, Any]:
    """Runs `specone metrics record DEMO --json` and returns the stored summary."""
    code, out, err = run_cli(["metrics", "record", SPEC, "--root", str(root), "--json"])
    assert code == 0, out + err
    doc = json.loads((root / spec_rel(SPEC, "metrics.json")).read_text(encoding="utf-8"))
    summary: dict[str, Any] = doc["summary"]
    return summary


def project(tmp: str, history: list[dict[str, Any]], runs: list[dict[str, Any]]) -> Path:
    """Writes a project with spec DEMO, its history and runs, and a verify question."""
    question = {"kind": "question", "value": "keep fixing?", "step": "verify", "at": at("10:25")}
    metrics = {
        "schema": "specone.metrics/1",
        "schema_version": 1,
        "id": SPEC,
        "entries": [question],
        "summary": None,
    }
    root = make_project(
        Path(tmp),
        {
            spec_rel(SPEC): spec_md(SPEC, acs=1),
            spec_rel(SPEC, "metrics.json"): json.dumps(metrics, indent=2) + "\n",
        },
    )
    write_state(root, SPEC, state="verifying", history=history, runs=runs)
    return root


# Indexes are history positions; a run in a stay has move_index between
# (entering index + 1) and the index of the move that ends the stay.
HISTORY = [
    move(None, "draft", "10:00"),  # 0
    move("draft", "spec_review", "10:01"),  # 1
    move("spec_review", "approved", "10:02"),  # 2
    move("approved", "implementing", "10:03"),  # 3
    move("implementing", "verifying", "10:04"),  # 4  stay A: two failed runs
    move("verifying", "implementing", "10:05", "verify failed: test"),  # 5
    move("implementing", "verifying", "10:06"),  # 6  stay B: failed run, spec sync end
    move("verifying", "implementing", "10:07", "spec sync: AC01"),  # 7
    move("implementing", "verifying", "10:08"),  # 8  stay C: proven_by failure only
    move("verifying", "implementing", "10:09", "spec sync: AC01"),  # 9
    move("implementing", "verifying", "10:10"),  # 10 stay D: no run, review fix end
    move("verifying", "implementing", "10:11", "review fix"),  # 11
    move("implementing", "spec_review", "10:20"),  # 12
    move("spec_review", "approved", "10:21"),  # 13 re-approval
    move("approved", "implementing", "10:22"),  # 14
    move("implementing", "verifying", "10:30"),  # 15 stay E: open, timed-out run
]
RUNS = [
    verify_run(5),
    verify_run(5, 2),
    verify_run(7),
    verify_run(9, proven_by="OTHER"),
    verify_run(16, None, timed_out=True),
]


class AgentLoopAC06RoundsTotalTest(unittest.TestCase):
    """AGENT-LOOP-AC06: `verify_rounds_total` per stay over the whole history."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)

    def test_AGENT_LOOP_AC06_rounds_total_per_stay_whole_history(self) -> None:
        # AGENT-LOOP-AC06: stays A (two failed runs, verify failed:), B (failed
        # run, spec sync end) before the re-approval and the verify question,
        # and E (open, timed-out run) after count once each: 3. C (only a
        # proven_by failure) and D (no run, review fix end) count 0.
        root = project(self._tmp.name, HISTORY, RUNS)
        self.assertEqual(record(root).get("verify_rounds_total"), 3)

    def test_AGENT_LOOP_AC06_rounds_total_failed_run_any_end_counts_once(self) -> None:
        # AGENT-LOOP-AC06: a stay ended by `verify failed:` with no run counts
        # once; a stay with two failed runs ended by a review fix also once.
        history = [
            *HISTORY[:5],
            move("verifying", "implementing", "10:05", "verify failed: lint"),
            move("implementing", "verifying", "10:06"),
            move("verifying", "implementing", "10:07", "review fix"),
        ]
        root = project(self._tmp.name, history, [verify_run(7), verify_run(7)])
        self.assertEqual(record(root).get("verify_rounds_total"), 2)


def norm(text: str) -> str:
    """Lowercases and collapses whitespace, backticks and quotes."""
    return re.sub(r"\s+", " ", re.sub(r"[`*\"']", "", text)).lower()


def says_per_stay(text: str) -> list[str]:
    """Returns the parts of the per-stay rule that `text` does not state."""
    t = norm(text)
    missing = []
    if not re.search(r"\bstays?\b", t):
        missing.append("stay in verifying")
    if not re.search(r"timed[- _]?out", t):
        missing.append("timed-out run")
    if "once" not in t:
        missing.append("counts once per stay")
    if "proven_by" not in t:
        missing.append("proven_by copies excluded")
    return missing


class AgentLoopAC06DocsTest(unittest.TestCase):
    """AGENT-LOOP-AC06: the docs describe the per-stay rule."""

    def row(self, schema: str) -> str:
        """Returns the docs/cli-json.md table row of a schema name."""
        text = (REPO / "docs" / "cli-json.md").read_text(encoding="utf-8")
        rows = [line for line in text.splitlines() if line.startswith(f"| `{schema}` |")]
        self.assertEqual(len(rows), 1, schema)
        return rows[0]

    def test_AGENT_LOOP_AC06_cli_json_state_row_per_stay(self) -> None:
        # AGENT-LOOP-AC06: the state row describes verify_rounds per stay.
        self.assertEqual(says_per_stay(self.row("specone.state/1")), [])

    def test_AGENT_LOOP_AC06_cli_json_metrics_row_whole_history(self) -> None:
        # AGENT-LOOP-AC06: verify_rounds_total uses the per-stay rule over the
        # whole history.
        t = norm(self.row("specone.metrics/1"))
        self.assertRegex(t, r"verify_rounds_total[^|]*\bstays?\b")
        self.assertRegex(t, r"whole history|all of the history|entire history")

    def test_AGENT_LOOP_AC06_state_schema_per_stay(self) -> None:
        # AGENT-LOOP-AC06: the state schema's verify_rounds describes the rule.
        schema = json.loads(
            (REPO / "docs" / "schemas" / "state-1.schema.json").read_text(encoding="utf-8")
        )
        field = schema["properties"]["verify_rounds"]
        text = " ".join([str(field.get("description", "")), str(schema.get("description", ""))])
        self.assertEqual(says_per_stay(text), [])

    def test_AGENT_LOOP_AC06_failures_step2_per_stay(self) -> None:
        # AGENT-LOOP-AC06: step 2 of verify failures.md (plugin and template).
        for path in (
            REPO / "plugin" / "skills" / "verify" / "failures.md",
            CLI_DIR / "src" / "specone" / "templates" / "skills" / "specone-verify" / "failures.md",
        ):
            with self.subTest(path=path.name, copy=path.parts[-3]):
                text = path.read_text(encoding="utf-8")
                match = re.search(r"2\. \*\*Round count\.\*\*(.*?)\n3\. \*\*", text, re.S)
                self.assertIsNotNone(match, "step 2 Round count not found")
                assert match is not None
                self.assertEqual(says_per_stay(match.group(1)), [])


if __name__ == "__main__":
    unittest.main()
