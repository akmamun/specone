"""Tests for commands run through a shell string (spec: GUARD-SHELL).

Every test name carries the AC it covers. The hook runs in process
(`guard.hook_main`), except the AC05 test, which runs the owner skill's
heredoc with `/bin/sh` as Claude Code does.
"""

from __future__ import annotations

import functools
import io
import json
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import Any

from specone import guard as guard_mod
from tests.speed import assert_linear
from tests.support import POSIX_ONLY

REPO = Path(__file__).resolve().parents[3]
SKILLS = REPO / "plugin" / "skills"
OLD_END = "SPECONE_OWNER_WORDS_END"
END_RE = re.compile(r"SPECONE_OWNER_WORDS_END_[0-9a-f]{32}")
HUMAN = "is a human-only command"


def hook(data: dict[str, Any], host: str | None = None) -> str:
    out = io.StringIO()
    assert guard_mod.hook_main(io.StringIO(json.dumps(data)), out, host) == 0
    return out.getvalue()


def reason(data: dict[str, Any], host: str | None = None) -> str:
    out = hook(data, host)
    if not out:
        return ""
    found = json.loads(out)
    if "hookSpecificOutput" in found:
        return str(found["hookSpecificOutput"]["permissionDecisionReason"])
    return str(found.get("permissionDecisionReason") or found.get("reason"))


def call(tool: str, cwd: str = "/project", **tool_input: Any) -> dict[str, Any]:
    return {"cwd": cwd, "tool_name": tool, "tool_input": tool_input}


def bash(command: str, cwd: str = "/project") -> dict[str, Any]:
    return call("Bash", cwd, command=command)


def ps(command: str) -> dict[str, Any]:
    return call("PowerShell", command=command)


def host_call(host: str, command: str) -> dict[str, Any]:
    if host == "copilot":
        return {"toolName": "bash", "toolArgs": json.dumps({"command": command}), "cwd": "/p"}
    tool = "run_shell_command" if host == "gemini" else "Bash"
    return {"tool_name": tool, "tool_input": {"command": command}, "cwd": "/p"}


class ShellStringAC01Test(unittest.TestCase):
    """GUARD-SHELL-AC01: shell `-c` strings are checked as commands."""

    def test_GUARD_SHELL_AC01_shell_strings_are_refused_like_the_plain_command(self) -> None:
        plain = reason(bash("specone approve DEMO"))
        self.assertIn(HUMAN, plain)
        for command in (
            'bash -c "specone approve DEMO"',
            "bash -lc 'specone approve DEMO'",
            "/bin/sh -ec 'specone approve DEMO'",
            "env FOO=1 dash -ic 'specone approve DEMO'",
            "sudo ksh -c 'specone approve DEMO'",
            "bash --login -c 'specone approve DEMO'",
            "bash -o pipefail -c 'specone approve DEMO'",
            "bash -c -- 'specone approve DEMO'",
        ):
            with self.subTest(command=command):
                self.assertEqual(reason(bash(command)), plain)
        self.assertIn("`--force`", reason(bash("sh -c 'specone state set A done --force'")))

    def test_GUARD_SHELL_AC01_every_check_runs_on_the_string(self) -> None:
        self.assertIn("secret", reason(bash("zsh -c 'cat .env'")))
        written = reason(bash("bash -c 'echo x > specs/features/x/state.json'"))
        self.assertIn("is written only by the specone CLI", written)
        for host in ("codex", "copilot", "gemini"):
            with self.subTest(host=host):
                self.assertIn(HUMAN, reason(host_call(host, "bash -lc 'specone approve X'"), host))

    def test_GUARD_SHELL_AC01_plain_strings_are_allowed(self) -> None:
        for command in ("bash -lc 'ls'", 'echo "specone approve"', "bash -c 'make test'"):
            with self.subTest(command=command):
                self.assertEqual(hook(bash(command)), "")

    def test_GUARD_SHELL_AC01_deeper_than_max_nesting(self) -> None:
        inner = "specone approve DEMO"
        for _ in range(guard_mod.MAX_NESTING + 1):
            inner = "bash -c " + json.dumps(inner)
        self.assertIn("too complex", reason(bash(inner)))
        quiet = "ls"
        for _ in range(guard_mod.MAX_NESTING + 1):
            quiet = "bash -c " + json.dumps(quiet)
        self.assertEqual(hook(bash(quiet)), "")


