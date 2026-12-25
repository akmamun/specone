"""Tests for SECURITY-HARDEN AC01 and AC02: the guard checks Monitor and PowerShell.

The hook entry in `plugin/hooks/hooks.json` also matches Monitor and
PowerShell, and `specone guard` runs the same four checks on their
`tool_input.command` as on a Bash command; PowerShell cmdlets and aliases
that write a proof file or the project config are refused.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from tests.test_guard import HOOKS, call, guard
from tests.test_human_only import denied, silent

COMMAND_TOOLS = ("Bash", "Monitor", "PowerShell")
NEW_MATCHER = "Read|Grep|Glob|Edit|Write|MultiEdit|NotebookEdit|Bash|Monitor|PowerShell"
GUARD_COMMAND = '"${CLAUDE_PLUGIN_ROOT}/cli/bin/specone" guard'
# Built at run time so no secret file name is written literally on disk.
SECRET = "." + "env"

STATE = "specs/features/x/state.json"
SARIF = "specs/features/x/review.sarif"
WAIVERS = ".specone/audit-waivers.toml"
CONFIG = ".specone/config.toml"
TARGETS = (STATE, SARIF, WAIVERS, CONFIG)


def bash_reason(command: str) -> str:
    """The deny reason the guard gives today for a Bash command (the reference)."""
    refused, reason = denied(call("Bash", command=command))
    assert refused, command
    return reason


def write_forms(target: str) -> list[str]:
    """PowerShell commands that write `target`: every cmdlet, alias and redirect."""
    return [
        f"Set-Content {target} 'x'",
        f"Add-Content {target} 'x'",
        f"'x' | Out-File {target}",
        f"'x' | Out-File -FilePath {target}",
        f"'x' | Tee-Object -FilePath {target}",
        f"Copy-Item a.json {target}",
        f"Move-Item a.json {target}",
        f"Rename-Item {target} old.json",
        f"New-Item {target}",
        f"Remove-Item {target}",
        f"'x' > {target}",
        f"'x' >> {target}",
        f"sc {target} 'x'",
        f"ac {target} 'x'",
        f"cpi a.json {target}",
        f"copy a.json {target}",
        f"cp a.json {target}",
        f"mi a.json {target}",
        f"move a.json {target}",
        f"mv a.json {target}",
        f"ni {target}",
        f"ri {target}",
        f"del {target}",
        f"rm {target}",
    ]


class MatcherAC01Test(unittest.TestCase):
    """SECURITY-HARDEN-AC01: the guard entry's matcher adds Monitor and PowerShell."""

    def test_SECURITY_HARDEN_AC01_matcher_adds_monitor_and_powershell(self) -> None:
        # SECURITY-HARDEN-AC01
        data = json.loads(HOOKS.read_text(encoding="utf-8"))
        guards = [
            (entry.get("matcher", ""), hook.get("command", ""))
            for entry in data["hooks"]["PreToolUse"]
            for hook in entry["hooks"]
            if hook.get("command", "").endswith(" guard")
        ]
        self.assertEqual(len(guards), 1, guards)
        matcher, command = guards[0]
        self.assertEqual(matcher, NEW_MATCHER)
        self.assertEqual(command, GUARD_COMMAND)


class CommandToolsAC01Test(unittest.TestCase):
    """SECURITY-HARDEN-AC01: the four checks run on Monitor and PowerShell commands."""

    def assert_same_refusal(self, command: str) -> None:
        expected = bash_reason(command)
        for tool in COMMAND_TOOLS:
            with self.subTest(tool=tool, command=command):
                refused, reason = denied(call(tool, command=command))
                self.assertTrue(refused, f"{tool} `{command}` was not refused")
                self.assertEqual(reason, expected)

    def test_SECURITY_HARDEN_AC01_secret_file_refused_under_all_tools(self) -> None:
        # SECURITY-HARDEN-AC01 (SECRET-GUARD-AC02, SECRET-LIST-AC06)
        self.assert_same_refusal(f"cat {SECRET}")

    def test_SECURITY_HARDEN_AC01_human_only_refused_under_all_tools(self) -> None:
        # SECURITY-HARDEN-AC01 (HUMAN-ONLY-AC01)
        self.assert_same_refusal("specone approve X")

    def test_SECURITY_HARDEN_AC01_proof_file_write_refused_under_all_tools(self) -> None:
        # SECURITY-HARDEN-AC01 (HUMAN-ONLY-AC06)
        self.assert_same_refusal(f"echo x > {STATE}")

    def test_SECURITY_HARDEN_AC01_secrets_setting_write_refused_under_all_tools(self) -> None:
        # SECURITY-HARDEN-AC01 (SECRET-LIST-AC06)
        self.assert_same_refusal(f"echo x >> {CONFIG}")

    def test_SECURITY_HARDEN_AC01_harmless_commands_allowed(self) -> None:
        # SECURITY-HARDEN-AC01: `ls` and `tail -f build.log` go on under all three tools.
        for tool in COMMAND_TOOLS:
            for command in ("ls", "tail -f build.log"):
                with self.subTest(tool=tool, command=command):
                    self.assertTrue(silent(call(tool, command=command)))

    def test_SECURITY_HARDEN_AC01_monitor_ws_watch_is_silent(self) -> None:
        # SECURITY-HARDEN-AC01: a Monitor call with no `command` (a WebSocket watch).
        self.assertTrue(silent(call("Monitor", ws="ws://localhost:8080/events")))

    def test_SECURITY_HARDEN_AC01_bash_payload_with_monitor_command_checked(self) -> None:
        # SECURITY-HARDEN-AC01: a Monitor command sent as `Bash` is checked as today.
        watch = {"description": "watch build", "persistent": True}
        refused, _ = denied(call("Bash", command=f"tail -f {SECRET}", **watch))
        self.assertTrue(refused)
        self.assertTrue(silent(call("Bash", command="tail -f build.log", **watch)))


