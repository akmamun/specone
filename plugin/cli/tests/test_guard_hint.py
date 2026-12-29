"""Tests for the GUARD-HINT guard gaps and the approve/waive `Next:` line.

AC01 PowerShell `=#`, AC02 chained `!` hints, AC03 an earlier
`PATHSPECS`, AC04 the `Next:` line after approve and waive, AC05 an unclear
PowerShell `#`.

Every test names the AC it covers. The guard runs in process through the
helpers of `tests.test_guard_shell` and `tests.test_guard_gaps_three`; the
CLI runs in temporary projects from the approve, waive and owner fixtures.
"""

from __future__ import annotations

import json
import os
import unittest
from pathlib import Path
from unittest import mock

from tests import test_guard_gaps_three as gaps
from tests import test_legacy_baseline as legacy
from tests import test_spec_pr_sync as pr_sync
from tests import test_waiver_human as waiver
from tests.git_support import git
from tests.support import run_cli
from tests.test_approve_many import ApproveManyCase
from tests.test_approve_no_id import waiting_project
from tests.test_findings_close import CloseCase, finding
from tests.test_guard_shell import bash, host_call, ps, reason
from tests.test_owner_commands_cli import owner, owner_env
from tests.test_workflow import SPEC

HUMAN = "is a human-only command"
RUN = "iex ('spec'+'one approve X')"


class PowerShellEqualsHashAC01Test(unittest.TestCase):
    """GUARD-HINT-AC01: `=#` in PowerShell never starts a comment."""

    def test_GUARD_HINT_AC01_equals_hash_after_a_name_is_code(self) -> None:
        for command in (
            f"Write-Output $x =#; {RUN}",
            "$x =# specone approve X",
            f"$x=# note; {RUN}",
            f"$env:X =# note; {RUN}",
        ):
            with self.subTest(command=command):
                self.assertIn(HUMAN, reason(ps(command)))

    def test_GUARD_HINT_AC01_hash_after_a_space_still_a_comment(self) -> None:
        self.assertEqual(reason(ps(f"$x = # note; {RUN}")), "")


class BangOnlySimpleAC02Test(unittest.TestCase):
    """GUARD-HINT-AC02: the `!` form is offered only for one simple command."""

    FORCE = "specone state set X done --force"
    GH = "gh pr review 5 --approve"
    API = "gh api repos/acme/widgets/pulls/7/reviews -f event=APPROVE"

    def chained(self) -> list[str]:
        return [
            f"{self.FORCE}; echo hi",
            f"echo hi && {self.GH}",
            f"false || {self.API}",
            f"echo y | {self.FORCE}",
            f"{self.GH} & echo hi",
            f"echo hi\n{self.API}",
            f"echo hi\r{self.FORCE}",
            f"{self.FORCE} --note `date`",
            f"{self.GH} --body $(cat notes.txt)",
            f"{self.FORCE} --note 'a; b'",
            f'{self.API} -f body="x && y"',
            f"{self.GH} --body 'a | b'",
            f"{self.FORCE} --note <(date)",
            f"{self.GH} --body >(cat)",
        ]

    def test_GUARD_HINT_AC02_operator_gets_terminal_form_only(self) -> None:
        for host in ("codex", "copilot"):
            for command in self.chained():
                with self.subTest(host=host, command=command):
                    got = reason(host_call(host, command), host)
                    self.assertIn(HUMAN, got)
                    self.assertNotIn("`! ", got)
                    self.assertEqual(got, reason(bash(command)))

    def test_GUARD_HINT_AC02_simple_command_keeps_bang_form(self) -> None:
        for host in ("codex", "copilot"):
            for command, typed in (
                (self.FORCE, self.FORCE),
                (f"  {self.API}\n", self.API),
                (f"{self.FORCE} > out.txt", f"{self.FORCE} > out.txt"),
            ):
                with self.subTest(host=host, command=command):
                    got = reason(host_call(host, command), host)
                    self.assertIn(f"type `! {typed}` in the prompt", got)
                    self.assertIn(f"(in a terminal: `{typed}`)", got)


