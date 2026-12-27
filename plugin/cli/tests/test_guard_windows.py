"""GUARD-WINDOWS: the secret guard reads Windows paths like POSIX ones.

The path-reading cases run on every OS with drive paths as text (a project
root of `C:/proj` that does not exist); the cases that need a real path run
on Windows only. The CI cases read `ci.yml` and `CONTRIBUTING.md` as text
with the helpers of the other CI tests.
"""

from __future__ import annotations

import io
import json
import os
import tempfile
import types
import unittest
from dataclasses import replace
from pathlib import Path
from unittest import mock

from specone import guard, secrets
from tests.test_ci_docs_fast import evaluate
from tests.test_ci_fast import ci_text, on_events
from tests.test_ci_hygiene import step_if
from tests.test_ci_speed import CONTRIBUTING, OS_ENTRIES, context, field, render
from tests.test_ci_tool_check import job_block, steps

ROOT = "C:/proj"
CONFIG_TEXT = '[secrets]\nfiles = ["!pip.conf"]\n'


def rules(root: str = ROOT, text: str = CONFIG_TEXT) -> secrets.SecretRules:
    """The rules of a project at `root` whose config allows `pip.conf`."""
    parsed = secrets.parse_rules({"secrets": {"files": ["!pip.conf"]}}, None)
    return replace(parsed, roots=(root,), text=text)


