"""Tests for per-stay `verify_rounds` (spec: AGENT-LOOP, AC06).

A run belongs to the stay it happened in through its `move_index`: the run
was recorded after `history[move_index - 1]`.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

from tests.flow_support import json_out, spec_md, spec_rel, write_state
from tests.support import make_project

SPEC = "DEMO"
FAILED = "verify failed: check"


def _move(
    frm: str | None, to: str, note: str = "", at: str = "2026-12-01T10:00:00Z"
) -> dict[str, Any]:
    return {
        "from": frm,
        "to": to,
        "at": at,
        "by": "t",
        "note": note,
        "rework": False,
        "forced": False,
    }


def _verify(
    move_index: int,
    *,
    exit_code: int | None = 1,
    timed_out: bool = False,
    at: str = "2026-12-01T10:00:00Z",
    **extra: Any,
) -> dict[str, Any]:
    run = {
        "phase": "verify",
        "command": "make check",
        "cwd": ".",
        "exit_code": exit_code,
        "timed_out": timed_out,
        "matched": exit_code == 0 and not timed_out,
        "commit": None,
        "dirty": None,
        "duration_s": 1.0,
        "started_at": at,
        "output_tail": "",
        "move_index": move_index,
    }
    run.update(extra)
    return run


# Moves up to the first entry into verifying (stay starts after index 6).
_PREFIX = [
    _move(None, "draft"),
    _move("draft", "spec_review"),
    _move("spec_review", "approved"),
    _move("approved", "planned"),
    _move("planned", "implementing"),
    _move("implementing", "reviewing"),
    _move("reviewing", "verifying"),
]
_BACK_TO_VERIFY = [_move("implementing", "reviewing"), _move("reviewing", "verifying")]


class AgentLoopVerifyRounds(unittest.TestCase):
    """AGENT-LOOP-AC06: every failed verify round counts, once per stay."""

    def rounds(
        self,
        history: list[dict[str, Any]],
        runs: list[dict[str, Any]],
        entries: list[dict[str, Any]] | None = None,
    ) -> int:
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        root = make_project(tmp, {spec_rel(SPEC): spec_md(SPEC)})
        state = str(history[-1]["to"])
        write_state(root, SPEC, state=state, history=history, runs=runs)
        if entries is not None:
            metrics = root / spec_rel(SPEC, "metrics.json")
            metrics.write_text(
                json.dumps({"schema_version": 1, "id": SPEC, "entries": entries}),
                encoding="utf-8",
            )
        code, payload = json_out(["state", "get", SPEC, "--root", str(root)])
        self.assertEqual(code, 0, payload)
        self.assertIn("verify_rounds", payload)
        return int(payload["verify_rounds"])

    def test_AGENT_LOOP_AC06_three_stays_count_two(self) -> None:
        # Stay 1: two failed verify runs, then a move back noted `verify failed:`.
        history = [*_PREFIX]
        runs = [_verify(len(history)), _verify(len(history), timed_out=True, exit_code=None)]
        history.append(_move("verifying", "implementing", FAILED))
        # Stay 2: a spec sync fix, no failed run.
        history += _BACK_TO_VERIFY
        history.append(_move("verifying", "implementing", "spec sync: fix AC02 wording"))
        # Stay 3: still open, one failed run.
        history += _BACK_TO_VERIFY
        runs.append(_verify(len(history)))
        self.assertEqual(history[-1]["to"], "verifying")
        self.assertEqual(self.rounds(history, runs), 2)

    def test_AGENT_LOOP_AC06_proven_by_copy_does_not_count(self) -> None:
        # Stay 1: only a failed `proven_by` copy, ended by a spec sync fix: 0.
        history = [*_PREFIX]
        runs = [_verify(len(history), proven_by="OTHER")]
        history.append(_move("verifying", "implementing", "spec sync: fix"))
        # Stay 2: a real failed run, ended by a review fix: 1.
        history += _BACK_TO_VERIFY
        runs.append(_verify(len(history)))
        history.append(_move("verifying", "implementing", "review fixes F1"))
        # Stay 3: open, only a failed `proven_by` copy: 0.
        history += _BACK_TO_VERIFY
        runs.append(_verify(len(history), proven_by="OTHER"))
        self.assertEqual(self.rounds(history, runs), 1)

    def test_AGENT_LOOP_AC06_blocked_stay_without_failed_run_counts_zero(self) -> None:
        # Stay 1: a timed-out verify run, then blocked: 1.
        history = [*_PREFIX]
        runs = [_verify(len(history), timed_out=True, exit_code=None)]
        history.append(_move("verifying", "blocked", "waiting on CI"))
        history.append(_move("blocked", "verifying"))
        # Stay 2: no failed run, then blocked: 0.
        runs.append(_verify(len(history), exit_code=0))
        history.append(_move("verifying", "blocked", "waiting on owner"))
        history.append(_move("blocked", "verifying"))
        # Stay 3: open, no failed run: 0.
        self.assertEqual(self.rounds(history, runs), 1)

    def test_AGENT_LOOP_AC06_approval_and_question_cut_offs_apply(self) -> None:
        early, mid, late = "2026-12-01T08:00:00Z", "2026-12-01T10:00:00Z", "2026-12-01T12:00:00Z"
        # A failed stay before the last move into approved never counts.
        history = [
            _move(None, "draft", at=early),
            _move("draft", "spec_review", at=early),
            _move("spec_review", "approved", at=early),
            _move("approved", "planned", at=early),
            _move("planned", "implementing", at=early),
            _move("implementing", "reviewing", at=early),
            _move("reviewing", "verifying", at=early),
        ]
        runs = [_verify(len(history), at=early)]
        history.append(_move("verifying", "implementing", FAILED, at=early))
        history.append(_move("implementing", "spec_review", "reopen", at=early))
        history.append(_move("spec_review", "approved", at=early))
        history += [
            _move("approved", "planned", at=early),
            _move("planned", "implementing", at=early),
            _move("implementing", "reviewing", at=early),
            _move("reviewing", "verifying", at=early),
        ]
        # After approval, before the verify question: a failed stay.
        runs.append(_verify(len(history), at=mid))
        history.append(_move("verifying", "implementing", FAILED, at=mid))
        history += [
            _move("implementing", "reviewing", at=late),
            _move("reviewing", "verifying", at=late),
        ]
        # After the question: an open stay with a failed run.
        runs.append(_verify(len(history), at=late))
        question = [
            {"kind": "question", "value": "go on?", "step": "verify", "at": "2026-12-01T11:00:00Z"}
        ]
        self.assertEqual(self.rounds(history, runs, question), 1)
        self.assertEqual(self.rounds(history, runs), 2)


if __name__ == "__main__":
    unittest.main()