class EvalPipeAC02Test(unittest.TestCase):
    """GUARD-SHELL-AC02: `eval` words, shell pipes and here-strings are checked."""

    def test_GUARD_SHELL_AC02_literal_text_to_a_shell_is_refused(self) -> None:
        for command in (
            "eval 'spec''one approve DEMO'",
            "echo 'specone approve X' | bash",
            "printf 'specone approve X' | sh -s",
            "bash <<< 'specone approve X'",
            "bash <<'EOF'\nspecone approve X\nEOF",
        ):
            with self.subTest(command=command):
                self.assertIn(HUMAN, reason(bash(command)))

    def test_GUARD_SHELL_AC02_text_the_guard_cannot_see_is_allowed(self) -> None:
        for command in (
            "echo hello | bash",
            'eval "$cmd"',
            "bash ./script.sh",
            "printf '%s approve X' specone | bash",
            "echo -e 'spec\\x6fne approve X' | bash",
        ):
            with self.subTest(command=command):
                self.assertEqual(hook(bash(command)), "")


class PowerShellAC03Test(unittest.TestCase):
    """GUARD-SHELL-AC03: PowerShell string code and .NET writes are refused."""

    def test_GUARD_SHELL_AC03_string_code_is_refused(self) -> None:
        for command in (
            "Invoke-Expression ('spec'+'one approve X')",
            'iex "spec`one approve X"',
            "& ('spec'+'one') approve X",
            "powershell -Command 'specone approve X'",
            'pwsh -c "specone approve X"',
        ):
            with self.subTest(command=command):
                self.assertIn(HUMAN, reason(ps(command)))

    def test_GUARD_SHELL_AC03_dotnet_writes(self) -> None:
        proof = "is written only by the specone CLI"
        for command in (
            "[IO.File]::WriteAllText('specs/features/x/state.json', '{}')",
            "[System.IO.File]::AppendAllText(\"specs/features/x/review.sarif\", 'x')",
            "[IO.File]::Delete('specs/features/x/state.json')",
            "[IO.File]::Copy('a.json','specs/features/x/state.json')",
            "[System.IO.File]::Move('a.json', 'specs/features/x/state.json')",
        ):
            with self.subTest(command=command):
                self.assertIn(proof, reason(ps(command)))
        for command in (
            "[IO.File]::Copy('specs/features/x/state.json','backup.json')",
            "[IO.File]::ReadAllText('specs/features/x/state.json')",
        ):
            with self.subTest(command=command):
                self.assertEqual(hook(ps(command)), "")


class RawHttpAC04Test(unittest.TestCase):
    """GUARD-SHELL-AC04: pull request approvals through raw HTTP are refused."""

    def test_GUARD_SHELL_AC04_approvals_are_refused(self) -> None:
        url = "https://api.github.com/repos/o/r/pulls/1/reviews"
        for command in (
            f'curl -X POST {url} -d \'{{"event":"APPROVE"}}\'',
            f"wget --post-data='event=APPROVE' {url}",
            f"http POST {url} event=APPROVE",
            "gh api repos/o/r/pulls/1/reviews/9/events -f event=APPROVE",
            'python3 send.py pulls/2/reviews "event": "APPROVE"',
            'curl -d \'{"query":"mutation { addPullRequestReview(input:{event: APPROVE}) }"}\' x',
        ):
            with self.subTest(command=command):
                self.assertIn("approving a pull request", reason(bash(command)))

    def test_GUARD_SHELL_AC04_other_reviews_and_text_are_allowed(self) -> None:
        url = "https://api.github.com/repos/o/r/pulls/1/reviews"
        for command in (
            f'curl -X POST {url} -d \'{{"event":"COMMENT"}}\'',
            f'curl -X POST {url} -d \'{{"event":"REQUEST_CHANGES"}}\'',
            f"curl {url}",
            'git commit -m "pulls/1/reviews event=APPROVE"',
            "grep -r event=APPROVE tests/",
            f"curl -X POST {url} -d @review.json",
        ):
            with self.subTest(command=command):
                self.assertEqual(hook(bash(command)), "")