class DrivePathTest(unittest.TestCase):
    """GUARD-WINDOWS-AC01: drive paths are absolute paths."""

    def test_GUARD_WINDOWS_AC01_allow_entry_applies_to_drive_paths(self) -> None:
        # GUARD-WINDOWS-AC01: `!pip.conf` allows the drive path, as the POSIX one.
        posix = rules("/proj")
        self.assertIsNone(guard.secret_name("/proj/pip.conf", "/proj", posix))
        for value, cwd in (
            ("C:\\proj\\pip.conf", "C:\\proj"),
            ("c:/proj/pip.conf", "C:\\proj"),
            ("pip.conf", "C:\\proj"),
            ("pip.conf", "c:/proj"),
        ):
            with self.subTest(value=value, cwd=cwd):
                self.assertIsNone(guard.secret_name(value, cwd, rules()))
                for tool, key in (("Read", "file_path"), ("Grep", "path")):
                    self.assertIsNone(guard.named_secret(tool, {key: value}, cwd, rules()))

    def test_GUARD_WINDOWS_AC01_other_drive_and_odd_forms_keep_todays_decision(self) -> None:
        # GUARD-WINDOWS-AC01: another drive is outside the project; `C:foo` and `C:` as today.
        self.assertEqual(guard.secret_name("D:\\proj\\pip.conf", "C:\\proj", rules()), "pip.conf")
        # Amended by SECRET-MASK-AC03: `*.env` now names the whole `C:.env` file.
        self.assertEqual(guard.secret_name("C:.env", "C:\\proj", rules()), "C:.env")
        self.assertEqual(guard.secret_name("rev:C:/proj/.env", "C:\\proj", rules()), ".env")
        self.assertIsNone(guard.secret_name("C:", "C:\\proj", rules()))
        self.assertEqual(guard._colon_pieces("C:foo"), ["C", "foo"])
        self.assertEqual(guard._colon_pieces("rev:C:\\a:/dst"), ["rev", "C:\\a", "/dst"])
        self.assertEqual(guard._colon_pieces("\\\\?\\C:\\a"), ["\\\\?\\C", "\\a"])

    def test_GUARD_WINDOWS_AC01_other_project_config_on_a_drive_may_be_edited(self) -> None:
        # GUARD-WINDOWS-AC01: another project's config that keeps its entries may be edited.
        other = rules("D:/other")
        edit = {
            "file_path": "D:\\other\\.specone\\config.toml",
            "old_string": "",
            "new_string": 'name = "o"\n',
        }
        with mock.patch.object(secrets, "load_rules", return_value=other) as load:
            found = guard.setting_write("Edit", edit, "C:\\proj", rules(text=""))
        load.assert_called_once_with("D:/other")
        self.assertIsNone(found)

    def test_GUARD_WINDOWS_AC01_powershell_backtick_escape_is_read_as_powershell_does(
        self,
    ) -> None:
        # GUARD-WINDOWS-AC01 (review F8): PowerShell drops the backtick before
        # an ordinary character, so `` `.env `` in a drive path names `.env`,
        # as the same path in POSIX form does; `` `n `` is a newline, and a
        # backtick inside single quotes stays literal.
        for command in (
            "Get-Content C:\\proj\\`.env",
            "Get-Content `.env",
            'Get-Content "C:/proj/id`_rsa"',
            "Get-Content `\r\n  .env",
        ):
            with self.subTest(command=command):
                found = guard.named_secret("PowerShell", {"command": command}, ROOT, rules())
                self.assertIsNotNone(found)
        # Amended by SECRET-MASK-AC03: every `*.env` name is secret now, so the
        # literal backtick in single quotes is checked on `` `.npmrc ``.
        for command in ('Get-Content ".e`nv"', "Get-Content '`.npmrc'", 'Get-Content "it\'s`.txt"'):
            with self.subTest(command=command):
                found = guard.named_secret("PowerShell", {"command": command}, ROOT, rules())
                self.assertIsNone(found)
        write = {"command": "Set-Content C:\\proj\\specs\\features\\a\\state`.json x"}
        self.assertIsNotNone(guard.proof_file_write("PowerShell", write, ROOT))
        self.assertIsNotNone(guard.human_only(guard.powershell_command("specone ap`prove A")))

    def test_GUARD_WINDOWS_AC01_powershell_escapes_of_both_versions_fail_closed(self) -> None:
        # GUARD-WINDOWS-AC01 (review F8): Windows PowerShell 5.1 reads `e as a
        # plain e, and PowerShell 7 reads `u{2e} as '.', so both name the file.
        for command in ("Get-Content .`env", 'Get-Content "`u{2e}env"', "Get-Content `u{2E}env"):
            with self.subTest(command=command):
                found = guard.named_secret("PowerShell", {"command": command}, ROOT, rules())
                self.assertIsNotNone(found)
        writes = ("Set-Content specs/features/a/stat`e.json x", "Set-Content s`u{74}ate.json x")
        for command in writes:
            with self.subTest(command=command):
                cwd = ROOT if "/" in command else f"{ROOT}/specs/features/a"
                write = {"command": command}
                self.assertIsNotNone(guard.proof_file_write("PowerShell", write, cwd))
        kept = "'`u{2e}' `u{zz} `u{110000} `u{d800}"
        self.assertEqual(guard.ps_unescape(kept), "'`u{2e}' u{zz} u{110000} u{d800}")

    def test_GUARD_WINDOWS_AC01_escaped_quotes_never_merge_words(self) -> None:
        # GUARD-WINDOWS-AC01 (review F10): an escaped quote is a plain
        # character to PowerShell, so two of them never join the words between
        # them into one, and a secret or proof file between them is still seen.
        for quote in ("`'", '`"'):
            with self.subTest(quote=quote):
                command = f"Get-Content a{quote} .env {quote}b"
                found = guard.named_secret("PowerShell", {"command": command}, ROOT, rules())
                self.assertIsNotNone(found)
        for quote in ("`'", '`"', "`u{27}", "`u{22}"):
            with self.subTest(quote=quote):
                command = (
                    f"Set-Content -Value {quote}a -Path specs/features/a/state.json "
                    f"-Encoding {quote}utf8"
                )
                write = {"command": command}
                self.assertIsNotNone(guard.proof_file_write("PowerShell", write, ROOT))
        inside = guard.shell_words(guard.ps_unescape('x "a`"b c" `\'d'))
        self.assertEqual(inside, ["x", 'a"b c', "'d"])

    def test_GUARD_WINDOWS_AC01_backslash_before_space_never_merges_words(self) -> None:
        # GUARD-WINDOWS-AC01 (review F11): a backslash is a path separator to
        # PowerShell, never an escape, so `x\ .env` is two words and the
        # secret file is still seen; a backslash made by `u{5c} is one too.
        for command in ("Get-Content x\\ .env", "Get-Content x\\ .`env"):
            with self.subTest(command=command):
                found = guard.named_secret("PowerShell", {"command": command}, ROOT, rules())
                self.assertIsNotNone(found)
        write = {"command": "Set-Content x`u{5c} specs/features/a/state.json"}
        self.assertIsNotNone(guard.proof_file_write("PowerShell", write, ROOT))


