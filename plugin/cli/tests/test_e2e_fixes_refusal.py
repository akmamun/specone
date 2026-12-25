"""Tests for E2E-FIXES-AC05: refusals and audit point to the right step.

Every test name carries the AC it covers. The refusal tests run
`specone state set` in-process and compare its `next`/`you run` line with
the step `specone next <ID>` gives. The audit tests reuse the fake OSV
transport of `tests/osv_records.py`; nothing touches the network.
"""

from __future__ import annotations

import json
import urllib.parse
from pathlib import Path
from typing import Any
from unittest import mock

from tests import test_audit as audit_tests
from tests.flow_support import json_out, write_state
from tests.osv_records import CVSS_CRITICAL, FakeOsv, _affected
from tests.support import run_cli
from tests.test_scheduled_audit import REQUESTS
from tests.test_security_next import no_fix_first
from tests.test_state import OTHER, SPEC, StateCase

LAUNCHER = ".specone/bin/specone"


def step_lines(out: str) -> list[str]:
    """The `next:` and `you run:` lines of an output, stripped."""
    return [
        line.strip() for line in out.splitlines() if line.strip().startswith(("next:", "you run:"))
    ]


class RefusalNextTests(StateCase):
    """E2E-FIXES-AC05: a refused `state set` names the step `specone next <ID>` gives."""

    def refuse(self, root: Path, target: str) -> str:
        """Runs a refused `specone state set` and returns its text output."""
        code, out, _err = run_cli(["state", "set", SPEC, target, "--root", str(root)])
        self.assertEqual(code, 1, out)
        self.assertIn("refused:", out)
        return out

    def next_step(self, root: Path) -> dict[str, Any]:
        """The `specone next <ID> --json` payload."""
        code, payload = json_out(["next", SPEC, "--root", str(root)])
        self.assertEqual(code, 0, payload)
        return payload

    def test_E2E_FIXES_AC05_planned_refusal_names_next_cli_command(self) -> None:
        # E2E-FIXES-AC05: an agent step gets `next: <cli_command>` of `specone next`,
        # not the first allowed move (`state set <ID> spec_review`).
        root = self.project()
        write_state(root, SPEC, state="planned")
        out = self.refuse(root, "draft")
        self.assertEqual(step_lines(out), [f"next: specone context {SPEC}"], out)

    def test_E2E_FIXES_AC05_refusal_uses_the_launcher_like_next(self) -> None:
        # E2E-FIXES-AC05: the line is the same command `specone next <ID>` prints.
        root = self.project()
        (root / LAUNCHER).parent.mkdir(parents=True, exist_ok=True)
        (root / LAUNCHER).write_text("#!/bin/sh\n", encoding="utf-8")
        write_state(root, SPEC, state="implementing")
        expected = self.next_step(root)["cli_command"]
        self.assertTrue(expected.startswith(LAUNCHER), expected)
        out = self.refuse(root, "draft")
        self.assertEqual(step_lines(out), [f"next: {expected}"], out)

    def test_E2E_FIXES_AC05_spec_review_refusal_names_owner_approve(self) -> None:
        # E2E-FIXES-AC05: a human-only step with owner_command set prints
        # `you run: <owner_command>`; with two specs waiting it is `/specone:approve <ID>`.
        root = self.project(two=True)
        write_state(root, SPEC, state="spec_review")
        write_state(root, OTHER, state="spec_review")
        self.assertEqual(self.next_step(root)["owner_command"], f"/specone:approve {SPEC}")
        out = self.refuse(root, "implementing")
        self.assertEqual(step_lines(out), [f"you run: /specone:approve {SPEC}"], out)

    def test_E2E_FIXES_AC05_copied_skills_refusal_prints_plain_cli_command(self) -> None:
        # E2E-FIXES-AC05 (amended by NEXT-SUGGEST-AC04): with copied Claude Code skills
        # owner_command is the prompt form `! <cli_command>`; a refusal is read in a
        # terminal, so it prints the plain `you run: <cli_command>`, as `specone next`
        # text does, never `! .specone/bin/specone approve`.
        root = self.project()
        (root / ".claude" / "skills" / "specone-spec").mkdir(parents=True)
        (root / LAUNCHER).parent.mkdir(parents=True, exist_ok=True)
        (root / LAUNCHER).write_text("#!/bin/sh\n")
        write_state(root, SPEC, state="spec_review")
        step = self.next_step(root)
        self.assertEqual(step["owner_command"], f"! {step['cli_command']}")
        out = self.refuse(root, "implementing")
        self.assertTrue(step["cli_command"].startswith(f"{LAUNCHER} approve"), step)
        self.assertEqual(step_lines(out), [f"you run: {step['cli_command']}"], out)
        self.assertNotIn("! ", out)

    def test_E2E_FIXES_AC05_human_step_without_owner_command_names_cli(self) -> None:
        # E2E-FIXES-AC05: a human-only step whose owner_command is null prints
        # `you run: <cli_command>`.
        from specone import context

        real = context.next_for_spec

        def no_owner(*args: Any, **kwargs: Any) -> dict[str, Any]:
            return {**real(*args, **kwargs), "owner_command": None}

        root = self.project()
        write_state(root, SPEC, state="spec_review")
        cli = self.next_step(root)["cli_command"]
        with mock.patch.object(context, "next_for_spec", no_owner):
            out = self.refuse(root, "implementing")
        self.assertEqual(step_lines(out), [f"you run: {cli}"], out)

    def test_E2E_FIXES_AC05_step_without_cli_command_prints_skill_form(self) -> None:
        # E2E-FIXES-AC05: when the step has no cli_command the refusal prints
        # `next: <command>` (the skill form).
        from specone import context

        real = context.next_for_spec

        def no_cli(*args: Any, **kwargs: Any) -> dict[str, Any]:
            return {**real(*args, **kwargs), "cli_command": None}

        root = self.project()
        write_state(root, SPEC, state="planned")
        with mock.patch.object(context, "next_for_spec", no_cli):
            out = self.refuse(root, "draft")
        self.assertEqual(step_lines(out), [f"next: /specone:spec {SPEC}"], out)

    def test_E2E_FIXES_AC05_done_refusal_prints_no_next_line(self) -> None:
        # E2E-FIXES-AC05: a done spec has no next move, so no next line.
        root = self.project()
        write_state(root, SPEC, state="done")
        out = self.refuse(root, "cancelled")
        self.assertEqual(step_lines(out), [], out)

    def test_E2E_FIXES_AC05_cancelled_refusal_keeps_its_line(self) -> None:
        # E2E-FIXES-AC05: a cancelled spec keeps its new-spec line.
        root = self.project()
        write_state(root, SPEC, state="cancelled")
        out = self.refuse(root, "draft")
        self.assertEqual(step_lines(out), ['next: specone new <NEW-ID> --title "<title>"'], out)


