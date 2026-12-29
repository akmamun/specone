"""Tests for the last v0.34 audit findings in the guard (specs: GUARD-SELF, GUARD-SHELL).

Every test name carries the AC it keeps. Each command is judged in process by
`guard.hook_main` and never run.
"""

from __future__ import annotations

import functools
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from specone import guard as guard_mod
from tests.speed import assert_linear
from tests.test_guard_self import REPO, SELF_REASON, bash, call, reason

LAUNCHER = ".specone/bin/specone"
STATE = "specs/features/demo/state.json"
PROOF = "is written only by the specone CLI"
PATCH = f"<<'EOF'\n--- a/{LAUNCHER}\n+++ b/{LAUNCHER}\n@@ -1 +1 @@\n-a\n+b\nEOF\n"
WRAPPED = (
    "sudo {}",
    "sudo -u root {}",
    "env {}",
    "env A=1 {}",
    "time {}",
    "command {}",
    "nohup {}",
    "time sudo -E {}",
)


class AuditCase(unittest.TestCase):
    """A project with a launcher and one spec with a proof file."""

    def setUp(self) -> None:
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.cwd = str(root)
        for name in (LAUNCHER, STATE, ".specone/config.toml"):
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            (root / name).write_text("", encoding="utf-8")

    def judge(self, command: str) -> str:
        """The deny reason for one Bash call in the project, or ""."""
        return reason(bash(command, self.cwd))


class RestoreFlagsTest(AuditCase):
    """SEC-04: every form of the source flag that git 2.54 accepts."""

    def test_GUARD_SELF_AC03_bundled_and_shortened_source_flags(self) -> None:
        flags = ["-s HEAD~1", "-sHEAD~1", "-Ws HEAD~1", "-WSs HEAD~1", "-SWsHEAD~1", "-qs HEAD~1"]
        for name in ("--so", "--sou", "--sour", "--sourc", "--source"):
            flags += [f"{name}=HEAD~1", f"{name} HEAD~1"]
        for flag in flags:
            for command in (f"git restore {flag} {STATE}", f"git restore {STATE} {flag}"):
                with self.subTest(command=command):
                    self.assertIn(PROOF, self.judge(command))
                    shell = call("PowerShell", self.cwd, command=command)
                    self.assertIn(PROOF, reason(shell))

    def test_GUARD_SELF_AC03_restore_without_a_source_stays_allowed(self) -> None:
        for command in (
            f"git restore {STATE}",
            f"git restore -SW {STATE}",
            f"git restore --staged --worktree {STATE}",
            f"git restore --st {STATE}",
            f"git restore -- {STATE} -s",
            "git restore -Ws HEAD~1 src/app.py",
            "git restore --sour HEAD~1 src/app.py",
        ):
            with self.subTest(command=command):
                self.assertEqual(self.judge(command), "")


class WrappersTest(AuditCase):
    """SEC-05: a wrapper does not hide `chmod` or `patch`."""

    def test_GUARD_SELF_AC01_chmod_behind_a_wrapper(self) -> None:
        for form in (*WRAPPED, "xargs {}", "sudo -u chmod {}", "env -u echo {}"):
            command = form.format(f"chmod 000 {LAUNCHER}")
            with self.subTest(command=command):
                self.assertIn(SELF_REASON, self.judge(command))

    def test_GUARD_SELF_AC03_patch_behind_a_wrapper(self) -> None:
        (Path(self.cwd) / "fix.diff").write_text(PATCH, encoding="utf-8")
        for form in (*WRAPPED, "sudo -u patch {}"):
            for plain in (f"patch -p1 {PATCH}", "patch -p1 -i fix.diff", "git apply fix.diff"):
                with self.subTest(command=form.format(plain)):
                    self.assertIn(SELF_REASON, self.judge(form.format(plain)))

    def test_GUARD_SELF_AC03_patch_after_a_shell_keyword(self) -> None:
        # review F4
        (Path(self.cwd) / "fix.diff").write_text(PATCH, encoding="utf-8")
        for command in (
            "if true; then patch -p1 -i fix.diff; fi",
            "{ sudo patch -p1 -i fix.diff; }",
            "! git apply fix.diff",
        ):
            with self.subTest(command=command):
                self.assertIn(SELF_REASON, self.judge(command))

    def test_GUARD_SELF_AC01_a_user_named_like_a_tool_hides_no_write(self) -> None:
        for name in ("chmod", "patch"):
            with self.subTest(name=name):
                self.assertIn(PROOF, self.judge(f"sudo -u {name} rm {STATE}"))
                self.assertIn(SELF_REASON, self.judge(f"sudo -u {name} mv {LAUNCHER} /tmp/x"))

    def test_GUARD_SELF_AC01_ordinary_wrapped_commands_stay_allowed(self) -> None:
        (Path(self.cwd) / "notes.md").write_text(PATCH, encoding="utf-8")
        for command in (
            "sudo chmod +x scripts/run.sh",
            "env chmod 644 README.md",
            f"time grep -n chmod {LAUNCHER}",
            f"command rg chmod {LAUNCHER}",
            f"timeout 5 grep chmod {LAUNCHER}",
            "time grep patch notes.md",
            "sudo patch -p1 -i missing.diff",
        ):
            with self.subTest(command=command):
                self.assertEqual(self.judge(command), "")