class SlashFormTest(unittest.TestCase):
    """GUARD-WINDOWS-AC02: backslash and slash paths match."""

    def test_GUARD_WINDOWS_AC02_dot_globs_at_a_drive_root_are_refused(self) -> None:
        # GUARD-WINDOWS-AC02: `rm -rf .speco?e` and `rm -rf .*` at `C:\proj` are refused.
        for command in ("rm -rf .speco?e", "rm -rf .*"):
            with self.subTest(command=command):
                found = guard.setting_write("Bash", {"command": command}, "C:\\proj", rules())
                self.assertTrue(found)

    def test_GUARD_WINDOWS_AC02_backslash_real_paths_match(self) -> None:
        # GUARD-WINDOWS-AC02: real paths that come back with backslashes (Windows) match.
        def win_real(path: str) -> str:
            return path.replace("/", "\\")

        with (
            mock.patch.object(guard, "WINDOWS", True),
            mock.patch.object(os.path, "realpath", side_effect=win_real),
        ):
            found = guard.setting_write("Bash", {"command": "rm -rf .speco?e"}, "C:\\proj", rules())
            self.assertTrue(found)
            self.assertEqual(guard._realpath("C:/proj/a"), "C:/proj/a")

    def test_GUARD_WINDOWS_AC02_write_through_a_link_from_a_drive_folder_is_refused(self) -> None:
        # GUARD-WINDOWS-AC02 (HUMAN-ONLY-AC06): a link made in the command, then a write.
        command = "ln -s specs/features/login l && echo F > l/state.json"
        found = guard.proof_file_write("Bash", {"command": command}, "C:\\proj")
        self.assertTrue(found)

    @unittest.skipIf(
        os.name == "nt", "simulates Windows on another OS; the Windows runner runs it for real"
    )
    def test_GUARD_WINDOWS_AC02_link_before_dotdot_as_bash_does(self) -> None:
        # GUARD-WINDOWS-AC02 (HUMAN-ONLY-AC06, manual CI run 2026-12-24): Windows path
        # resolution applies `..` before links; bash follows the link first. A write to
        # `dl/../login/state.json`, with `dl` a link to the spec folder, is refused.
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            (root / "specs/features/login").mkdir(parents=True)
            (root / "specs/features/login/state.json").write_text("{}\n", encoding="utf-8")
            (root / "dl").symlink_to(root / "specs/features/login")
            lexical = lambda path: os.path.normpath(os.path.abspath(path))  # noqa: E731
            with (
                mock.patch.object(guard, "WINDOWS", True),
                mock.patch.object(os.path, "realpath", lexical),
            ):
                for tool, data in (
                    ("Bash", {"command": "echo F > dl/../login/state.json"}),
                    ("Write", {"file_path": "dl/../login/state.json", "content": "{}"}),
                ):
                    with self.subTest(tool=tool):
                        self.assertTrue(guard.proof_file_write(tool, data, str(root)))

    def test_GUARD_WINDOWS_AC02_junction_before_dotdot_is_refused(self) -> None:
        # GUARD-WINDOWS-AC02 (review F2): a directory junction (`mklink /J`) is no link to
        # `os.path.islink`; it is followed before `..` too. Simulated: `dj` reports the
        # junction reparse tag and `islink` says False.
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            (root / "specs/features/login").mkdir(parents=True)
            (root / "specs/features/login/state.json").write_text("{}\n", encoding="utf-8")
            (root / "dj").symlink_to(root / "specs/features/login")
            junction = str(root / "dj").replace("\\", "/")  # the guard checks `/` form
            real_lstat = os.lstat

            def lstat(path: object) -> object:
                if str(path).replace("\\", "/") == junction:
                    return types.SimpleNamespace(st_reparse_tag=guard.JUNCTION_TAG, st_mode=0)
                return real_lstat(path)  # type: ignore[arg-type]

            lexical = lambda path: os.path.normpath(os.path.abspath(path))  # noqa: E731
            with (
                mock.patch.object(guard, "WINDOWS", True),
                mock.patch.object(os.path, "realpath", lexical),
                mock.patch.object(os.path, "islink", lambda _p: False),
                mock.patch.object(os, "lstat", lstat),
            ):
                found = guard.proof_file_write(
                    "Write", {"file_path": "dj/../login/state.json", "content": "{}"}, str(root)
                )
            self.assertTrue(found)

    def test_GUARD_WINDOWS_AC01_dotdot_at_a_drive_root_keeps_the_drive(self) -> None:
        # GUARD-WINDOWS-AC01 (review F3): `..` at a drive root stays at that root.
        self.assertEqual(guard._links_first("C:/../proj/x"), "C:/proj/x")
        self.assertEqual(guard._links_first("C:\\proj\\..\\..\\y"), "C:/y")

    def test_GUARD_WINDOWS_AC01_dotdot_after_a_link_to_another_drive_stays_there(self) -> None:
        # GUARD-WINDOWS-AC01 (review F4): `C:/jd` links to `D:\\a`; bash reads
        # `C:/jd/../../proj/x` as `D:/proj/x`.
        with (
            mock.patch.object(guard, "_is_link", lambda p: p == "C:/jd"),
            mock.patch.object(os, "readlink", lambda _p: "\\\\?\\D:\\a"),
        ):
            self.assertEqual(guard._links_first("C:/jd/../../proj/x"), "D:/proj/x")

    def test_GUARD_WINDOWS_AC01_rooted_target_keeps_the_links_drive(self) -> None:
        # GUARD-WINDOWS-AC01 (review F5): `D:/a/l` links to `\\x` (a root, no drive): it
        # names `D:/x`, the drive the link is on.
        targets = {"C:/jd": "D:\\a", "D:/a/l": "\\x"}
        with (
            mock.patch.object(guard, "_is_link", lambda p: p in targets),
            mock.patch.object(os, "readlink", lambda p: targets[p]),
        ):
            self.assertEqual(guard._links_first("C:/jd/l/y"), "D:/x/y")

    @unittest.skipIf(os.name == "nt", "a folder named `C:` exists only outside Windows")
    def test_GUARD_WINDOWS_AC01_real_folder_named_like_a_drive_follows_links(self) -> None:
        # GUARD-WINDOWS-AC01 (review F1): outside Windows a real `C:` folder is still a
        # folder: a link in it to a secret file is followed, as before.
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            (root / "C:").mkdir()
            (root / ".specone").mkdir()
            (root / ".specone/config.toml").write_text(
                '[secrets]\nfiles = ["vault.txt"]\n', encoding="utf-8"
            )
            (root / "vault.txt").write_text("x\n", encoding="utf-8")
            (root / "C:/notes.txt").symlink_to("../vault.txt")
            project = secrets.load_rules(root)
            for value in ("C:/notes.txt", "C:\\notes.txt"):
                with self.subTest(value=value):
                    found = guard.named_secret("Read", {"file_path": value}, str(root), project)
                    self.assertEqual(found, "vault.txt")

    @unittest.skipUnless(os.name == "nt", "needs a real Windows path")
    def test_GUARD_WINDOWS_AC02_real_windows_project_allows_its_entry(self) -> None:
        # GUARD-WINDOWS-AC01, GUARD-WINDOWS-AC02: the hook on a real project on Windows.
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / ".specone").mkdir()
            (root / ".specone/config.toml").write_text(CONFIG_TEXT, encoding="utf-8")
            (root / "pip.conf").write_text("x\n", encoding="utf-8")
            for path in ("pip.conf", str(root / "pip.conf")):
                with self.subTest(path=path):
                    data = {
                        "tool_name": "Read",
                        "cwd": str(root),
                        "tool_input": {"file_path": path},
                    }
                    out = io.StringIO()
                    guard.hook_main(io.StringIO(json.dumps(data)), out)
                    self.assertEqual(out.getvalue(), "")