LODASH_FILES = {
    "web/package.json": '{"name": "web", "dependencies": {"lodash": "4.17.0"}}\n',
    "web/package-lock.json": (
        '{"lockfileVersion": 3, "packages": {"": {"name": "web"}, '
        '"node_modules/lodash": {"version": "4.17.0"}}}\n'
    ),
}
EARLY_ID = "GHSA-e2e5-aaaa-1111"  # made-up: critical, fixed in 4.17.12
LATE_ID = "GHSA-e2e5-bbbb-2222"  # made-up: unrated, fixed in 4.17.21


def lodash_fake() -> FakeOsv:
    """A fake OSV: two advisories of lodash 4.17.0, fixed in 4.17.12 and 4.17.21."""
    records = {
        EARLY_ID: {
            "id": EARLY_ID,
            "severity": [{"type": "CVSS_V3", "score": CVSS_CRITICAL}],
            "affected": [_affected("npm", "lodash", ["4.17.12"])],
        },
        LATE_ID: {"id": LATE_ID, "affected": [_affected("npm", "lodash", ["4.17.21"])]},
    }
    return FakeOsv(
        hits={("npm", "lodash", "4.17.0"): [EARLY_ID, LATE_ID]},
        records={urllib.parse.quote(k, safe=""): v for k, v in records.items()},
    )


class AuditUpgradeNextTests(audit_tests.AuditTestCase):
    """E2E-FIXES-AC05: the audit `next:` fix command uses the package's upgrade_to."""

    def audit(self, files: dict[str, str], fake: FakeOsv, *args: str) -> str:
        """Runs `specone audit` on a temporary project and returns stdout."""
        with audit_tests.temp_dir() as tmp:
            code, out, err = self.cli(audit_tests.write(tmp, files), *args, fake=fake)
        self.assertEqual(code, 0, err)
        return out

    def test_E2E_FIXES_AC05_audit_next_upgrades_to_version_fixing_all(self) -> None:
        # E2E-FIXES-AC05: two advisories of lodash 4.17.0 (4.17.12, 4.17.21) give
        # `upgrade lodash to 4.17.21`, in text and in --json `next`.
        out = self.audit(LODASH_FILES, lodash_fake())
        nexts = [line.strip() for line in out.splitlines() if line.strip().startswith("next:")]
        self.assertEqual(len(nexts), 1, out)
        self.assertIn("upgrade lodash to 4.17.21", nexts[0])
        self.assertNotIn("4.17.12", nexts[0])
        payload = json.loads(self.audit(LODASH_FILES, lodash_fake(), "--json"))
        self.assertIn("upgrade lodash to 4.17.21", payload["next"])

    def test_E2E_FIXES_AC05_audit_next_falls_back_to_advisory_version(self) -> None:
        # E2E-FIXES-AC05: when the row has no upgrade_to (one advisory has no fix),
        # the advisory's own fixed version is used.
        out = self.audit(REQUESTS, no_fix_first())
        nexts = [line.strip() for line in out.splitlines() if line.strip().startswith("next:")]
        self.assertEqual(len(nexts), 1, out)
        self.assertIn("upgrade requests to 2.20.0", nexts[0])
