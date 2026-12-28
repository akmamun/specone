"""Tests for PowerShell `=#` and chained `!` hints (spec: GUARD-HINT).

Every test names the AC it covers. The guard runs in process through the
helpers of `tests.test_guard_shell`.
"""

from __future__ import annotations

import unittest

from tests.test_guard_shell import bash, host_call, ps, reason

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


if __name__ == "__main__":
    unittest.main()
