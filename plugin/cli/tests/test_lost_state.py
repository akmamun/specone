"""Tests for a spec that lost its `state.json` (spec: LEGACY-SPECS, fix AC04).

A spec without `state.json` whose folder still holds a file only specone
writes (`metrics.json`, `review.sarif`, `pr.md` or a `changes/` folder) lost its
state: it is not legacy. `specone next` gives it with action `review spec` and
reason `state.json missing`, and `specone status` shows it as `draft`
(LEGACY-SPECS-AC04). A folder with only `spec.md` and `design.md` stays legacy.
"""

from __future__ import annotations

import json

from tests.flow_support import spec_md, spec_rel
from tests.support import make_project
from tests.test_legacy_specs import CONFIRMED_STACK, LegacyCase

LOST = "ALPHA"
CLEAN_SARIF = json.dumps(
    {"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "specone"}}, "results": []}]}
)
SPECONE_FILES: dict[str, str] = {
    "metrics.json": json.dumps({"schema_version": 1}),
    "review.sarif": CLEAN_SARIF,
    "pr.md": "feat: x\n",
    "changes/2026-12-16-alpha.md": "# Change note\n",
}


class LostStateTest(LegacyCase):
    """LEGACY-SPECS-AC04: a spec that lost its state file still shows."""

    def test_LEGACY_SPECS_AC04_next_gives_lost_state_spec(self) -> None:
        # LEGACY-SPECS-AC04: each specone-written file marks the state as lost.
        for name, content in SPECONE_FILES.items():
            with self.subTest(file=name):
                files = {
                    spec_rel(LOST): spec_md(LOST),
                    spec_rel(LOST, name): content,
                    **CONFIRMED_STACK,
                }
                root = make_project(self.tmp(), files)
                payload = self.next_payload(root)
                self.assertEqual(payload["spec_id"], LOST, payload)
                self.assertEqual(payload["action"], "review spec", payload)
                self.assertEqual(payload["reason"], "state.json missing", payload)

    def test_LEGACY_SPECS_AC04_status_shows_lost_state_spec_as_draft(self) -> None:
        # LEGACY-SPECS-AC04: the status row is `draft`, not `legacy`.
        for name, content in SPECONE_FILES.items():
            with self.subTest(file=name):
                files = {spec_rel(LOST): spec_md(LOST), spec_rel(LOST, name): content}
                root = make_project(self.tmp(), files)
                self.assertEqual(self.rows(root)[LOST]["state"], "draft")

    def test_LEGACY_SPECS_AC04_spec_and_design_only_stays_legacy(self) -> None:
        # LEGACY-SPECS-AC04: `spec.md` and `design.md` alone are still legacy (AC01, AC02).
        files = {
            spec_rel(LOST): spec_md(LOST),
            spec_rel(LOST, "design.md"): "# Design\n",
            **CONFIRMED_STACK,
        }
        root = make_project(self.tmp(), files)
        payload = self.next_payload(root)
        self.assertIsNone(payload["spec_id"], payload)
        self.assertEqual(self.rows(root)[LOST]["state"], "legacy")
