"""Tests for E2E-FIXES-AC04 and E2E-FIXES-AC06: `specone next`, prove and adopt steps."""

from __future__ import annotations

import contextlib
import io
import json
import re
import tempfile
import unittest
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from tests.adopt_support import LOGIN_PLAN, SP_LOGIN
from tests.flow_support import json_out, spec_rel
from tests.git_support import git
from tests.schema_check import check, load_schema
from tests.support import make_project, run_cli
from tests.test_context import SK_ID, SK_SOURCE, SP_ID, SP_SOURCE, generated_md

LAUNCHER = ".specone/bin/specone"
DRIVER_LINE = "specs/features/*/state.json merge=specone-state\n"


class _TtyIO(io.StringIO):
    """A captured stdout that says it is a terminal."""

    def isatty(self) -> bool:
        return True


def run_tty(argv: Sequence[str]) -> tuple[int, str]:
    """Runs the CLI in-process with a stdout that is a terminal."""
    from specone.cli import main

    out = _TtyIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        try:
            code = main(list(argv))
        except SystemExit as exc:
            code = exc.code if isinstance(exc.code, int) else 1
    return int(code or 0), out.getvalue()


def plain(text: str) -> str:
    """Drops backticks and folds whitespace, so a check reads the words only."""
    return " ".join(text.replace("`", "").split())


class Case(unittest.TestCase):
    def tmp(self) -> Path:
        return Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()

    def next_json(self, root: Path, *args: str) -> dict[str, Any]:
        code, payload = json_out(["next", *args, "--root", str(root)])
        self.assertEqual(code, 0, payload)
        return payload


class SkillRefAllToolsTest(Case):
    """E2E-FIXES-AC04 Then: every `init --tools` skills folder gets the skill form."""

    def test_E2E_FIXES_AC04_other_tool_skills_folder_names_the_skill(self) -> None:
        from specone.tools import TOOLS

        folders = sorted({t.folder for t in TOOLS} - {".claude/skills", ".agents/skills"})
        self.assertTrue(folders, "no other tool folder in TOOLS")
        for folder in folders:
            with self.subTest(folder=folder):
                root = make_project(self.tmp(), {f"{folder}/specone-spec/SKILL.md": "x\n"})
                payload = self.next_json(root)
                self.assertEqual(payload["command"], "the skill specone-spec <idea>", folder)


class TerminalLineTest(Case):
    """E2E-FIXES-AC04 And: a terminal gets one `in a terminal:` line."""

    def test_E2E_FIXES_AC04_terminal_adds_cli_line(self) -> None:
        root = make_project(self.tmp(), {})
        payload = self.next_json(root)
        self.assertTrue(payload["command"].startswith("/specone:spec"), payload)
        self.assertNotEqual(payload["command"], payload["cli_command"])
        code, out = run_tty(["next", "--root", str(root)])
        self.assertEqual(code, 0, out)
        wanted = f"  in a terminal: {payload['cli_command']}"
        self.assertEqual(out.splitlines().count(wanted), 1, out)

    def test_E2E_FIXES_AC04_agent_text_and_json_unchanged(self) -> None:
        root = make_project(self.tmp(), {})
        code, out, _err = run_cli(["next", "--root", str(root)])
        self.assertEqual(code, 0, out)
        self.assertNotIn("in a terminal", out)
        code, tty_out = run_tty(["next", "--root", str(root), "--json"])
        self.assertEqual(code, 0, tty_out)
        tty_payload = json.loads(tty_out)
        payload = self.next_json(root)
        tty_payload.pop("update", None)
        payload.pop("update", None)
        self.assertEqual(tty_payload, payload)
        # A step whose command is not a skill gets no terminal line.
        host = make_project(self.tmp(), {".specify/memory/constitution.md": "# c\n"})
        code, out = run_tty(["next", "--root", str(host)])
        self.assertEqual(code, 0, out)
        self.assertNotIn("in a terminal", out)


