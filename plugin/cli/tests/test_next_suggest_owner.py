"""Tests for NEXT-SUGGEST-AC04: owner steps with copied Claude Code skills run from the prompt.

With `.claude/skills/specone-spec/` the owner's `owner_command` from
`specone next --json` is `! ` followed by the step's `cli_command` (with the
project launcher when there is one); without copied skills it stays the slash
command. The skill text, docs/cli-json.md, the next-1 schema and the
rules-guard pattern say so.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any
from unittest import mock

from tests.flow_support import spec_md, spec_rel, write_state
from tests.git_support import git_env
from tests.schema_check import check, load_schema
from tests.test_approve import ApproveCase, path_to
from tests.test_findings_close import CloseCase, finding
from tests.test_plugin_files import normalize

REPO = Path(__file__).resolve().parents[3]
DEMO = "DEMO"
REVIEW_TEXT = (
    REPO / "plugin" / "skills" / "spec" / "review-and-approval.md",
    REPO
    / "plugin"
    / "cli"
    / "src"
    / "specone"
    / "templates"
    / "skills"
    / "specone-spec"
    / "review-and-approval.md",
)


def copy_skills(root: Path) -> None:
    (root / ".claude" / "skills" / "specone-spec").mkdir(parents=True, exist_ok=True)


def add_launcher(root: Path) -> None:
    launcher = root / ".specone" / "bin" / "specone"
    launcher.parent.mkdir(parents=True, exist_ok=True)
    launcher.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    launcher.chmod(0o755)


class OwnerCommandApproveAC04Test(ApproveCase):
    """NEXT-SUGGEST-AC04: approval and developer review with copied Claude Code skills."""

    def next(self, root: Path, *spec: str) -> dict[str, Any]:
        code, payload = self.cli(root, "next", *spec)
        self.assertEqual(code, 0, payload)
        self.assertEqual(check(payload, load_schema("next-1")), [], payload)
        return payload

    def waiting(self, *, request: bool = False, other: bool = False) -> Path:
        root = self.project()
        write_state(root, DEMO, state="spec_review", history=path_to("spec_review"))
        if request:
            (root / spec_rel(DEMO, "review-request.md")).write_text("Please.\n", encoding="utf-8")
        if other:
            path = root / spec_rel("OTHER")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(spec_md("OTHER"), encoding="utf-8")
            write_state(root, "OTHER", state="spec_review", history=path_to("spec_review"))
        return root

    def test_NEXT_SUGGEST_AC04_approve_without_launcher_is_bang_cli(self) -> None:
        # NEXT-SUGGEST-AC04: no launcher, so `! specone approve <ID>`; every other
        # field is the same as in a project without copied skills, except
        # `command`, which differs by design with copied skills (CLI-CONTEXT-AC02).
        plain = self.next(self.waiting(other=True), DEMO)
        root = self.waiting(other=True)
        copy_skills(root)
        payload = self.next(root, DEMO)
        self.assertEqual(payload["owner_command"], f"! specone approve {DEMO}")
        self.assertEqual(payload["owner_command"], "! " + payload["cli_command"])
        self.assertEqual(plain["owner_command"], f"/specone:approve {DEMO}")
        self.assertEqual(payload["command"], f"/specone-spec {DEMO}")
        skip = {"owner_command", "command"}
        others = {k: v for k, v in payload.items() if k not in skip}
        self.assertEqual(others, {k: v for k, v in plain.items() if k not in skip})

    def test_NEXT_SUGGEST_AC04_approve_with_launcher_names_it(self) -> None:
        # NEXT-SUGGEST-AC04: with the launcher, `! .specone/bin/specone approve <ID>`.
        root = self.waiting(other=True)
        copy_skills(root)
        add_launcher(root)
        payload = self.next(root, DEMO)
        self.assertEqual(payload["owner_command"], f"! .specone/bin/specone approve {DEMO}")
        self.assertEqual(payload["owner_command"], "! " + payload["cli_command"])

    def test_NEXT_SUGGEST_AC04_developer_review_is_bang_cli(self) -> None:
        # NEXT-SUGGEST-AC04: a spec waiting for a developer review.
        root = self.waiting(request=True)
        copy_skills(root)
        payload = self.next(root)
        self.assertEqual(payload["action"], "developer review")
        self.assertEqual(payload["owner_command"], "! " + payload["cli_command"])
        self.assertIn("specone approve", payload["owner_command"])

    def test_NEXT_SUGGEST_AC04_non_owner_steps_stay_null(self) -> None:
        # NEXT-SUGGEST-AC04: every other step is unchanged.
        root = self.project()
        copy_skills(root)
        self.assertIsNone(self.next(root, DEMO)["owner_command"])  # draft


class OwnerCommandBlockerAC04Test(CloseCase):
    """NEXT-SUGGEST-AC04: an open blocker with copied Claude Code skills."""

    def blocker(self, copied: bool) -> dict[str, Any]:
        with mock.patch.dict(os.environ, git_env(), clear=True):
            root = self.repo()
            if copied:
                copy_skills(root)
            self.add(root, [finding()])
            code, payload = self.cli(root, "next", DEMO)
        self.assertEqual(code, 0, payload)
        self.assertEqual(payload["action"], "fix blockers")
        return payload

    def test_NEXT_SUGGEST_AC04_blocker_is_bang_waive_cli(self) -> None:
        payload = self.blocker(copied=True)
        self.assertEqual(payload["owner_command"], "! " + payload["cli_command"])
        self.assertIn("findings waive", payload["owner_command"])

    def test_NEXT_SUGGEST_AC04_blocker_without_copies_keeps_slash(self) -> None:
        payload = self.blocker(copied=False)
        self.assertEqual(payload["owner_command"], f"/specone:waive {DEMO} F1 <type> <reason>")


class OwnerCommandDocsAC04Test(ApproveCase):
    """NEXT-SUGGEST-AC04: skill text, cli-json, schema and rules-guard name the new value."""

    def test_NEXT_SUGGEST_AC04_review_and_approval_has_no_specone_spec_rule(self) -> None:
        for path in REVIEW_TEXT:
            with self.subTest(path=path):
                text = normalize(path.read_text("utf-8"))
                self.assertRegex(
                    text, r"`owner_command`[^.]*, or its `cli_command` when that is null"
                )
                # OWNER-INPUT-AC01 amends this: the only rule for a skill named
                # `specone-spec` is the `! <cli_command>` form of copied skills.
                for sentence in re.split(r"(?<=[.;])\s", text):
                    if "named `specone-spec`" in sentence and "approve" in sentence:
                        self.assertIn("`! ` followed by its `cli_command`", sentence, sentence)

    def owner_section(self) -> str:
        text = normalize((REPO / "docs" / "cli-json.md").read_text("utf-8"))
        start = text.index("`owner_command` (OWNER-COMMANDS-AC03)")
        end = text.index("`specone owner approve|waive`", start)
        return text[start:end]

    def test_NEXT_SUGGEST_AC04_cli_json_documents_bang_form(self) -> None:
        section = self.owner_section()
        self.assertIn("`! ", section)
        self.assertIn(".claude/skills", section)
        self.assertNotRegex(section, r"null when the project has copied Claude Code skills")
        self.assertNotIn("owner runs the `cli_command` in a terminal", section)

    def test_NEXT_SUGGEST_AC04_schema_description_names_bang_form(self) -> None:
        schema = json.loads((REPO / "docs" / "schemas" / "next-1.schema.json").read_text("utf-8"))
        description = schema["properties"]["owner_command"]["description"]
        self.assertIn("! ", description)
        self.assertIn("copied Claude Code skills", description)

    def test_NEXT_SUGGEST_AC04_rules_guard_names_three_owner_forms(self) -> None:
        # KNOWLEDGE-FRESH-AC03 merged the per-spec rules-guard file into patterns.md.
        path = REPO / ".specone" / "knowledge" / "apps" / "cli" / "patterns.md"
        text = normalize(path.read_text("utf-8"))
        self.assertIn("slash command", text)
        self.assertRegex(text, r"`! <launcher> \.\.\.`[^.]*copied Claude Code skills")
        self.assertRegex(text, r"bare command[^.]*other tools")