class PowerShellWritesAC02Test(unittest.TestCase):
    """SECURITY-HARDEN-AC02: PowerShell writes to proof files are refused."""

    def test_SECURITY_HARDEN_AC02_every_write_word_refused(self) -> None:
        # SECURITY-HARDEN-AC02: each cmdlet, alias and redirect, with the same
        # reason Bash gives for that file (proof file, waivers or `[secrets]`).
        for target in TARGETS:
            expected = bash_reason(f"echo x > {target}")
            for command in write_forms(target):
                with self.subTest(command=command):
                    refused, reason = denied(call("PowerShell", command=command))
                    self.assertTrue(refused, f"`{command}` was not refused")
                    self.assertEqual(reason, expected)

    def test_SECURITY_HARDEN_AC02_any_letter_case(self) -> None:
        # SECURITY-HARDEN-AC02: cmdlets and aliases match in any letter case.
        expected = bash_reason(f"echo x > {STATE}")
        for command in (
            f"SET-CONTENT {STATE} 'x'",
            f"set-content {STATE} 'x'",
            f"remove-ITEM {STATE}",
            f"CPI a.json {STATE}",
            f"Rm {STATE}",
            f"Copy-Item a.json -DESTINATION {STATE}",
        ):
            with self.subTest(command=command):
                refused, reason = denied(call("PowerShell", command=command))
                self.assertTrue(refused, f"`{command}` was not refused")
                self.assertEqual(reason, expected)

    def test_SECURITY_HARDEN_AC02_config_example_gets_secrets_reason(self) -> None:
        # SECURITY-HARDEN-AC02: the spec's example `Set-Content .specone/config.toml 'x'`.
        refused, reason = denied(call("PowerShell", command=f"Set-Content {CONFIG} 'x'"))
        self.assertTrue(refused)
        self.assertIn("holds `[secrets]`", reason)
        self.assertIn(CONFIG, reason)

    def test_SECURITY_HARDEN_AC02_destination_value_counts_as_written(self) -> None:
        # SECURITY-HARDEN-AC02: `-Destination` is the written file, wherever it stands.
        for command in (
            f"Copy-Item -Destination {STATE} -Path a.json",
            f"Move-Item -Path a.json -Destination {SARIF}",
            f"cpi -Destination {STATE} a.json",
        ):
            with self.subTest(command=command):
                refused, _ = denied(call("PowerShell", command=command))
                self.assertTrue(refused, f"`{command}` was not refused")

    def test_SECURITY_HARDEN_AC02_copy_source_only_allowed(self) -> None:
        # SECURITY-HARDEN-AC02: a proof file only as the copy or move source is allowed.
        for command in (
            f"Copy-Item {STATE} backup.json",
            f"Copy-Item -Path {STATE} -Destination backup.json",
            f"Copy-Item -Destination backup.json {STATE}",
            f"cp {STATE} backup.json",
            f"mv {SARIF} old.sarif",
            f"Move-Item {STATE} backup.json",
        ):
            with self.subTest(command=command):
                self.assertTrue(silent(call("PowerShell", command=command)))

    def test_SECURITY_HARDEN_AC02_reads_allowed(self) -> None:
        # SECURITY-HARDEN-AC02: a command that only reads a proof file goes on.
        for command in (f"Get-Content {STATE}", f"gc {SARIF}", f"Get-Content {WAIVERS}"):
            with self.subTest(command=command):
                self.assertTrue(silent(call("PowerShell", command=command)))

    def test_SECURITY_HARDEN_AC02_destination_flag_overrides_last_argument(self) -> None:
        # SECURITY-HARDEN-AC02: with `-Destination`, only its value counts as written.
        for command in (
            f"cp -Destination backup.json {STATE}",
            f"mv -Destination backup.json {STATE}",
        ):
            with self.subTest(command=command):
                self.assertTrue(silent(call("PowerShell", command=command)))
        # Without `-Destination` the last argument is still the written file.
        refused, _ = denied(call("PowerShell", command=f"cp a.json {STATE}"))
        self.assertTrue(refused, "PowerShell `cp a.json <state>` was not refused")
        refused, _ = denied(call("Bash", command=f"cp a.json {STATE}"))
        self.assertTrue(refused, "Bash `cp a.json <state>` was not refused")

    def test_SECURITY_HARDEN_AC01_powershell_move_of_config_gets_secrets_reason(self) -> None:
        # SECURITY-HARDEN-AC01: a PowerShell move of the config gets the same
        # `[secrets]` refusal as Bash `mv .specone/config.toml x.toml`.
        expected = bash_reason(f"mv {CONFIG} x.toml")
        for command in (
            f"Move-Item {CONFIG} x.toml",
            f"mi {CONFIG} x.toml",
            f"move {CONFIG} x.toml",
        ):
            with self.subTest(command=command):
                refused, reason = denied(call("PowerShell", command=command))
                self.assertTrue(refused, f"`{command}` was not refused")
                self.assertIn("[secrets]", reason)
                self.assertEqual(reason, expected)