class IcaseEarlierAC03Test(gaps.TempProject):
    """GUARD-HINT-AC03: `PATHSPECS` in the call refuses a rollback."""

    def setUp(self) -> None:
        super().setUp()
        for rel in (
            "specs/features/x/state.json",
            "specs/features/x/spec.md",
            "docs/a.md",
            "docs/pathspecs.md",
        ):
            self.put(rel, "{}\n")

    def test_GUARD_HINT_AC03_name_earlier_in_the_call_is_refused(self) -> None:
        for tool, command in (
            ("Bash", "export GIT_ICASE_PATHSPECS=1 && git checkout HEAD~1 -- SPECS"),
            # Review F3: the raw text is split by quotes; the decoded text holds it.
            ("Bash", 'export GIT_ICASE_PATH""SPECS=1 && git checkout HEAD~1 -- SPECS'),
            ("Bash", "GIT_ICASE_PATHSPECS=1; git restore -s HEAD~1 SPECS"),
            ("Bash", "GIT_ICASE_PATHSPECS=1\ngit restore -s HEAD~1 SPECS"),
            ("Bash", "env GIT_ICASE_PATHSPECS=1 git checkout HEAD~1 -- SPECS"),
            ("Bash", "n=GIT_ICASE; export ${n}_PATHSPECS=1; git checkout HEAD~1 -- SPECS"),
            ("Bash", "git --literal-pathspecs checkout HEAD~1 -- SPECS"),
            # Constraints: the rollback's own path holds the text.
            ("Bash", "git checkout HEAD~1 -- docs/pathspecs.md"),
            # Constraints: any value (also empty), case-blind, a longer name, a harmless path.
            ("Bash", "export MY_git_icase_pathspecs_X=; git checkout HEAD~1 -- docs"),
            ("PowerShell", "$env:GIT_ICASE_PATHSPECS='1'; git checkout HEAD~1 -- SPECS"),
            ("PowerShell", "Set-Item env:git_icase_pathspecs 1; git checkout HEAD~1 -- SPECS"),
            # Review F15: a PowerShell backtick is dropped and the next letter kept.
            ("PowerShell", "$env:GIT_ICASE_PATH`SPECS='1'; git checkout HEAD~1 -- SPECS"),
            # Review F17/F19: every backtick is removed; `u{hex} decodes first.
            ("Bash", "export GIT_ICASE_PATH``SPECS=1 && git checkout HEAD~1 -- SPECS"),
            (
                "PowerShell",
                'Set-Item "env:GIT_ICASE_PATH`u{53}PECS" 1; git checkout HEAD~1 -- SPECS',
            ),
            # Review F23: the rollback command itself (its env prefix or path) holds the
            # name in its decoded text: backticks removed, a backslash dropped.
            ("Bash", "env GIT_ICASE_PATH``SPECS=1 git checkout HEAD~1 -- SPECS"),
            ("Bash", 'git checkout HEAD~1 -- "docs/PATH\\SPECS"'),
        ):
            with self.subTest(tool=tool, command=command):
                got = gaps.reason(gaps.call(tool, self.cwd, command=command))
                self.assertIn(gaps.PROOF, got)

    def test_GUARD_HINT_AC03_nested_rollback_name_anywhere_refused(self) -> None:
        # GUARD-HINT-AC03 (review F3): for a nested rollback, the name after it or
        # inside the same nested string also refuses.
        for command in (
            'bash -c "git checkout HEAD~1 -- docs"; export GIT_ICASE_PATHSPECS=1',
            'bash -c "git checkout HEAD~1 -- docs; export GIT_ICASE_PATHSPECS=1"',
            "echo 'git checkout HEAD~1 -- SPECS'; export GIT_ICASE_PATHSPECS=1; "
            'bash -c "git checkout HEAD~1 -- SP""ECS"',
            # Review F3: a name split by quotes or a backslash earlier in the call.
            'export GIT_ICASE_PATH""SPECS=1; bash -c "git checkout HEAD~1 -- SPECS"',
            'export GIT_ICASE_PATH\\SPECS=1; bash -c "git checkout HEAD~1 -- SPECS"',
            "export GIT_ICASE_PATH\"\"SPECS=1; eval 'git checkout HEAD~1 -- SPECS'",
        ):
            with self.subTest(command=command):
                self.assertIn(gaps.PROOF, gaps.reason(gaps.bash(command, self.cwd)))

    def test_GUARD_HINT_AC03_name_earlier_reaches_nested_strings(self) -> None:
        # GUARD-HINT-AC03 (review F1/F3): the name earlier in the call also reaches a
        # rollback inside a nested string of that call.
        for tool, command in (
            ("Bash", 'export GIT_ICASE_PATHSPECS=1; bash -c "git checkout HEAD~1 -- SPECS"'),
            ("Bash", 'export GIT_ICASE_PATHSPECS=1; echo "$(git checkout HEAD~1 -- SPECS)"'),
            ("Bash", "export GIT_ICASE_PATHSPECS=1; eval 'git checkout HEAD~1 -- SPECS'"),
            ("PowerShell", "$env:GIT_ICASE_PATHSPECS='1'; iex 'git checkout HEAD~1 -- SPECS'"),
            # Review F15: backtick escapes, also `t (a tab escape: keep the letter).
            ("PowerShell", "$env:GIT_ICASE_PATH`SPECS='1'; iex 'git checkout HEAD~1 -- SPECS'"),
            ("PowerShell", "$env:GIT_ICASE_PA`THSPECS='1'; iex 'git checkout HEAD~1 -- SPECS'"),
            # Review F22: bash reads $'\c`' as NUL, which ends the $'...' text, so
            # the name joins to GIT_ICASE_PATHSPECS.
            (
                "Bash",
                "export GIT_ICASE_PATH$'\\c`'SPECS=1; bash -c \"git checkout HEAD~1 -- SPECS\"",
            ),
        ):
            with self.subTest(tool=tool, command=command):
                got = gaps.reason(gaps.call(tool, self.cwd, command=command))
                self.assertIn(gaps.PROOF, got)

    def test_GUARD_HINT_AC03_setting_after_or_no_revision_allowed(self) -> None:
        for command in (
            "git checkout HEAD~1 -- docs; export GIT_ICASE_PATHSPECS=1",
            "export GIT_ICASE_PATHSPECS=1 && git checkout -- ':/'",
        ):
            with self.subTest(command=command):
                self.assertEqual(gaps.hook(gaps.bash(command, self.cwd)), "")