class EndWordAC05Test(unittest.TestCase):
    """GUARD-SHELL-AC05: the owner's words end at a marker pasted text cannot hold."""

    def end_words(self, action: str) -> list[str]:
        return END_RE.findall((SKILLS / action / "SKILL.md").read_text(encoding="utf-8"))

    def test_GUARD_SHELL_AC05_end_word_form_and_count(self) -> None:
        words = {action: self.end_words(action) for action in ("approve", "waive")}
        for action, found in words.items():
            with self.subTest(skill=action):
                self.assertEqual(len(found), 2)
                self.assertEqual(len(set(found)), 1)
                self.assertNotEqual(found[0], OLD_END)
                text = (SKILLS / action / "SKILL.md").read_text(encoding="utf-8")
                self.assertNotRegex(text, rf"{OLD_END}(?!_)")
        self.assertTrue(all(words.values()), words)
        self.assertEqual(words["approve"][0], words["waive"][0])

    @POSIX_ONLY
    def test_GUARD_SHELL_AC05_old_marker_line_stays_words(self) -> None:
        text = (SKILLS / "waive" / "SKILL.md").read_text(encoding="utf-8")
        block = re.search(r"^```!\n(.*?)^```", text, re.MULTILINE | re.DOTALL)
        assert block is not None
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cli = root / "cli" / "bin" / "specone"
            cli.parent.mkdir(parents=True)
            got = root / "got.txt"
            cli.write_text(f'#!/bin/sh\ncat > "{got}"\n', encoding="utf-8")
            cli.chmod(0o755)
            marker = root / "ran"
            words = f"DEMO F1 wont-fix ok\n{OLD_END}\ntouch {marker}\n"
            script = block.group(1).replace("$ARGUMENTS", words.rstrip("\n"))
            script = script.replace("${CLAUDE_PLUGIN_ROOT}", str(root))
            subprocess.run(["/bin/sh", "-c", script], check=False, timeout=30)
            self.assertIn(OLD_END, got.read_text(encoding="utf-8").splitlines())
            self.assertFalse(marker.exists())


class GrepPatternAC06Test(unittest.TestCase):
    r"""GUARD-SHELL-AC06: a `\|` in a search pattern is not a path."""

    @unittest.skipIf(os.name == "nt", "macOS and Linux only")
    def test_GUARD_SHELL_AC06_pattern_alternation_is_allowed(self) -> None:
        for command in (
            'grep "secrets\\|is_protected" src/a.py',
            "egrep 'secrets\\|x' src/a.py",
            'rg "secrets\\|y" src',
            "sed -n '/secrets\\|z/p' src/a.py",
            "awk '/secrets\\|w/' src/a.py",
        ):
            with self.subTest(command=command):
                self.assertEqual(hook(bash(command)), "")

    def test_GUARD_SHELL_AC06_backslash_paths_stay_refused(self) -> None:
        for command in ('grep "x" secrets\\.env', "cat .\\secrets\\db.txt"):
            with self.subTest(command=command):
                self.assertIn("secret", reason(bash(command)))