class BoundedPassTest(AuditCase):
    """SEC-07: a long run of folder changes is bounded (GUARD-SHELL Constraints)."""

    def test_GUARD_SHELL_AC01_many_folder_changes_are_bounded(self) -> None:
        # A small bound keeps the test short; past it the time no longer grows.
        with mock.patch.object(guard_mod, "MAX_FOLDER_STEPS", 50_000, create=True):
            for step in ("cd a;cp b c;", 'cd a;echo "$(cp b c)";', "(cd a && rm b)\n"):
                with self.subTest(step=step):
                    assert_linear(self, self.judge, functools.partial(str.__mul__, step), 125)

    def test_GUARD_SHELL_AC01_past_the_bound_is_too_complex(self) -> None:
        end = f"cd {self.cwd};echo x > {STATE}"
        self.assertIn("too complex", self.judge("cd a;cp b c;" * 1500 + end))
        strings = "bash -c '" + "cd a;cp b c;" * 30 + "';"  # one bound for every string
        script = "cd a;Set-Content b c;" * 500
        with mock.patch.object(guard_mod, "MAX_FOLDER_STEPS", 50_000):
            for command in ("cd a;ln b c;" * 500, "cd a/../a;mv b c;" * 500, strings * 20):
                with self.subTest(command=command[:40]):
                    self.assertIn("too complex", self.judge(command))
            self.assertEqual(self.judge(strings), "")
            self.assertIn("too complex", reason(call("PowerShell", self.cwd, command=script)))

    def test_GUARD_SHELL_AC01_deep_targets_count_too(self) -> None:
        # review F1: the depth of the target itself, with no folder change.
        names = " ".join(f"n{i}" for i in range(200))
        deep = "a/" * 200
        for command in (
            f"cp {names} {deep}a",
            f"ln -s x y; cp {names} {deep}a",
            f"git -C {deep}a checkout HEAD~1 {names}",
            f"ln -s {deep}a y; cp {names} y",  # review F6: a deep link source
        ):
            with (
                self.subTest(command=command[:20]),
                mock.patch.object(guard_mod, "MAX_FOLDER_STEPS", 30_000),
            ):
                self.assertIn("too complex", self.judge(command))

    def test_GUARD_SHELL_AC01_many_git_folders_are_linear(self) -> None:
        # review F2: the `-C` folders are joined once, never paired with every word.
        words = ["git", *["-C", "x"] * 300, "restore", "a"]
        self.assertLessEqual(len(guard_mod._config_changes(words)), 2 * len(words))
        for config in (
            "git -C .specone -C . restore config.toml",
            "git -C sub -C ../.specone rm --ignore-unmatch -- -C config.toml",  # review F8
            "git -C sub -C ../.specone --namespace -C restore config.toml",
        ):
            with self.subTest(command=config):
                self.assertIn("[secrets]", self.judge(config))

    def test_GUARD_SHELL_AC01_ordinary_long_scripts_stay_allowed(self) -> None:
        for step in (
            "cd x && cp a b && cd ../..\n",
            "(cd packages/web && cp a b)\n",
            "cd x && mkdir -p out && cp a out/ && rm -f b && cd ..\n",
            f"cd {self.cwd}/packages/web && cp a b && rm c\n",
        ):
            with self.subTest(step=step):
                self.assertEqual(self.judge(step * 160), "")

    def test_GUARD_SHELL_AC01_many_quoted_substitutions_are_linear(self) -> None:
        # Closed, and cut off inside an unclosed nested quote.
        for start in ("echo ", 'echo "$('):
            with self.subTest(start=start):
                assert_linear(self, self.judge, functools.partial(self.quoted, start), 500)

    @staticmethod
    def quoted(start: str, count: int) -> str:
        """`count` double-quoted substitutions after `start`."""
        return start + 'ls "a$(b)" ' * count

    def test_GUARD_SELF_AC03_patch_files_are_read_once_within_a_budget(self) -> None:
        # review F7: a repeated name is one read; many large files are too complex.
        for index in range(4):
            (Path(self.cwd) / f"big{index}.txt").write_text("x" * 600, encoding="utf-8")
        real = guard_mod._read_project_file
        with mock.patch.object(guard_mod, "_read_project_file", side_effect=real) as read:
            self.assertEqual(self.judge("git apply " + "big0.txt " * 50), "")
        self.assertEqual(read.call_count, 1)
        with mock.patch.object(guard_mod, "MAX_PATCHES", 2000, create=True):
            self.assertEqual(self.judge("git apply big0.txt big1.txt"), "")
            many = "git apply big0.txt big1.txt big2.txt big3.txt"
            self.assertIn("too complex", self.judge(many))

    def test_GUARD_SELF_AC03_many_restored_paths_walk_the_specs_once(self) -> None:
        with mock.patch.object(Path, "rglob", autospec=True, side_effect=Path.rglob) as walk:
            self.assertEqual(self.judge("git checkout HEAD~1 " + "a " * 50), "")
        self.assertLessEqual(walk.call_count, len(guard_mod.PROOF_FILES))


class DocsTest(unittest.TestCase):
    """SEC-05 and SEC-10: the docs name what is left."""

    def test_GUARD_SELF_AC06_docs_name_the_open_write_forms(self) -> None:
        text = " ".join((REPO / "docs/security.md").read_text(encoding="utf-8").split())
        for phrase in (
            "`yq -i`",
            "`sponge`",
            "`curl -o`",
            "`sort -o`",
            "`find -delete`",
            "`prettier --write`",
            "`--pathspec-from-file`",
            "`find -exec chmod`",
            "`busybox chmod`",
        ):
            self.assertIn(phrase, text)


if __name__ == "__main__":
    unittest.main()
