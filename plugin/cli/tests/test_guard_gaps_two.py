"""Tests for the guard gaps of the v0.31 command check (spec: GUARD-GAPS-TWO).

Every test name carries the AC it covers. The hook runs in process
(`guard.hook_main` and `cli.main` with swapped streams), so no test spawns a
subprocess.
"""

from __future__ import annotations

import io
import json
import sys
import unittest
from typing import Any
from unittest import mock

from tests.schema_check import check, load_schema


def payload(tool: str, **tool_input: Any) -> dict[str, Any]:
    """A PreToolUse payload for one tool call in `/project`."""
    return {
        "hook_event_name": "PreToolUse",
        "cwd": "/project",
        "tool_name": tool,
        "tool_input": tool_input,
    }


def hook(data: Any) -> str:
    """Runs the bare hook on one payload (dict or raw text) and returns its stdout."""
    from specone.guard import hook_main

    out = io.StringIO()
    text = data if isinstance(data, str) else json.dumps(data)
    assert hook_main(io.StringIO(text), out) == 0
    return out.getvalue()


def reason(data: dict[str, Any]) -> str:
    """The deny reason the hook gives, or "" when it lets the call through."""
    out = hook(data)
    return json.loads(out)["hookSpecificOutput"]["permissionDecisionReason"] if out else ""


def bash(command: str) -> dict[str, Any]:
    return payload("Bash", command=command)


class ModuleFormTest(unittest.TestCase):
    """GUARD-GAPS-TWO-AC01: every module form that runs the CLI is read as specone."""

    def test_GUARD_GAPS_TWO_AC01_module_and_main_file_forms_are_refused(self) -> None:
        approve = reason(bash("specone approve A"))
        waive = reason(bash("specone findings waive A F1 --reason -"))
        cases = {
            "python3 -m specone.__main__ approve A": approve,
            "eval python3 -m specone.cli approve A": approve,
            "py -3 -m specone.cli approve A": approve,
            "python3 -Imspecone.__main__ findings waive A F1 --reason -": waive,
            "python3 plugin/cli/src/specone/__main__.py approve A": approve,
            "stdbuf -oL python3 Plugin/CLI/src/SPECONE/__MAIN__.PY approve A": approve,
        }
        for command, expected in cases.items():
            self.assertEqual(reason(bash(command)), expected, command)
        force = "python3 -m specone.__main__ state set A done --force --note -"
        self.assertIn("`--force` is a human-only command", reason(bash(force)), force)
        self.assertIn("`--force`", reason(bash("eval " + force)))

    def test_GUARD_GAPS_TWO_AC01_help_version_and_other_modules_are_allowed(self) -> None:
        for command in (
            "git commit -m specone.notes approve",  # review F2: no python before `-m`
            "python3 -m specone.__main__ --version",
            "python3 -m specone.__main__ approve --help",
            "python3 -m specone_review.cli",
            "python3 -m speconex approve",
        ):
            self.assertEqual(hook(bash(command)), "", command)


class ProofCaseTest(unittest.TestCase):
    """GUARD-GAPS-TWO-AC02: proof-file names match in any letter case."""

    def test_GUARD_GAPS_TWO_AC02_any_case_write_is_refused(self) -> None:
        cases = [
            payload("Write", file_path="specs/features/login/STATE.JSON", content="{}"),
            payload("NotebookEdit", notebook_path="specs/features/login/Review.SARIF"),
            bash("echo x > specs/features/login/State.Json"),
            bash("rm Specs/features/login/Review.Sarif"),
        ]
        for data in cases:
            self.assertIn("written only by the specone CLI", reason(data), data["tool_input"])

    def test_GUARD_GAPS_TWO_AC02_reads_and_other_names_are_allowed(self) -> None:
        for command in (
            "cat specs/features/login/STATE.JSON",
            "echo x > specs/features/login/state.json.bak",
            "rm specs/features/login/my-state.json",
        ):
            self.assertEqual(hook(bash(command)), "", command)