class PowerShellUnclearHashAC05Test(unittest.TestCase):
    """GUARD-HINT-AC05: a runner after an unclear PowerShell `#` is read as code."""

    def test_GUARD_HINT_AC05_runner_after_unclear_hash_refused(self) -> None:
        for command in (
            *(f"$x = 1 {op}# '\n0; {RUN}\n#'" for op in "+-*"),
            f"$x = 1 +# '\nWrite-Output a#'\n'; {RUN}",
            # Review F11/F16/F18: the `#` of `<#` and `#>` is unclear, also in a real block.
            f"$x = 1 +#> '\n0; {RUN}\n#'",
            f'<# note #> $s = "0; {RUN}"',
            f"$a = 1 `<# b; $x = 1 +# '\n0; {RUN}\n#'",
        ):
            with self.subTest(command=command):
                self.assertIn(HUMAN, reason(ps(command)))

    def test_GUARD_HINT_AC05_plain_hash_lines_allowed(self) -> None:
        for command in (
            "$x = 1 # iex x",
            "Write-Output a#b",
            "$x = 1 +# note",
            "$x = 1 # 'note",
            "<# note #> Write-Output ok",
        ):
            with self.subTest(command=command):
                self.assertEqual(reason(ps(command)), "")


def tell(*ids: str) -> str:
    return f'Next: tell your agent "continue {" ".join(ids)}"'


def next_lines(text: str) -> list[str]:
    return [line for line in text.splitlines() if line.strip().startswith("Next:")]


class ApproveNextAC04Test(ApproveManyCase):
    """GUARD-HINT-AC04: a successful approve tells the owner to message the agent."""

    def approve(self, root: Path, *argv: str) -> tuple[int, str, str]:
        return run_cli(["approve", *argv, "--by", "anna", "--root", str(root)])

    def test_GUARD_HINT_AC04_one_id_keeps_its_line_and_ends_with_next(self) -> None:
        root = self.project()
        code, out, err = self.approve(root, "ALPHA")
        self.assertEqual(code, 0, out + err)
        self.assertEqual(self.lines(out), ["ALPHA: approved by anna", tell("ALPHA")], out)

    def test_GUARD_HINT_AC04_no_id_pick_names_the_picked_spec(self) -> None:
        root = waiting_project(self, {"ONE": "spec_review", "TWO": "draft"})
        code, out, err = self.approve(root)
        self.assertEqual(code, 0, out + err)
        self.assertEqual(self.lines(out)[-1], tell("ONE"), out)
        self.assertEqual(len(next_lines(out)), 1, out)

    def test_GUARD_HINT_AC04_several_ids_one_line_real_ids_typed_order(self) -> None:
        root = self.project()
        folder = "alpha"  # the folder of ALPHA (`spec_rel`), not its ID
        code, out, err = self.approve(root, "BETA", folder)
        self.assertEqual(code, 0, out + err)
        lines = self.lines(out)
        self.assertEqual(
            lines, ["BETA: approved by anna", "ALPHA: approved by anna", tell("BETA", "ALPHA")]
        )

    def test_GUARD_HINT_AC04_refused_calls_print_no_next(self) -> None:
        root = self.project()
        self.assertEqual(self.approve(root, "GAMMA")[0], 0)
        for argv in (("NOPE",), ("GAMMA",), ("ALPHA", "NOPE")):
            with self.subTest(argv=argv):
                code, out, err = self.approve(root, *argv)
                self.assertEqual(code, 1, out + err)
                self.assertEqual(next_lines(out + err), [], out + err)

    def test_GUARD_HINT_AC04_json_has_no_next(self) -> None:
        root = self.project()
        for argv in (("ALPHA",), ("BETA", "GAMMA")):
            with self.subTest(argv=argv):
                code, out, err = self.approve(root, *argv, "--json")
                self.assertEqual(code, 0, out + err)
                self.assertTrue(json.loads(out)["ok"], out)
                self.assertNotIn("tell your agent", out)
                self.assertNotIn("Next", out)

    def test_GUARD_HINT_AC04_owner_approve_keeps_its_single_next(self) -> None:
        root = self.project()
        self.enterContext(mock.patch.dict(os.environ, owner_env(), clear=True))
        git(root, "init", "-q", "-b", "main")
        code, out, err = owner(root, "approve", "ALPHA\n")
        self.assertEqual(code, 0, out + err)
        self.assertEqual(len(next_lines(out + err)), 1, out + err)
        self.assertNotIn("tell your agent", out + err)


