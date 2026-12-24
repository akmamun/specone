"""Tests that a `drift_ac` finding closes on an `Amended by` line (spec: AGENT-LOOP).

AGENT-LOOP-AC07 (second And): a `drift_ac` finding also closes when a later
spec-compliance run of B does not report it and A has an `Amended by B` line
naming that AC, next to the AC-text-changed rule of DRIFT-CHECK-AC03.
"""

from __future__ import annotations

from pathlib import Path

from tests.flow_support import spec_rel
from tests.test_drift_check import MINE, DriftCase, drift
from tests.test_review_reuse import OTHER
from tests.test_workflow import SPEC

AC = f"{OTHER}-AC02"
LINE = f"- 2026-12-25: Amended by {SPEC}: {AC}: x is now set once. AC text unchanged.\n"


class DriftCloseAC07Test(DriftCase):
    """AGENT-LOOP-AC07: an `Amended by` line on A closes B's `drift_ac` finding."""

    def opened(self) -> Path:
        """B (SPEC) records an open `drift_ac` finding on A's (OTHER's) AC02."""
        root = self.branch()
        self.other(root)
        self.commit(root, {"src/x.py": "x = 1\n"}, MINE)
        item = drift(slug=f"drift-{OTHER.lower()}-ac02", drift_ac=AC, summary=f"{AC} drifted.")
        code, payload = self.record(root, [item])
        self.assertEqual(code, 0, payload)
        return root

    def test_AGENT_LOOP_AC07_amended_by_line_closes_drift_finding(self) -> None:
        # AGENT-LOOP-AC07: A has `Amended by B: A-AC02 ... AC text unchanged.`;
        # a new spec-compliance run of B without the finding closes it.
        root = self.opened()
        path = root / spec_rel(OTHER)
        text = path.read_text("utf-8")
        self.assertIn("## History\n\n- Created.\n", text)
        path.write_text(text.replace("- Created.\n", f"- Created.\n{LINE}", 1), "utf-8")
        code, payload = self.record(root, [])
        self.assertEqual(code, 0, payload)
        self.assertEqual(payload.get("fixed"), ["F1"], payload)
        self.assertEqual(payload.get("kept_open", []), [], payload)

    def test_AGENT_LOOP_AC07_without_amended_by_line_stays_open(self) -> None:
        # AGENT-LOOP-AC07: same run, no `Amended by` line, file unchanged: open.
        root = self.opened()
        code, payload = self.record(root, [])
        self.assertEqual(code, 0, payload)
        self.assertEqual(payload.get("fixed", []), [], payload)
        self.assertEqual(payload["kept_open"], [{"id": "F1", "reason": "file unchanged"}])