class WriteToolsTest(unittest.TestCase):
    """GUARD-GAPS-TWO-AC03: more file-writing tools are refused on proof files."""

    def test_GUARD_GAPS_TWO_AC03_extra_tools_are_refused(self) -> None:
        for command in (
            "dd if=/tmp/x of=specs/features/login/state.json",
            "truncate -s 0 specs/features/login/review.sarif",
            "ln -sf /tmp/x specs/features/login/state.json",
            "ln -s -t specs/features/login /tmp/state.json",
            "cd specs/features/login && ln -s /tmp/review.sarif",
            "rsync /tmp/state.json specs/features/login/",
            "rsync -t /tmp/state.json specs/features/login/",
            "git mv old.json specs/features/login/state.json",
            "git -C specs/features/login mv old.json state.json",
        ):
            self.assertIn("written only by the specone CLI", reason(bash(command)), command)

    def test_GUARD_GAPS_TWO_AC03_wrapped_and_upper_case_tools_are_refused(self) -> None:
        # Review F1: a wrapper or an upper-case tool name still writes the file.
        for command in (
            "sudo dd if=/tmp/x of=specs/features/login/state.json",
            "doas -u root rm specs/features/login/review.sarif",
            "env A=1 rm specs/features/login/state.json",
            "RM specs/features/login/state.json",
            "sudo CP /tmp/x specs/features/login/review.sarif",
        ):
            self.assertIn("written only by the specone CLI", reason(bash(command)), command)

    def test_GUARD_GAPS_TWO_AC03_same_tools_on_other_files_are_allowed(self) -> None:
        for command in (
            "dd if=specs/features/login/state.json of=/tmp/x",
            "rsync specs/features/login/state.json /tmp/",
            "git mv a.md b.md",
            "truncate -r specs/features/login/state.json /tmp/x",
        ):
            self.assertEqual(hook(bash(command)), "", command)


class GuardJsonTest(unittest.TestCase):
    """GUARD-GAPS-TWO-AC04: guard --json prints one document."""

    def run_json(self, stdin: str) -> tuple[int, Any]:
        from specone import cli

        out = io.StringIO()
        with (
            mock.patch.object(sys, "stdin", io.StringIO(stdin)),
            mock.patch.object(sys, "stdout", out),
        ):
            code = cli.main(["guard", "--json"])
        return code, json.loads(out.getvalue())  # one document, or this raises

    def test_GUARD_GAPS_TWO_AC04_one_document_for_each_input(self) -> None:
        schema = load_schema("guard-1")
        refused = bash("specone approve A")
        for stdin, expected in (
            (json.dumps(refused), json.loads(hook(refused))),
            (json.dumps(bash("ls")), None),
            ("", None),
            ("not json", None),
        ):
            code, doc = self.run_json(stdin)
            self.assertEqual(code, 0, stdin)
            self.assertEqual(check(doc, schema), [], stdin)
            self.assertEqual((doc["ok"], doc["decision"]), (True, expected), stdin)

    def test_GUARD_GAPS_TWO_AC04_bare_hook_prints_only_the_deny_object(self) -> None:
        from specone import cli

        for data, empty in ((bash("specone approve A"), False), (bash("ls"), True)):
            out = io.StringIO()
            stdin = io.StringIO(json.dumps(data))
            with mock.patch.object(sys, "stdin", stdin), mock.patch.object(sys, "stdout", out):
                self.assertEqual(cli.main(["guard"]), 0)
            text = out.getvalue()
            self.assertEqual(text == "", empty)
            if not empty:
                self.assertEqual(list(json.loads(text)), ["hookSpecificOutput"])


VARIABLE_REASON = "write the specone CLI path in full; the guard cannot read a shell variable"