class WaiveNextAC04Test(CloseCase):
    """GUARD-HINT-AC04: a successful waive tells the owner to message the agent."""

    def setUp(self) -> None:
        self.root = self.repo()
        self.add(self.root, [finding(), finding(slug="second-one", file="src/b.py")])

    def waive(self, *argv: str) -> tuple[int, str, str]:
        return run_cli(["findings", "waive", SPEC, *argv, "--root", str(self.root)])

    def test_GUARD_HINT_AC04_waive_ends_with_next_while_a_blocker_stays(self) -> None:
        code, out, err = self.waive("F1", "--type", "wont-fix", "--by", "Ann", "--reason", "x")
        self.assertEqual(code, 0, out + err)
        lines = out.rstrip().splitlines()
        self.assertEqual(lines[0], f"{SPEC}: F1 waived (wont-fix) by Ann", out)
        self.assertEqual(lines[-1], tell(SPEC), out)
        self.assertEqual(len(next_lines(out)), 1, out)
        code, out, err = self.waive(
            "F2", "--type", "wont-fix", "--by", "A", "--reason", "y", "--json"
        )
        self.assertEqual(code, 0, out + err)
        self.assertTrue(json.loads(out)["ok"], out)
        self.assertNotIn("Next", out)

    def test_GUARD_HINT_AC04_failed_waive_prints_no_next(self) -> None:
        for argv, want in (
            (("F9", "--type", "wont-fix"), 1),
            (("F1", "--type", "other"), 2),
        ):
            with self.subTest(argv=argv):
                code, out, err = self.waive(*argv, "--by", "Ann", "--reason", "x")
                self.assertEqual(code, want, out + err)
                self.assertEqual(next_lines(out + err), [], out + err)

    def test_GUARD_HINT_AC04_owner_waive_keeps_its_single_next(self) -> None:
        self.enterContext(mock.patch.dict(os.environ, owner_env(), clear=True))
        code, out, err = owner(self.root, "waive", f"{SPEC} F1 false-positive checked\n")
        self.assertEqual(code, 0, out + err)
        self.assertEqual(len(next_lines(out + err)), 1, out + err)
        self.assertNotIn("tell your agent", out + err)


def assert_no_next(case: unittest.TestCase, code: int, out: str) -> None:
    case.assertEqual(code, 0, out)
    case.assertNotIn("tell your agent", out)
    case.assertEqual(next_lines(out), [], out)


class ApprovePrNoNextAC04Test(pr_sync.ImportCase):
    """GUARD-HINT-AC04 (review F2): `specone approve --pr` text is unchanged."""

    def test_GUARD_HINT_AC04_approve_pr_prints_no_next(self) -> None:
        argv = ["approve", pr_sync.SPEC, "--pr", str(pr_sync.PR), "--root", str(self.root)]
        code, out, err = run_cli(argv)
        assert_no_next(self, code, out + err)


class BaselineNoNextAC04Test(legacy.BaselineCase):
    """GUARD-HINT-AC04 (review F2): `specone approve --baseline` text is unchanged."""

    def test_GUARD_HINT_AC04_approve_baseline_prints_no_next(self) -> None:
        root = self.project()
        code, out, err = self.text(root, "approve", "--baseline", legacy.A, "--by", legacy.OWNER)
        assert_no_next(self, code, out + err)


class AuditWaiveNoNextAC04Test(waiver.WaiveCase):
    """GUARD-HINT-AC04 (review F2): `specone audit waive` text is unchanged."""

    def test_GUARD_HINT_AC04_audit_waive_prints_no_next(self) -> None:
        code, out, _after = self.waive("waive", waiver.NEW_ID, "--reason", "r", "--by", "Dev")
        assert_no_next(self, code, out)


if __name__ == "__main__":
    unittest.main()