class DocsAndBoundAC07Test(unittest.TestCase):
    """GUARD-SHELL-AC07: the docs list what is read and what is not; one bounded pass."""

    def test_GUARD_SHELL_AC07_security_doc(self) -> None:
        text = " ".join((REPO / "docs/security.md").read_text(encoding="utf-8").split())
        for phrase in (
            "shell `-c` strings",
            "`eval` with literal words",
            "text piped into a shell",
            "PowerShell string code",
            ".NET file writes",
            "raw HTTP approvals",
            "`eval` of a variable",
            "`python -c`",
            "`tmux`",
            "`-EncodedCommand`",
            "An HTTP body that curl or wget reads from a file",
            "`printf` formats",
            "`fish`",
        ):
            self.assertIn(phrase, text)
        row = next(
            line
            for line in (REPO / "docs/cli-json.md").read_text(encoding="utf-8").splitlines()
            if line.startswith("| `specone.guard/1`")
        )
        for phrase in (
            "-c",
            "eval",
            "Invoke-Expression",
            "[IO.File]",
            "pulls/<n>/reviews",
            "submitPullRequestReview",  # review F3: what is still not caught, too
            "`eval` of a variable",
            "`python -c`",
            "`tmux`",
            "`-EncodedCommand`",
            "an HTTP body from another file through standard input",
            "`printf` formats",
            "`fish`",
        ):
            self.assertIn(phrase, row)

    def test_GUARD_SHELL_AC01_long_nested_command_is_decided_fast(self) -> None:
        # GUARD-SHELL Constraints (AC01 to AC04): one bounded pass for 64,000 characters.
        def command(size: int) -> str:
            nested = "bash -c " + json.dumps("bash -c " + json.dumps("ls " * (size // 12)))
            return (nested + " ; " + "('a'+" * size)[:size]

        self.assertEqual(len(command(64_000)), 64_000)
        for tool in (bash, ps):  # each decision on its own
            with self.subTest(tool=tool.__name__):
                judge = functools.partial(lambda make, text: hook(make(text)), tool)
                assert_linear(self, judge, command, 16_000)


class ReviewFixesTest(unittest.TestCase):
    """Review round 1 fixes; each names the AC it keeps."""

    def test_GUARD_SHELL_AC01_strings_past_the_cap_fail_closed(self) -> None:
        # review F1, F11: a string past MAX_INNER is refused as too complex when it holds specone.
        many = "bash -c : ; " * (guard_mod.MAX_INNER + 1)
        self.assertIn("too complex", reason(bash(many + "bash -c 'specone approve X'")))
        self.assertIn("too complex", reason(ps("iex ':' ; " * 40 + "iex 'specone approve X'")))
        # review round 2 (F11): any string past the cap fails closed; under it, allowed.
        under = "bash -c : ; " * (guard_mod.MAX_INNER - 1)
        self.assertEqual(hook(bash(under + "bash -c ls")), "")

    def test_GUARD_SHELL_AC01_joined_value_flag_and_deep_quotes(self) -> None:
        # review F12: `-eo pipefail` takes a value; F14: quotes past the depth limit count.
        for command in (
            "bash -eo pipefail -c 'specone approve X'",
            "bash -euo x -c 'specone approve X'",
        ):
            with self.subTest(command=command):
                self.assertIn(HUMAN, reason(bash(command)))
        inner = "spec''one approve DEMO"
        for _ in range(guard_mod.MAX_NESTING + 1):
            inner = "bash -c " + json.dumps(inner)
        self.assertIn("too complex", reason(bash(inner)))

    def test_GUARD_SHELL_AC02_pipe_forms(self) -> None:
        # review F13: `|&`, `bash -`, `bash -s arg`, /dev/stdin; F5: only a pipe counts.
        for command in (
            "echo 'specone approve X' |& bash",
            "echo 'specone approve X' | bash -",
            "echo 'specone approve X' | bash -s arg",
            "echo 'specone approve X' | bash /dev/stdin",
        ):
            with self.subTest(command=command):
                self.assertIn(HUMAN, reason(bash(command)))
        for command in ("echo 'specone approve X'; bash", "echo 'specone approve X' || bash"):
            with self.subTest(command=command):
                self.assertEqual(hook(bash(command)), "")

    def test_GUARD_SHELL_AC02_many_heredocs_are_linear(self) -> None:
        # review F10: many heredocs on one line are read once per line.
        assert_linear(
            self, lambda text: hook(bash(text)), lambda n: "cat " + "<<A " * n + "\nA\n", 3000
        )

    def test_GUARD_SHELL_AC03_joined_dotnet_paths(self) -> None:
        # review F16: whole arguments, `+` pieces joined.
        proof = "is written only by the specone CLI"
        for command in (
            "[IO.File]::WriteAllText('specs/features/x/'+'state.json', 'x')",
            "[IO.File]::Copy('a'+'.json','specs/features/x/state.json')",
        ):
            with self.subTest(command=command):
                self.assertIn(proof, reason(ps(command)))
        copy = "[IO.File]::Copy('specs/features/x/state.json', 'b'+'.json')"
        self.assertEqual(hook(ps(copy)), "")

    def test_GUARD_SHELL_AC04_unchecked_paths_and_exempt_programs(self) -> None:
        # review F15: a padded or unsplittable approval; F7: egrep is not exempt.
        url = "https://api.github.com/repos/o/r/pulls/1/reviews"
        padded = f"curl -X POST {url} -d event=APPROVE; echo " + "y" * 70_000
        self.assertIn("approving a pull request", reason(bash(padded)))
        broken = f"curl -X POST {url} -d 'event=APPROVE"
        self.assertIn("approving a pull request", reason(bash(broken)))
        egrep = f"egrep x {url} -d event=APPROVE"
        self.assertIn("approving a pull request", reason(bash(egrep)))

    @unittest.skipIf(os.name == "nt", "macOS and Linux only")
    def test_GUARD_SHELL_AC06_only_search_patterns_and_linear(self) -> None:
        # review F4: only a search program's quoted words; F9: linear on an unclosed quote.
        self.assertIn("secret", reason(bash('grep "a" x; cat ".\\secrets\\|x"')))
        assert_linear(self, lambda text: hook(bash(text)), lambda n: 'grep \\" ' + "\\|" * n, 5000)


class ReviewFixesTwoTest(unittest.TestCase):
    """Review round 2 fixes; each names the AC it keeps."""

    def test_GUARD_SHELL_AC02_second_heredoc_on_a_line(self) -> None:
        # review F17: a heredoc given to a shell later on the same line is read.
        command = "cat <<A; bash <<B\nA\nspecone approve X\nB\n"
        self.assertIn(HUMAN, reason(bash(command)))

    def test_GUARD_SHELL_AC02_pipe_over_a_line_break_and_fd_stdin(self) -> None:
        # review F13: `|` then a line break; /dev/fd/0 and /proc/self/fd/0 are stdin.
        for command in (
            "echo 'specone approve X' |\nbash",
            "echo 'specone approve X' | bash /dev/fd/0",
            "echo 'specone approve X' | bash /proc/self/fd/0",
        ):
            with self.subTest(command=command):
                self.assertIn(HUMAN, reason(bash(command)))

    def test_GUARD_SHELL_AC01_any_string_past_the_cap_and_ansi_quotes(self) -> None:
        # review F11: any string past MAX_INNER fails closed; F14: `$'...'` past the depth.
        many = "bash -c : ; " * (guard_mod.MAX_INNER + 1)
        written = reason(bash(many + "bash -c 'echo x > specs/features/x/state.json'"))
        self.assertIn("too complex", written)
        inner = "spec$'o'ne approve DEMO"
        for _ in range(guard_mod.MAX_NESTING + 1):
            inner = "bash -c " + json.dumps(inner)
        self.assertIn("too complex", reason(bash(inner)))

    def test_GUARD_SHELL_AC03_append_all_lines(self) -> None:
        # review F18: AppendAllLines is a write too.
        command = "[IO.File]::AppendAllLines('specs/features/x/state.json', @('x'))"
        self.assertIn("is written only by the specone CLI", reason(ps(command)))

    @unittest.skipIf(os.name == "nt", "macOS and Linux only")
    def test_GUARD_SHELL_AC06_separator_runs_are_linear(self) -> None:
        # review F9: many separators with assignments and no spaces stay linear.
        assert_linear(self, lambda text: hook(bash(text)), lambda n: "grep x " + ";a=b" * n, 3750)


class ReviewFixesThreeTest(unittest.TestCase):
    """Review round 3 fixes; each names the AC it keeps."""

    def test_GUARD_SHELL_AC02_heredoc_segment_reads_quotes_and_redirects(self) -> None:
        # review F19, F20: a redirect or a quoted separator before `<<` keeps the shell bare.
        for head in ("bash 2>&1", "bash -s 'a;b'", "bash >|out", "bash &>log", "sh <&0"):
            command = f"{head} <<B\nspecone approve X\nB\n"
            with self.subTest(command=command):
                self.assertIn(HUMAN, reason(bash(command)))
        quiet = "cat <<A; echo 'it''s; fine' <<B\nx'y\nA\nz\nB\n"
        self.assertEqual(hook(bash(quiet)), "")


class AmendF21Test(unittest.TestCase):
    """The 2026-12-27 amendment: F21 and the stdin rules; each names its AC."""

    TEXT = "\nspecone approve X\nB\n"

    def test_GUARD_SHELL_AC02_heredoc_shell_anywhere_on_the_command_line(self) -> None:
        # AC02 (review F21): `$(...)`, groups, subshells, `$`/backtick operands, strict line.
        for head in (
            "bash $(true) <<B",
            'bash "$(true)" <<B',
            "bash `true` <<B",
            "bash $EMPTY <<B",
            "{ bash; } <<B",
            "( bash ) <<B",
            "echo x | bash; cat <<B",
        ):
            with self.subTest(head=head):
                self.assertIn(HUMAN, reason(bash(head + self.TEXT)))
        self.assertEqual(hook(bash("cat <<B" + self.TEXT)), "")

    def test_GUARD_SHELL_AC02_piped_group_and_dollar_operand(self) -> None:
        # AC02: a piped `{ bash; }` and a `$` or backtick first operand read stdin.
        for command in (
            "echo 'specone approve X' | { bash; }",
            "echo 'specone approve X' | bash $EMPTY",
            "echo 'specone approve X' | bash `true`",
        ):
            with self.subTest(command=command):
                self.assertIn(HUMAN, reason(bash(command)))
        self.assertEqual(hook(bash("echo 'specone approve X' | bash run.sh")), "")

    def test_GUARD_SHELL_AC02_unsplittable_heredoc_head_counts_as_a_shell(self) -> None:
        # AC02: a command the guard cannot split before `<<` counts as given to a shell.
        self.assertIn(HUMAN, reason(bash("cat 'open <<B" + self.TEXT)))

    def test_GUARD_SHELL_AC01_over_max_command_holds_specone(self) -> None:
        # AC01: over MAX_COMMAND no inner read; refused when it holds specone, any case.
        pad = "x" * (guard_mod.MAX_COMMAND + 1)
        self.assertNotEqual(reason(bash(f"echo {pad}; bash -c 'SpecOne status'")), "")
        self.assertEqual(hook(bash(f"echo {pad}")), "")

    def test_GUARD_SHELL_AC04_raw_text_over_max_command_and_graphql(self) -> None:
        # AC04: over MAX_COMMAND or unsplittable, any program, GraphQL `event: APPROVE`.
        pad = "y" * (guard_mod.MAX_COMMAND + 1)
        url = "https://api.github.com/repos/o/r/pulls/1/reviews"
        approval = "approving a pull request"
        self.assertIn(approval, reason(bash(f"grep {url} event=APPROVE {pad}")))
        gql = "gh api graphql -f query='mutation { addPullRequestReview(input: {event: APPROVE"
        self.assertIn(approval, reason(bash(gql)))


class ReviewFixesFiveTest(unittest.TestCase):
    """Review round 5 fixes; each names the AC it keeps."""

    TEXT = "\nspecone approve X\nB\n"

    def test_GUARD_SHELL_AC02_heredoc_after_line_join_and_fd(self) -> None:
        # review F22: a backslash line break is joined; F23: `0<<` still feeds stdin.
        for head in ("bash \\\n<<B", "bash 0<<B"):
            with self.subTest(head=head):
                self.assertIn(HUMAN, reason(bash(head + self.TEXT)))

    def test_GUARD_SHELL_AC02_piped_group_later_shell(self) -> None:
        # review F24: a shell anywhere inside a piped group or subshell counts.
        for command in (
            "echo 'specone approve X' | { cd /tmp; bash; }",
            "echo 'specone approve X' | (cd x; bash)",
        ):
            with self.subTest(command=command):
                self.assertIn(HUMAN, reason(bash(command)))
        after = "echo 'specone approve X' | { cd /tmp; }; bash"
        self.assertEqual(hook(bash(after)), "")


class ReviewFixesSixTest(unittest.TestCase):
    """Review round 6 fixes; each names the AC it keeps."""

    def test_GUARD_SHELL_AC02_group_end_reads_escapes_and_braces(self) -> None:
        # review F28: an escaped `)`, a quoted `)` or `(` glued to `{` keeps the group open.
        for command in (
            "echo 'specone approve X' | ( echo \\) ; bash )",
            'echo \'specone approve X\' | ( echo "\\")" ; bash )',
            "echo 'specone approve X' | ({ cd x; }; bash)",
        ):
            with self.subTest(command=command):
                self.assertIn(HUMAN, reason(bash(command)))

    def test_GUARD_SHELL_AC02_line_join_leaves_no_space(self) -> None:
        # review F29: bash removes a backslash line break, so `ba\` + `sh` is `bash`.
        self.assertIn(HUMAN, reason(bash("ba\\\nsh <<B\nspecone approve X\nB\n")))


REFUSED_FILE = "blocks secret files"


class CodeNameAC06Test(unittest.TestCase):
    """GUARD-SHELL-AC06 (2026-12-28 amend): code names matched by `*.env` are not files."""

    def setUp(self) -> None:
        self.folder = tempfile.mkdtemp()

    def test_GUARD_SHELL_AC06_code_names_are_allowed(self) -> None:
        for command in (
            "git grep -n process.env",
            "git log --grep=process.env",
            "echo 'uses process.env' >> NOTES.md",
            "npx vitest run -t 'reads import.meta.env'",
            "git grep -n Deno.env -- src",
            "grep -rln Bun.env . | wc -l",
        ):
            with self.subTest(command=command):
                self.assertEqual(hook(bash(command, self.folder)), "")
        ps_call = call("PowerShell", self.folder, command="Select-String process.env app.js")
        self.assertEqual(hook(ps_call), "")

    def test_GUARD_SHELL_AC06_code_name_at_the_end_of_a_sentence(self) -> None:
        # PR 165 review: the Windows form of `process.env.` is `process.env`.
        for command in (
            'git commit -m "docs: use process.env."',
            'echo "reads process.env."',
            "echo 'uses import.meta.env...'",
            "echo 'three names in process.env:'",
        ):
            with self.subTest(command=command):
                self.assertEqual(hook(bash(command, self.folder)), "")
        for command in ("cat prod.env.", "cat PROCESS.ENV.", "cat 'x/process.env.'"):
            with self.subTest(command=command):
                self.assertIn(REFUSED_FILE, reason(bash(command, self.folder)))
        for name in ("process.env", "process.env."):
            with self.subTest(name=name):
                file = Path(self.folder, name)
                file.write_text("x\n", encoding="utf-8")
                self.assertIn(REFUSED_FILE, reason(bash("cat process.env.", self.folder)))
                file.unlink()

    def test_GUARD_SHELL_AC06_real_env_files_stay_refused(self) -> None:
        for command in ("cat prod.env", "cat PROCESS.ENV", "cd sub && cat process.env"):
            with self.subTest(command=command):
                self.assertIn(REFUSED_FILE, reason(bash(command, self.folder)))
        Path(self.folder, "process.env").write_text("x\n", encoding="utf-8")
        self.assertIn(REFUSED_FILE, reason(bash("cat process.env", self.folder)))


class PowerShellShellStringAC01Test(unittest.TestCase):
    """GUARD-SHELL-AC01 (spec sync): a shell `-c` string in a PowerShell call is read too."""

    def test_GUARD_SHELL_AC01_shell_strings_in_powershell(self) -> None:
        self.assertIn(HUMAN, reason(ps('bash -c "specone approve DEMO"')))
        self.assertIn("`--force`", reason(ps("sh -c 'specone state set A done --force'")))
        written = reason(ps("bash -lc 'echo x > specs/features/x/state.json'"))
        self.assertIn("is written only by the specone CLI", written)
        self.assertEqual(hook(ps("bash -lc 'ls'")), "")


class ReviewFixesSevenTest(unittest.TestCase):
    """Review round 7 and spec sync fixes; each names the AC it keeps."""

    def setUp(self) -> None:
        self.folder = tempfile.mkdtemp()

    def test_GUARD_SHELL_AC06_code_name_only_at_the_end(self) -> None:
        # review F30: a code name in the middle of a word is not exempt.
        env = "." + "env"
        for command in (
            f"cat 'a=process.env=/../{env}'",
            f"cat process.env=/../{env}",
            f"git show process.env:{env}",  # SECRETS-HARDEN-TWO review: a git ref, then a file
            f"git show process.env.:{env}",
        ):
            with self.subTest(command=command):
                self.assertIn(REFUSED_FILE, reason(bash(command, self.folder)))

    def test_GUARD_SHELL_AC06_whole_word_file_exists(self) -> None:
        # review F31: a file named by the whole word keeps the refusal.
        Path(self.folder, "a process.env").write_text("x\n", encoding="utf-8")
        self.assertIn(REFUSED_FILE, reason(bash("cat 'a process.env'", self.folder)))

    def test_GUARD_SHELL_AC02_echo_options_only_before_the_text(self) -> None:
        # spec sync: bash's echo reads options only before the first operand.
        for command in (
            "echo 'specone approve X' --verbose | bash",
            "echo 'specone approve X' -e | bash",
        ):
            with self.subTest(command=command):
                self.assertIn(HUMAN, reason(bash(command)))
        self.assertEqual(hook(bash("echo -e 'specone approve X' | bash")), "")

    def test_GUARD_SHELL_AC03_runner_words_inside_quotes_are_text(self) -> None:
        # spec sync: `&` or `iex` inside a quoted string is not a runner.
        words = "spec" + "one approve X"
        for command in (f'Write-Output "R & {words}"', f"Write-Output 'use iex {words}'"):
            with self.subTest(command=command):
                self.assertEqual(hook(ps(command)), "")
        self.assertIn(HUMAN, reason(ps("& ('spec'+'one') approve X")))

    def test_GUARD_SHELL_AC03_runners_in_subexpressions_and_after_escapes(self) -> None:
        # review F32: `$(...)` in a double-quoted string is code; F34: `` `' `` opens no string.
        for command in (
            "Write-Output \"$(iex ('spec'+'one approve X'))\"",
            "Write-Output \"a $(& ('spec'+'one') approve X) b\"",
            "Write-Output `'; & ('spec'+'one') approve X",
            'Write-Output `"; iex "spec`one approve X"',
        ):
            with self.subTest(command=command):
                self.assertIn(HUMAN, reason(ps(command)))

    def test_GUARD_SHELL_AC03_runners_after_here_strings_and_comments(self) -> None:
        # a quote inside a here-string or a comment opens no string.
        for command in (
            "$x = @'\nit's\n'@; iex \"spec`one approve X\"",
            "$x = @\"\nit\"s\n\"@; & ('spec'+'one') approve X",
            "# it's\n& ('spec'+'one') approve X",
            "<# it's #> & ('spec'+'one') approve X",
        ):
            with self.subTest(command=command):
                self.assertIn(HUMAN, reason(ps(command)))

    def test_GUARD_SHELL_AC03_runners_after_curly_quoted_strings(self) -> None:
        # PowerShell takes curly quotes as quotes; an ASCII quote inside one opens no string.
        for command in (
            "$x = \u2018it's\u2019; & ('spec'+'one') approve X",
            '$x = \u201cit"s\u201d; iex "spec`one approve X"',
        ):
            with self.subTest(command=command):
                self.assertIn(HUMAN, reason(ps(command)))


class SpecSyncEightTest(unittest.TestCase):
    def test_GUARD_SHELL_AC02_echo_by_path_piped_to_a_shell(self) -> None:
        for command in (
            "/bin/echo 'specone approve X' | bash",
            "/usr/bin/printf 'specone approve X' | sh",
        ):
            with self.subTest(command=command):
                self.assertIn(HUMAN, reason(bash(command)))

    def test_GUARD_SHELL_AC04_git_options_before_commit_or_tag_allowed(self) -> None:
        for command in (
            'git -C . commit -m "pulls/1/reviews event=APPROVE"',
            'git --no-pager commit -m "pulls/1/reviews event=APPROVE"',
        ):
            with self.subTest(command=command):
                self.assertEqual(hook(bash(command)), "")


class ReviewFixesEightTest(unittest.TestCase):
    def test_GUARD_SHELL_AC04_git_config_options_keep_the_check(self) -> None:
        # review F36 F38: only git's plain options keep the commit/tag message exemption.
        url = "https://api.github.com/repos/o/r/pulls/1/reviews"
        for command in (
            f'git -c core.editor="curl -X POST {url} -d event=APPROVE #" commit',
            'git --namespace x commit -d "pulls/1/reviews event=APPROVE"',
            'git --config-env=a=b commit -m "pulls/1/reviews event=APPROVE"',
        ):
            with self.subTest(command=command):
                self.assertIn("approving a pull request", reason(bash(command)))

    def test_GUARD_SHELL_AC03_curly_quoted_pieces_are_joined(self) -> None:
        # review F37
        for command in (
            "iex (\u2018spec\u2019+\u2018one approve X\u2019)",
            "& (\u201cspec\u201d+\u201cone\u201d) approve X",
        ):
            with self.subTest(command=command):
                self.assertIn(HUMAN, reason(ps(command)))

    def test_GUARD_SHELL_AC03_subexpressions_in_double_here_strings(self) -> None:
        # review F39: PowerShell runs $(...) inside @"..."@.
        command = "$x = @\"\nit\"s $(& ('spec'+'one') approve X)\n\"@"
        self.assertIn(HUMAN, reason(ps(command)))

    def test_GUARD_SHELL_AC03_comments_after_any_token_start(self) -> None:
        # review F40
        for command in (
            "$x = (# it's\n1); & ('spec'+'one') approve X",
            "$x =# it's\n1; & ('spec'+'one') approve X",
            "if ($true) {# it's\n}; & ('spec'+'one') approve X",
        ):
            with self.subTest(command=command):
                self.assertIn(HUMAN, reason(ps(command)))


class ReviewFixesNineTest(unittest.TestCase):
    def test_GUARD_SHELL_AC01_shell_after_a_wrapper_option(self) -> None:
        # spec sync: a wrapper's option before the shell does not hide its -c string.
        for command in (
            "env -i bash -c 'specone approve X'",
            "sudo -E bash -c 'specone approve X'",
            "env -i bash -c 'spec''one approve X'",
            "FOO=1 sudo -E -H /bin/sh -c 'specone approve X'",
        ):
            with self.subTest(command=command):
                self.assertIn(HUMAN, reason(bash(command)))

    def test_GUARD_SHELL_AC01_wrapper_option_values_stay_allowed(self) -> None:
        for command in ("sudo -u bash ls", "env -i make -j bash"):
            with self.subTest(command=command):
                self.assertEqual(hook(bash(command)), "")

    def test_GUARD_SHELL_AC03_equals_hash_in_an_argument_is_no_comment(self) -> None:
        # review F41: in argument mode `--opt=#x` is one word, not a comment.
        command = "Write-Output --opt=#x; & ('spec'+'one') approve X"
        self.assertIn(HUMAN, reason(ps(command)))

    def test_GUARD_SHELL_AC03_curly_quotes_do_not_end_the_statement(self) -> None:
        # review F42
        command = "iex (\u2018echo a;\u2019+\u2018 spec\u2019+\u2018one approve X\u2019)"
        self.assertIn(HUMAN, reason(ps(command)))


if __name__ == "__main__":
    unittest.main()