class VariableCliTest(unittest.TestCase):
    """GUARD-GAPS-TWO-AC05: the CLI kept in a shell variable is refused."""

    def test_GUARD_GAPS_TWO_AC05_assigned_variable_run_is_refused(self) -> None:
        for command in (
            'P="/x/cli/bin/specone"; "$P" map',
            "export P=specone && $P next",
            "declare -x P=specone; ${P} status",
            'P=specone true; "${P}" map',
            'P=specone; eval "$P" map',
            "P=specone; stdbuf -oL $P next",
            'P=specone; stdbuf -o L "$P" map',
            'P=specone; x="$("$P" map)"',
            "P=specone eval \\$P map",
            'P=specone; sudo -E "$P"',
            'P=specone; sudo -u "$U" -E "$P" next',
            'P=specone; A=next; sudo -E "$P" "$A" X',
            'x="$("$P" map)"; P=specone; y="$("$P" map)"',  # review F16: each copy
        ):
            self.assertIn(VARIABLE_REASON, reason(bash(command)), command)

    def test_GUARD_GAPS_TWO_AC05_human_only_after_expansion_is_refused(self) -> None:
        cases = {
            '"$P" approve A': "approve",
            "${P} --root . findings waive A F1 --reason -": "findings waive",
            'eval "${P}" owner approve A': "owner",
            "stdbuf -oL $P state set A done --force": "--force",
            'P=specone; "$P" approve A': "approve",
            '"$P" approve A "unclosed': "approve",
            'set -- specone; "$1" approve A': "approve",
            '"${A[0]}" findings waive A F1': "findings waive",
            '"${1}" approve A "unclosed': "approve",
            'flock -w 5 /tmp/l "$P" approve A': "approve",
            'uv --directory x run "$P" approve A': "approve",
            'eval nohup "$P" approve A': "approve",
            'doas -u root "$P" approve A': "approve",
            'setsid -f "$P" approve A': "approve",
            'uv --directory x run --frozen "$P" approve A': "approve",
            'stdbuf -o L "$P" approve A': "approve",
            'sudo -u specone "$P" approve A': "approve",
            'uv run --with specone "$P" approve A': "approve",
            'sudo -u "$U" "$P" approve A': "approve",
            'timeout -s "$SIG" 5 "$P" approve A': "approve",
            'sudo -E "$P" approve A': "approve",
            # a global flag right after the variable, the spec ID in a variable too
            'stdbuf -oL "$P" --json approve "$ID"': "approve",
            'stdbuf -oL "$P" --root . --json approve "$ID"': "approve",
            'stdbuf -oL "$P" --root=. approve "$ID"': "approve",
            'sudo -E "$P" --json approve "$ID"': "approve",
            'env -i "$P" --json findings waive "$ID" F1': "findings waive",
            'ionice -c3 "$P" --root "$D" approve "$ID"': "approve",
            # another variable first, or `--` after the CLI variable
            'sudo -u "$U" -E "$P" approve "$ID"': "approve",
            'sudo -u "$U" -E "$P" --json approve "$ID"': "approve",
            'env -u "$X" -i "$P" findings waive "$ID" F1': "findings waive",
            'stdbuf -oL "$P" -- approve "$ID"': "approve",
            'stdbuf -oL "$P" -- findings --root "$D" waive "$ID" F1': "findings waive",
            'sudo -E specone --json findings --root "$D" waive "$ID" F1': "findings waive",
            'stdbuf -oL "$P" -- $"approve" A': "approve",
            'sudo -E specone $"approve" A': "approve",
            'sudo -u "$U" -E "$P" $"findings" --json $"waive" A F1': "findings waive",
        }
        for command, name in cases.items():
            got = reason(bash(command))
            self.assertIn(f"`{name}` is a human-only command", got, command)
            self.assertNotIn(VARIABLE_REASON, got, command)
        long_call = '"$P" approve A; echo ' + "x" * 64_001  # past the long-command limit
        self.assertIn("is a human-only command", reason(bash(long_call)))

    def test_GUARD_GAPS_TWO_AC05_other_variables_and_text_are_allowed(self) -> None:
        for command in (
            "P=specone",
            'SRC=plugin/cli/src/specone; pytest "$SRC"',
            'SRC=plugin/cli/src/specone; env -C "$SRC" "$PY" -m pytest',
            "PYTHONPATH=src python3 -m pytest",
            '"$P" next',
            '"$P" approve --help',
            '"$GIT" push --force',
            '"$NPM" install --force',
            'grep -rn "P=specone" docs',
            'git commit -m "P=specone"',
            'echo "$1" approve',
            "printf '%s' \"$@\" owner",
            'git push "$REMOTE" next --force',
            'P=x/specone.exe; "$P" map',
            'P=x/SPECONE; "$P" map',
            'P=plugin/cli/src/specone/; "$P" map',
            'P=specone "$P" map',
            'x="$("$P" map)"; P=specone',
            'stdbuf -oL "$TOOL" --json list "$ID"',
            'sudo -E "$P" --json next "$ID"',
            'sudo -u "$U" git log --json "$ID"',
            'env -i "$NPM" --root "$D" install',
            'sudo -u "$U" -E "$P" next "$ID"',
            'sudo -u "$U" -g "$G" make "$TARGET"',
            'env -u "$X" -i "$GIT" push "$REMOTE" --force',
            'sudo -u "$U" -E "$BREW" upgrade "$NAME"',
        ):
            self.assertEqual(reason(bash(command)), "", command)

    def test_GUARD_GAPS_TWO_AC05_many_substitutions_stay_linear(self) -> None:
        """Review F15: assignments and distinct substitutions are read in one pass."""
        from pathlib import Path

        from specone import guard
        from tests.timing import RATIO_LIMIT, line_counter

        def work(n: int) -> float:
            command = "; ".join(f'P{i}=a; x="$(echo {i})"' for i in range(n))
            with line_counter(Path(guard.__file__)) as count:
                self.assertIsNone(guard.human_only(command))
                return count()

        self.assertLess(work(800) / work(200), RATIO_LIMIT)


if __name__ == "__main__":
    unittest.main()