def project_denied(tool: str, command: str) -> tuple[bool, str]:
    """Runs the hook in a temp project that has `.specone/config.toml`."""
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp) / ".specone"
        folder.mkdir()
        (folder / "config.toml").write_text("[secrets]\nfiles = []\n", encoding="utf-8")
        payload = call(tool, command=command)
        payload["cwd"] = tmp
        code, out, err = guard(payload, Path(tmp))
    assert code == 0, err
    if not out.strip():
        return False, ""
    data = json.loads(out)["hookSpecificOutput"]
    return data["permissionDecision"] == "deny", data["permissionDecisionReason"]


class PowerShellEndReviewTest(unittest.TestCase):
    """SECURITY-HARDEN-AC01/AC02: end-review gaps in the PowerShell checks."""

    def assert_refused(self, commands: list[str], expected: str | set[str]) -> None:
        allowed = {expected} if isinstance(expected, str) else expected
        for command in commands:
            with self.subTest(command=command):
                refused, reason = denied(call("PowerShell", command=command))
                self.assertTrue(refused, f"PowerShell `{command}` was not refused")
                self.assertIn(reason, allowed)

    def test_SECURITY_HARDEN_AC01_backslash_paths(self) -> None:
        # SECURITY-HARDEN-AC01: Windows `\` paths get the Bash reason.
        self.assert_refused(
            [".specone\\bin\\specone.cmd approve X"], bash_reason("specone approve X")
        )
        self.assert_refused(
            ["Set-Content specs\\features\\x\\state.json y"], bash_reason(f"echo x > {STATE}")
        )
        self.assert_refused(
            ["Set-Content .specone\\config.toml y"], bash_reason(f"echo x > {CONFIG}")
        )

    def test_SECURITY_HARDEN_AC02_folder_destination(self) -> None:
        # SECURITY-HARDEN-AC02: a copy into a folder writes <folder>/<name>.
        self.assert_refused(
            [
                "Copy-Item a/state.json specs/features/x",
                "Copy-Item a/state.json -Destination specs/features/x",
            ],
            bash_reason("cp a/state.json specs/features/x"),
        )
        self.assert_refused(
            ["Copy-Item b/config.toml .specone"], bash_reason("cp b/config.toml .specone")
        )

    def test_SECURITY_HARDEN_AC02_colon_parameter_form(self) -> None:
        # SECURITY-HARDEN-AC02: `-Path:<file>` names the written file too.
        self.assert_refused(
            [
                f"Set-Content -Path:{STATE} y",
                f"'x' | Out-File -FilePath:{STATE}",
            ],
            bash_reason(f"echo x > {STATE}"),
        )
        self.assert_refused([f"Remove-Item -LiteralPath:{SARIF}"], bash_reason(f"echo x > {SARIF}"))

    def test_SECURITY_HARDEN_AC02_value_flag_after_target(self) -> None:
        # SECURITY-HARDEN-AC02: a value flag after the target does not hide it.
        self.assert_refused(
            [f"Copy-Item a.json {STATE} -Exclude z"], bash_reason(f"echo x > {STATE}")
        )
        self.assertTrue(
            silent(call("PowerShell", command=f"Copy-Item {STATE} backup.json -Filter z"))
        )

    def test_SECURITY_HARDEN_AC02_folder_change(self) -> None:
        # SECURITY-HARDEN-AC02: a write after a folder change counts in that folder.
        expected = bash_reason("cd specs/features/x; echo y > state.json")
        self.assert_refused(
            [
                f"{word} specs/features/x; Set-Content state.json y"
                for word in ("Set-Location", "sl", "Push-Location", "CD")
            ],
            expected,
        )

    def test_SECURITY_HARDEN_AC01_specone_folder_removed_or_renamed(self) -> None:
        # SECURITY-HARDEN-AC01: removing or renaming `.specone` gets the
        # `[secrets]` reason Bash gives for `rm -r .specone`.
        refused, expected = project_denied("Bash", "rm -r .specone")
        self.assertTrue(refused, "Bash `rm -r .specone` was not refused")
        for command in (
            "Remove-Item -Recurse .specone",
            "ri .specone",
            "del .specone",
            "Rename-Item .specone x",
            "RM -r .specone",
        ):
            with self.subTest(command=command):
                refused, reason = project_denied("PowerShell", command)
                self.assertTrue(refused, f"PowerShell `{command}` was not refused")
                self.assertEqual(reason, expected)

    def test_SECURITY_HARDEN_AC02_new_item_name_and_rename_target(self) -> None:
        # SECURITY-HARDEN-AC02: `-Path <folder> -Name <file>` and a rename's new
        # name (in the old file's folder) are the written file.
        expected = {
            bash_reason(f"echo x > {STATE}"),
            bash_reason(f"echo x > {STATE}").replace(STATE, "state.json"),
        }
        self.assert_refused(
            [
                "New-Item -Path specs/features/x -Name state.json -Value y -Force",
                "Rename-Item specs/features/x/a.json state.json",
            ],
            expected,
        )

    def test_SECURITY_HARDEN_AC02_clear_content_and_module_qualified(self) -> None:
        # SECURITY-HARDEN-AC02: Clear-Content, `clc` and a module-qualified cmdlet.
        self.assert_refused(
            [
                f"Clear-Content {STATE}",
                f"clc {STATE}",
                f"Microsoft.PowerShell.Management\\Set-Content {STATE} y",
            ],
            bash_reason(f"echo x > {STATE}"),
        )