class MergeDriverMissingTest(Case):
    """E2E-FIXES-AC04 And: `merge_driver_missing` when the clone lacks the driver."""

    def repo(self, files: dict[str, str]) -> Path:
        root = make_project(self.tmp(), {".gitattributes": DRIVER_LINE, **files})
        git(root, "init", "-q")
        return root

    def check_warning(self, root: Path, launcher: str) -> None:
        message = f"the state.json merge driver is not set in this clone; run {launcher} init"
        payload = self.next_json(root)
        self.assertEqual(check(dict(payload), load_schema("next-1")), [], payload)
        found = [w for w in payload.get("warnings", []) if w.get("code") == "merge_driver_missing"]
        self.assertEqual(len(found), 1, payload)
        self.assertEqual(plain(found[0]["message"]), message)
        code, out, _err = run_cli(["next", "--root", str(root)])
        self.assertEqual(code, 0, out)
        lines = out.splitlines()
        hits = [i for i, line in enumerate(lines) if message in plain(line)]
        step = [i for i, line in enumerate(lines) if line.startswith(f"{payload['action']}:")]
        self.assertTrue(hits and step, out)
        self.assertLess(hits[0], step[0], "warning not above the step")

    def test_E2E_FIXES_AC04_missing_driver_warns_with_bare_specone(self) -> None:
        self.check_warning(self.repo({}), "specone")

    def test_E2E_FIXES_AC04_missing_driver_warns_with_launcher(self) -> None:
        self.check_warning(self.repo({LAUNCHER: "#!/bin/sh\n"}), LAUNCHER)

    def test_E2E_FIXES_AC04_set_driver_no_warning(self) -> None:
        root = self.repo({})
        git(root, "config", "--local", "merge.specone-state.driver", "x %O %A %B %P")
        payload = self.next_json(root)
        codes = [w.get("code") for w in payload.get("warnings", [])]
        self.assertNotIn("merge_driver_missing", codes)

    def test_E2E_FIXES_AC04_driver_in_other_case_subsection_still_warns(self) -> None:
        # E2E-FIXES-AC04 And (review F6): git subsection names are case
        # sensitive, so a driver under `[merge "Specone-State"]` is not set.
        root = self.repo({})
        with (root / ".git/config").open("a", encoding="utf-8") as config:
            config.write('[MERGE "Specone-State"]\n\tdriver = x %O %A %B %P\n')
        self.check_warning(root, "specone")

    def test_E2E_FIXES_AC04_commented_attributes_line_is_not_the_merge_line(self) -> None:
        # E2E-FIXES-AC04 And (review F7): a `#` comment in `.gitattributes`
        # names no driver, so there is nothing to warn about.
        root = self.repo({".gitattributes": "# " + DRIVER_LINE})
        payload = self.next_json(root)
        codes = [w.get("code") for w in payload.get("warnings", [])]
        self.assertNotIn("merge_driver_missing", codes)


class ProveWithoutHostTest(Case):
    """E2E-FIXES-AC06 Then: adopted specs without a host folder get prove."""

    def adopted(self, extra: dict[str, str] | None = None) -> Path:
        files = {
            spec_rel(SK_ID): generated_md(SK_ID, "spec-kit", SK_SOURCE),
            spec_rel(SP_ID): generated_md(SP_ID, "superpowers", SP_SOURCE),
        }
        return make_project(self.tmp(), {**files, **(extra or {})})

    def test_E2E_FIXES_AC06_project_next_is_prove(self) -> None:
        for skills, form in ((None, "/specone:status"), (".agents", "the skill specone-status")):
            with self.subTest(skills=skills):
                extra = {f"{skills}/skills/specone-status/SKILL.md": "x\n"} if skills else {}
                payload = self.next_json(self.adopted(extra))
                self.assertEqual(payload["action"], "prove", payload)
                self.assertEqual(payload["command"], form)
                self.assertEqual(payload["cli_command"], "specone validate --require-tests")
                self.assertNotIn("no specs yet", payload["reason"])

    def test_E2E_FIXES_AC06_spec_next_is_status_skill(self) -> None:
        for skills, form in ((None, "/specone:status"), (".agents", "the skill specone-status")):
            with self.subTest(skills=skills):
                extra = {f"{skills}/skills/specone-status/SKILL.md": "x\n"} if skills else {}
                payload = self.next_json(self.adopted(extra), SK_ID)
                self.assertEqual(payload["action"], "prove", payload)
                self.assertEqual(payload["command"], form)
                self.assertNotIn("/speckit.specone.verify", str(payload["command"]))

    def test_E2E_FIXES_AC06_host_folder_keeps_steps(self) -> None:
        root = self.adopted({".specify/memory/constitution.md": "# c\n"})
        payload = self.next_json(root, SK_ID)
        self.assertEqual(payload["command"], "/speckit.specone.verify")


class AdoptNextLauncherTest(Case):
    """E2E-FIXES-AC06 And: `specone adopt` names the launcher when there is one."""

    def adopt_last_line(self, files: dict[str, str]) -> str:
        root = make_project(self.tmp(), {SP_LOGIN: LOGIN_PLAN, **files})
        with contextlib.chdir(root):
            code, out, _err = run_cli(["adopt"])
        self.assertEqual(code, 0, out)
        return out.strip().splitlines()[-1]

    def test_E2E_FIXES_AC06_adopt_next_uses_launcher(self) -> None:
        line = self.adopt_last_line({LAUNCHER: "#!/bin/sh\n"})
        self.assertRegex(line, rf"^next: {re.escape(LAUNCHER)} validate --require-tests \S+")

    def test_E2E_FIXES_AC06_adopt_next_bare_without_launcher(self) -> None:
        line = self.adopt_last_line({})
        self.assertRegex(line, r"^next: specone validate --require-tests \S+")


if __name__ == "__main__":
    unittest.main()