class ManualRunTest(unittest.TestCase):
    """GUARD-WINDOWS-AC03: a manual CI run tests every OS."""

    def setUp(self) -> None:
        self.text = ci_text()

    def test_GUARD_WINDOWS_AC03_manual_trigger_runs_every_os_step(self) -> None:
        # GUARD-WINDOWS-AC03: `workflow_dispatch` runs each step on its own runner OS.
        self.assertIn("workflow_dispatch", on_events(self.text))
        os_block = job_block(self.text, "os-tests")
        for entry in OS_ENTRIES:
            got = render(field(os_block, "runs-on"), context("workflow_dispatch", entry))
            self.assertEqual(got, entry["os"])
        for job in ("check", "os-tests", "mass"):
            # Each os-tests step is evaluated once per matrix entry (review F6),
            # so the macOS entry's steps are proved to run on a manual run.
            entries: list[dict[str, str] | None] = [*OS_ENTRIES] if job == "os-tests" else [None]
            for step in steps(job_block(self.text, job)):
                for item in entries:
                    with self.subTest(job=job, step=step[0], entry=item):
                        cond = step_if(step) or ""
                        if job == "check":  # its steps read only the Python version
                            self.assertNotIn("github.event_name", cond)
                        else:
                            ctx = context("workflow_dispatch", item)
                            self.assertTrue(not cond or evaluate(cond, ctx))

    def test_GUARD_WINDOWS_AC03_pull_request_skips_macos_and_mass_runs_windows(self) -> None:
        # GUARD-WINDOWS-AC03 (review F7): a pull request still skips the macOS
        # and mass steps (CI-SPEED-AC01) and runs the Windows tests (CI-WINDOWS-PR).
        for step in steps(job_block(self.text, "os-tests"))[1:]:
            cond = step_if(step) or ""
            for entry in OS_ENTRIES:
                with self.subTest(step=step[0], entry=entry):
                    runs = bool(evaluate(cond, context("pull_request", entry)))
                    self.assertEqual(runs, entry["os"] == "windows-latest")
        for step in steps(job_block(self.text, "mass"))[1:]:
            with self.subTest(job="mass", step=step[0]):
                self.assertFalse(evaluate(step_if(step) or "", context("pull_request")))

    def test_GUARD_WINDOWS_AC03_review_smoke_unchanged_and_batch_note(self) -> None:
        # GUARD-WINDOWS-AC03: review-smoke keeps its condition; CONTRIBUTING says to run it.
        cond = field(job_block(self.text, "review-smoke"), "if")
        want = "${{ vars.SPECONE_REVIEW_SMOKE == 'true' && github.event_name == 'pull_request' }}"
        self.assertEqual(cond, want)
        text = " ".join(CONTRIBUTING.read_text(encoding="utf-8").split())
        batches = text.split("## Maintainer workflow (batches)", 1)[1].split("## ", 1)[0]
        self.assertIn("gh workflow run ci --ref <branch>", batches)
        self.assertIn("release pull request", batches)


if __name__ == "__main__":
    unittest.main()