# Built at run time: a listed file name that the config's `!` entry allows.
ALLOWED_SECRET = "pip" + ".conf"


def allow_entry_denied(tool: str, command: str) -> tuple[bool, str]:
    """Runs the hook in a temp project whose `[secrets]` has a `!` allow entry."""
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp) / ".specone"
        folder.mkdir()
        files = json.dumps(["!" + ALLOWED_SECRET])
        (folder / "config.toml").write_text(f"[secrets]\nfiles = {files}\n", encoding="utf-8")
        payload = call(tool, command=command)
        payload["cwd"] = tmp
        code, out, err = guard(payload, Path(tmp))
    assert code == 0, err
    if not out.strip():
        return False, ""
    data = json.loads(out)["hookSpecificOutput"]
    return data["permissionDecision"] == "deny", data["permissionDecisionReason"]


class PowerShellParsingReviewTest(unittest.TestCase):
    """SECURITY-HARDEN-AC01/AC02: review findings in the PowerShell parsing."""

    def assert_refused(self, commands: list[str], expected: str) -> None:
        for command in commands:
            with self.subTest(command=command):
                refused, reason = denied(call("PowerShell", command=command))
                self.assertTrue(refused, f"PowerShell `{command}` was not refused")
                self.assertEqual(reason, expected)

    def test_SECURITY_HARDEN_AC02_common_value_parameter_keeps_target(self) -> None:
        # SECURITY-HARDEN-AC02: `-ErrorAction`/`-EA <value>` do not move the target.
        expected = bash_reason(f"cp a.json {STATE}")
        self.assert_refused(
            [
                f"Copy-Item a.json {STATE} -ErrorAction Stop",
                f"Copy-Item a.json {STATE} -EA Stop",
            ],
            expected,
        )
        refused, reason = denied(
            call("PowerShell", command="Rename-Item -EA Stop specs/features/x/a.json state.json")
        )
        self.assertTrue(refused, "PowerShell `Rename-Item -EA Stop ...` was not refused")
        self.assertIn(reason, {expected, expected.replace(STATE, "state.json")})

    def test_SECURITY_HARDEN_AC02_colon_switch_after_target(self) -> None:
        # SECURITY-HARDEN-AC02: `-Confirm:$false` and `-Force:$true` do not move the target.
        self.assert_refused(
            [
                f"Copy-Item a.json {STATE} -Confirm:$false",
                f"Move-Item a.json {STATE} -Force:$true",
            ],
            bash_reason(f"cp a.json {STATE}"),
        )

    def test_SECURITY_HARDEN_AC02_comma_path_list(self) -> None:
        # SECURITY-HARDEN-AC02: each item of a comma path list is checked.
        self.assert_refused([f"Set-Content a.txt,{STATE} y"], bash_reason(f"echo x > {STATE}"))
        self.assert_refused(
            ["Copy-Item x.txt,a/state.json specs/features/y"],
            bash_reason("cp a/state.json specs/features/y"),
        )

    def test_SECURITY_HARDEN_AC02_tee_alias_colon_file_path(self) -> None:
        # SECURITY-HARDEN-AC02: the `tee` alias reads `-FilePath:<file>`.
        self.assert_refused(
            [f"Get-Content a | tee -FilePath:{STATE}"], bash_reason(f"echo x > {STATE}")
        )

    def test_SECURITY_HARDEN_AC02_source_and_switch_only_allowed(self) -> None:
        # SECURITY-HARDEN-AC02: no false positive for a source-only copy or a plain switch.
        for command in (
            f"Copy-Item {STATE} backup.json -ErrorAction Stop",
            "Copy-Item -Recurse a b",
        ):
            with self.subTest(command=command):
                self.assertTrue(silent(call("PowerShell", command=command)))

    def test_SECURITY_HARDEN_AC02_path_prefix_and_alias_bind_source(self) -> None:
        # SECURITY-HARDEN-AC02: prefixes and aliases of -Path/-LiteralPath bind the
        # source, so the first plain argument is the copy destination.
        target = "specs/features/y/state.json"
        self.assert_refused(
            [
                f"Copy-Item -LP:x {target}",
                f"Copy-Item -Pat:x {target}",
                f"Copy-Item -PSPath x {target}",
            ],
            bash_reason(f"cp x {target}"),
        )
        self.assert_refused(
            ["Set-Location -LP:specs/features/y; Set-Content state.json z"],
            bash_reason("cd specs/features/y; echo z > state.json"),
        )
        command = f"Copy-Item -LP:{target} backup.json"
        self.assertTrue(silent(call("PowerShell", command=command)), command)

    def test_SECURITY_HARDEN_AC02_folder_change_stack_name_skipped(self) -> None:
        # SECURITY-HARDEN-AC02: the -StackName value of a folder change is not the folder.
        self.assert_refused(
            ["Push-Location -StackName s specs/features/y; Set-Content state.json z"],
            bash_reason("cd specs/features/y; echo z > state.json"),
        )

    def test_SECURITY_HARDEN_AC02_name_prefix_joined_with_folder(self) -> None:
        # SECURITY-HARDEN-AC02: prefixes of -NewName/-Name are joined with the folder.
        target = "specs/features/y/state.json"
        reason = bash_reason(f"echo x > {target}")
        for command in (
            "Rename-Item specs/features/y/a.json -NewN:state.json",
            "New-Item -Path specs/features/y -Na:state.json",
        ):
            with self.subTest(command=command):
                refused, got = denied(call("PowerShell", command=command))
                self.assertTrue(refused, f"PowerShell `{command}` was not refused")
                self.assertIn(got, {reason, reason.replace(target, "state.json")})

    def test_SECURITY_HARDEN_AC01_folder_change_turns_off_allow_entries(self) -> None:
        # SECURITY-HARDEN-AC01 (SECRET-LIST-AC06): a PowerShell folder change turns
        # off `!` allow entries, as Bash `cd` does.
        refused, _ = allow_entry_denied("PowerShell", f"Get-Content {ALLOWED_SECRET}")
        self.assertFalse(refused, "the `!` entry did not allow the file")
        refused, expected = allow_entry_denied("Bash", f"cd sub && cat {ALLOWED_SECRET}")
        self.assertTrue(refused, "Bash `cd sub && cat <file>` was not refused")
        for word in ("Set-Location", "sl", "Push-Location", "CD"):
            command = f"{word} sub; cat {ALLOWED_SECRET}"
            with self.subTest(command=command):
                refused, reason = allow_entry_denied("PowerShell", command)
                self.assertTrue(refused, f"PowerShell `{command}` was not refused")
                self.assertEqual(reason, expected)


if __name__ == "__main__":
    unittest.main()
