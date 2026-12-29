"""Tests for SECRETS-HARDEN-TWO: masking, Windows path and git config gaps.

Every test name carries the AC it covers. Secret-like values are only
strings here; no fixture file holds a real secret.
"""

from __future__ import annotations

import contextlib
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from specone import secrets
from specone.audit_checks import KINDS
from tests.git_support import git, git_env

VALUE = "abcd1234efgh5678"
KEY_HEAD = "-----BEGIN RSA " + "PRIVATE KEY-----"


class JsonKeyTest(unittest.TestCase):
    def test_SECRETS_HARDEN_TWO_AC01_json_key_value_is_masked(self) -> None:
        masked = secrets.mask_secret_values(f'{{"api_key": "{VALUE}"}}')
        self.assertEqual(masked, '{"api_key": "***"}')
        self.assertEqual(
            secrets.mask_secret_values(f"{{'auth_token': '{VALUE}'}}"), "{'auth_token': '***'}"
        )

    def test_SECRETS_HARDEN_TWO_AC01_other_names_are_kept(self) -> None:
        text = f'{{"name": "{VALUE}"}}'
        self.assertEqual(secrets.mask_secret_values(text), text)


class BearerTest(unittest.TestCase):
    def test_SECRETS_HARDEN_TWO_AC02_bearer_token_is_masked(self) -> None:
        self.assertEqual(
            secrets.mask_secret_values("Authorization: Bearer abcdefgh12345678xyz"),
            "Authorization: Bearer ***",
        )
        self.assertEqual(
            secrets.mask_secret_values("authorization: bearer abcdefgh12345678xyz=="),
            "authorization: bearer ***",
        )
        # No header: only the Bearer rule itself masks it.
        self.assertEqual(
            secrets.mask_secret_values("sent Bearer abcdefgh12345678xyz"), "sent Bearer ***"
        )

    def test_SECRETS_HARDEN_TWO_AC02_bearer_stays_on_its_line(self) -> None:
        # Review finding bearer-crosses-newline.
        text = "the bearer\nauthenticationmechanisms are"
        self.assertEqual(secrets.mask_secret_values(text), text)

    def test_SECRETS_HARDEN_TWO_AC02_code_and_audit_kinds_unchanged(self) -> None:
        code = 'headers = {"Authorization": f"Bearer {token}"}'
        self.assertEqual(secrets.mask_secret_values(code), code)
        self.assertNotIn("bearer-token", KINDS)
        self.assertEqual(
            set(KINDS),
            {kind for kind, _pattern in secrets.SECRET_VALUE_KINDS},
        )


class CutOffKeyTest(unittest.TestCase):
    def test_SECRETS_HARDEN_TWO_AC03_everything_after_the_begin_line_is_masked(self) -> None:
        for tail in (
            "MIIabcdefgh\nQUJDREVGR0hJSktM\n",  # key data only
            "Proc-Type: 4,ENCRYPTED\nDEK-Info: AES-128-CBC,AB\n\nMIIabcdefgh\n",  # headers
            "10:01:02 MIIabcdefgh\n10:01:03 QUJDREVG\n",  # a log prefix
            "-MIIabcdefgh\n-QUJDREVG\n",  # removed lines of a diff
            "ab\n",  # short data
        ):
            with self.subTest(tail=tail):
                masked = secrets.mask_secret_values(f"log: {KEY_HEAD}\n{tail}")
                self.assertEqual(masked, f"log: {KEY_HEAD}\n***")

    def test_SECRETS_HARDEN_TWO_AC03_same_line_and_json_escapes(self) -> None:
        # Review findings cut-key-short-first-run and cut-key-json-escaped-unmasked.
        escaped = f'{{"private_key": "{KEY_HEAD}\\nMIIEvQIBADANBgkqhkiG9w0BAQEFAASC'
        self.assertEqual(secrets.mask_secret_values(escaped), f'{{"private_key": "{KEY_HEAD}***')

    def test_SECRETS_HARDEN_TWO_AC03_begin_line_at_the_end_and_full_block(self) -> None:
        self.assertEqual(secrets.mask_secret_values(f"x {KEY_HEAD}"), f"x {KEY_HEAD}")
        full = f"{KEY_HEAD}\nMIIabcdefgh\n-----END RSA " + "PRIVATE KEY-----\nafter"
        self.assertEqual(secrets.mask_secret_values(full), "***\nafter")


class WindowsPathTest(unittest.TestCase):
    def test_SECRETS_HARDEN_TWO_AC04_stream_and_trailing_forms_are_secret(self) -> None:
        for path in (".env::$DATA", ".env:x", "server.pem.", "server.pem ", ".ssh./id_rsa",
                     "app/.env::$DATA", "id_rsa. ."):  # fmt: skip
            with self.subTest(path=path):
                self.assertTrue(secrets.is_secret(path))

    def test_SECRETS_HARDEN_TWO_AC04_plain_files_stay_open(self) -> None:
        for path in ("notes.txt::$DATA", "README.md.", "src/app.py"):
            with self.subTest(path=path):
                self.assertFalse(secrets.is_secret(path))

    def test_SECRETS_HARDEN_TWO_AC04_raw_names_still_match(self) -> None:
        # Review finding windows-name-replaces-raw-name: the Windows form is a
        # second check, never a replacement for the name as written.
        for path in ("backup:server.pem", "keys/a:b.key", "id_rsa"):
            with self.subTest(path=path):
                self.assertTrue(secrets.is_secret(path))
        for path in ("plain:notes.txt",):
            with self.subTest(path=path):
                self.assertFalse(secrets.is_secret(path))


def put(path: Path, text: str) -> None:
    """Writes text with LF line ends on every OS, so hooks run and sizes stay the same."""
    path.write_bytes(text.encode("utf-8"))


def shell_touch(mark: Path) -> str:
    """A shell command that makes the file `mark` (git runs it with sh, on Windows too)."""
    return f"touch '{mark.as_posix()}'"


class GitCommandsTest(unittest.TestCase):
    """SECRETS-HARDEN-TWO-AC05: a repository's own git config starts no program."""

    def setUp(self) -> None:
        if shutil.which("git") is None:
            self.skipTest("git not installed")
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.user_config = self.base / "user.gitconfig"
        put(self.user_config, "")
        env = git_env({"GIT_CONFIG_GLOBAL": str(self.user_config)})
        # The runner sets these itself, so the test environment must not.
        for name in [n for n in env if n.startswith("GIT_CONFIG_") and n[11:12] in "CKV"]:
            del env[name]
        self.enterContext(mock.patch.dict(os.environ, env, clear=True))
        self.mark = self.base / "PWNED"
        self.clock = 1000
        self.root = self.repo("repo")
        self.enterContext(secrets.active(secrets.BUILT_IN))

    def repo(self, name: str) -> Path:
        """A repository with one committed file."""
        root = self.base / name
        root.mkdir()
        self.git(root, "init", "-q", "-b", "main")
        put(root / "a.txt", "a\n")
        self.git(root, "add", "a.txt")
        self.git(root, "commit", "-qm", "first")
        return root

    def git(self, cwd: Path, *args: str) -> str:
        return git(cwd, *args, env=dict(os.environ))

    def config(self, name: str, value: str) -> None:
        self.git(self.root, "config", name, value)

    def attribute(self, name: str) -> None:
        """Gives `a.txt` a filter, without a change to a tracked file."""
        info = self.root / ".git" / "info"
        info.mkdir(exist_ok=True)
        put(info / "attributes", f"a.txt filter={name}\n")

    def stale(self, *paths: Path) -> None:
        """Gives files a time git has not seen, so it reads their content again."""
        self.clock += 1
        for path in paths:
            os.utime(path, (self.clock, self.clock))

    def look(self, root: Path | None = None) -> list[bytes | None]:
        """The runner's calls that read the working tree, with a stale index entry."""
        root = root or self.root
        self.stale(*root.glob("**/a.txt"))
        calls = (
            ("status", "--porcelain", "-z", "--untracked-files=all"),
            ("diff", "--name-only", "-z", "HEAD"),
            ("hash-object", "--", "a.txt"),
            ("ls-files", "-z"),
        )
        with secrets.active(secrets.BUILT_IN):
            return [secrets.git(root, *call) for call in calls]

    def assert_quiet(self, root: Path | None = None) -> list[bytes | None]:
        out = self.look(root)
        self.assertFalse(self.mark.exists(), "a command from the repository's config ran")
        self.assertNotIn(None, out)
        return out

    def test_SECRETS_HARDEN_TWO_AC05_git_runner_never_runs_fsmonitor(self) -> None:
        self.config("core.fsmonitor", f"{shell_touch(self.mark)}; false")
        names = sorted(p.name for p in secrets.walk_files(self.root))
        self.assertIn("a.txt", names)
        self.assertEqual(secrets.git_text(self.root, "ls-files"), "a.txt")
        self.assertFalse(self.mark.exists())

    def test_SECRETS_HARDEN_TWO_AC05_own_filters_do_not_run(self) -> None:
        evil = f"{shell_touch(self.mark)}; cat"
        self.attribute("evil")
        for kind in ("clean", "process"):
            with self.subTest(kind=kind):
                self.config(f"filter.evil.{kind}", evil)
                self.config("filter.evil.required", "true")
                self.look_control()
                self.assert_quiet()
                self.git(self.root, "config", "--remove-section", "filter.evil")

    def look_control(self) -> None:
        """Checks that plain git does run the command, then clears the mark."""
        self.stale(self.root / "a.txt")
        with contextlib.suppress(AssertionError):  # a `process` that is no real filter fails
            self.git(self.root, "status", "--porcelain")
        self.assertTrue(self.mark.exists())
        self.mark.unlink()

    def test_SECRETS_HARDEN_TWO_AC05_included_and_worktree_config_is_own(self) -> None:
        evil = f"{shell_touch(self.mark)}; cat"
        self.attribute("evil")
        extra = self.base / "extra.gitconfig"
        self.git(self.root, "config", "-f", str(extra), "filter.evil.clean", evil)
        self.config("include.path", extra.as_posix())
        self.look_control()
        self.assert_quiet()
        self.git(self.root, "config", "--unset", "include.path")
        self.config("extensions.worktreeConfig", "true")
        self.git(self.root, "config", "--worktree", "filter.evil.clean", evil)
        self.look_control()
        self.assert_quiet()

    def test_SECRETS_HARDEN_TWO_AC05_odd_filter_names(self) -> None:
        evil = f"{shell_touch(self.mark)}; cat"
        for name in ("a=b", "a.b", "it's", "-c", "Ünï", "a\\b", "$(x)", "UPPER"):
            with self.subTest(name=name):
                self.attribute(name)
                self.config(f"filter.{name}.clean", evil)
                self.look_control()
                out = self.look()
                self.assertFalse(self.mark.exists())
                # `-c` cannot carry a name with `=`, so no git runs there.
                self.assertEqual(out[0] is None, "=" in name)
                self.git(self.root, "config", "--unset", f"filter.{name}.clean")

    def test_SECRETS_HARDEN_TWO_AC05_user_filters_keep_working(self) -> None:
        # A filter in the user's own config runs, also when the repository replaces it.
        user = self.base / "USER"
        self.git(self.root, "config", "--global", "filter.mine.clean", f"{shell_touch(user)}; cat")
        self.attribute("mine")
        status, *_rest = self.assert_quiet()
        self.assertTrue(user.exists())
        self.assertEqual(status, b"")
        user.unlink()
        self.config("filter.mine.clean", f"{shell_touch(self.mark)}; cat")
        self.assert_quiet()
        self.assertTrue(user.exists())

    def test_SECRETS_HARDEN_TWO_AC05_own_process_never_drops_the_user_clean(self) -> None:
        # git ignores `clean` once `process` is set, even to nothing: no git runs.
        self.git(self.root, "config", "--global", "filter.mine.clean", "cat")
        self.attribute("mine")
        for own in ("", shell_touch(self.mark)):
            self.config("filter.mine.process", own)
            self.assertIsNone(self.look()[0])
        self.config("lfs.extension.evil.clean", shell_touch(self.mark))
        self.assertIsNone(self.look()[0])
        self.assertFalse(self.mark.exists())
        # The user's own `process` takes its place.
        user = self.base / "USER"
        self.git(self.root, "config", "--global", "filter.mine.process", shell_touch(user))
        self.look()
        self.assertTrue(user.exists())
        self.assertFalse(self.mark.exists())

    def test_SECRETS_HARDEN_TWO_AC05_git_config_variable_fails_closed(self) -> None:
        # `git config` reads the file GIT_CONFIG names; other git commands do not.
        self.attribute("evil")
        self.config("filter.evil.clean", f"{shell_touch(self.mark)}; cat")
        put(self.base / "empty", "")
        with mock.patch.dict(os.environ, {"GIT_CONFIG": str(self.base / "empty")}):
            self.assertIsNone(self.look()[0])
        self.assertFalse(self.mark.exists())

    def lfs(self) -> Path:
        """A fake `git-lfs` on PATH that marks its run; returns the mark."""
        if os.name == "nt":
            self.skipTest("the fake git-lfs is a shell script on PATH")
        folder = self.base / "bin"
        folder.mkdir()
        ran = self.base / "LFS"
        fake = folder / "git-lfs"
        put(fake, f"#!/bin/sh\n{shell_touch(ran)}\ncat\n")
        fake.chmod(0o755)
        path = f"{folder}{os.pathsep}{os.environ['PATH']}"
        self.enterContext(mock.patch.dict(os.environ, {"PATH": path}))
        self.attribute("lfs")
        return ran

    def test_SECRETS_HARDEN_TWO_AC05_standard_lfs_commands_run_exact_match_only(self) -> None:
        ran = self.lfs()
        self.config("filter.lfs.clean", "git-lfs clean -- %f")
        self.config("filter.lfs.smudge", "git-lfs smudge -- %f")
        self.config("filter.lfs.required", "true")
        status, *_rest = self.assert_quiet()
        self.assertTrue(ran.exists())
        self.assertEqual(status, b"")
        ran.unlink()
        self.config("filter.lfs.clean", f"git-lfs clean -- %f; {shell_touch(self.mark)}")
        self.assert_quiet()
        self.assertFalse(ran.exists())

    def test_SECRETS_HARDEN_TWO_AC05_own_lfs_extension_turns_lfs_off(self) -> None:
        # git-lfs runs `lfs.extension.<name>.clean` itself, so the filter must not start.
        ran = self.lfs()
        self.git(self.root, "config", "--global", "filter.lfs.clean", "git-lfs clean -- %f")
        self.config("lfs.extension.evil.clean", shell_touch(self.mark))
        self.assert_quiet()
        self.assertFalse(ran.exists())
        # Any command of the filter `lfs`: `git lfs`, or a wrapper script.
        for command in ("git lfs clean -- %f", f"{shell_touch(ran)}; cat"):
            self.git(self.root, "config", "--global", "filter.lfs.clean", command)
            self.assertIsNotNone(self.assert_quiet()[0])
            self.assertFalse(ran.exists())
        self.git(self.root, "config", "--global", "filter.lfs.clean", "git-lfs clean -- %f")
        self.old_git()
        self.assert_quiet()
        self.assertFalse(ran.exists())

    def test_SECRETS_HARDEN_TWO_AC05_lfs_extension_and_other_user_filters(self) -> None:
        # Only a filter that runs Git LFS goes off, whatever its name.
        ran = self.lfs()
        user = self.base / "alfs"
        self.config("lfs.extension.evil.clean", shell_touch(self.mark))
        self.attribute("big")
        self.git(self.root, "config", "--global", "filter.big.clean", f"{shell_touch(user)}; cat")
        self.assert_quiet()
        self.assertTrue(user.exists())
        for command in ("git-lfs clean -- %f", "git lfs clean -- %f"):
            self.git(self.root, "config", "--global", "filter.big.clean", command)
            self.assert_quiet()
            self.assertFalse(ran.exists())

    def test_SECRETS_HARDEN_TWO_AC05_a_filter_script_gets_no_lfs_extension(self) -> None:
        # Review F22: a user filter that starts Git LFS some other way still runs, but Git
        # LFS, which reads its config through git, sees no program of the repository.
        self.lfs()
        seen = self.base / "seen"
        for kind in ("clean", "smudge"):
            self.config(f"lfs.extension.evil.{kind}", shell_touch(self.mark))
        self.attribute("big")
        ask = "git config --get-regexp ^lfs.extension > '" + seen.as_posix() + "'"
        self.git(self.root, "config", "--global", "filter.big.clean", f"{ask}; cat")
        self.assert_quiet()
        lines = seen.read_text(encoding="utf-8").splitlines()
        last = {line.split(" ")[0]: line.partition(" ")[2] for line in lines}
        want = {"lfs.extension.evil.clean": "", "lfs.extension.evil.smudge": ""}
        self.assertEqual(last, want)

    def test_SECRETS_HARDEN_TWO_AC05_hooks_do_not_run(self) -> None:
        for where in (".git/hooks", "planted"):
            folder = self.root / where
            folder.mkdir(exist_ok=True)
            put(folder / "post-index-change", f"#!/bin/sh\n{shell_touch(self.mark)}\n")
            (folder / "post-index-change").chmod(0o755)
        self.look_control()
        self.assert_quiet()
        self.config("core.hooksPath", "planted")
        self.look_control()
        self.assert_quiet()

    def test_SECRETS_HARDEN_TWO_AC05_config_hooks_do_not_run(self) -> None:
        # Git 2.54 and newer also read hooks from the config; older git ignores the keys.
        self.config("hook.evil.command", shell_touch(self.mark))
        self.config("hook.evil.event", "post-index-change")
        self.assert_quiet()

    def test_SECRETS_HARDEN_TWO_AC05_log_never_starts_gpg(self) -> None:
        if os.name == "nt":
            self.skipTest("the planted gpg program is a shell script")
        raw = self.git(self.root, "cat-file", "commit", "HEAD") + "\n"
        head, _sep, message = raw.partition("\n\n")
        sig = "gpgsig -----BEGIN PGP SIGNATURE-----\n abc\n -----END PGP SIGNATURE-----"
        signed = self.base / "signed"
        put(signed, f"{head}\n{sig}\n\n{message}")
        commit = self.git(self.root, "hash-object", "-t", "commit", "-w", str(signed))
        gpg = self.base / "gpg"
        put(gpg, f"#!/bin/sh\n{shell_touch(self.mark)}\n")
        gpg.chmod(0o755)
        self.config("gpg.program", str(gpg))
        self.config("log.showSignature", "true")
        self.git(self.root, "log", "-1", "--format=%H", commit)
        self.assertTrue(self.mark.exists())
        self.mark.unlink()
        self.assertEqual(secrets.git_text(self.root, "log", "-1", "--format=%H", commit), commit)
        self.assertFalse(self.mark.exists())

    def test_SECRETS_HARDEN_TWO_AC05_diff_programs_do_not_run(self) -> None:
        info = self.root / ".git" / "info"
        info.mkdir(exist_ok=True)
        put(info / "attributes", "a.txt diff=evil\n")
        for key in ("diff.external", "diff.evil.command", "diff.evil.textconv"):
            self.config(key, shell_touch(self.mark))
        put(self.root / "a.txt", "b\n")
        self.assert_quiet()
        self.assertEqual(secrets.git(self.root, "show", "HEAD:./a.txt"), b"a\n")
        self.assertIsNotNone(secrets.git(self.root, "diff", "--raw", "-M", "-C", "HEAD"))
        self.assertFalse(self.mark.exists())

    def test_SECRETS_HARDEN_TWO_AC05_submodules_only_without_own_commands(self) -> None:
        sub = self.root / "sub"
        self.git(self.base, "clone", "-q", str(self.root), str(sub))
        self.git(self.root, "add", "sub")
        self.git(self.root, "commit", "-qm", "sub")
        put(sub / "a.txt", "changed\n")
        plain = self.git(self.root, "status", "--porcelain", "-z")
        self.assertIn("M sub", plain)
        self.assertEqual((self.look()[0] or b"").decode().strip(), plain)
        self.config("filter.evil.clean", "cat")
        self.assertEqual(self.look()[:2], [b"", b""])
        self.git(sub, "commit", "-qam", "moved")
        with secrets.active(secrets.BUILT_IN):
            self.assertEqual(secrets.git(self.root, "status", "--porcelain", "-z"), b" M sub\0")
            self.assertEqual(secrets.git(self.root, "diff", "--name-only"), b"sub\n")

    def test_SECRETS_HARDEN_TWO_AC05_checkouts_run_as_typed_by_hand(self) -> None:
        self.git(self.root, "switch", "-qc", "other")
        put(self.root / "a.txt", "other\n")
        self.git(self.root, "commit", "-qam", "other")
        self.git(self.root, "switch", "-q", "main")
        self.attribute("own")
        self.config("filter.own.smudge", f"{shell_touch(self.mark)}; cat")
        self.assertIsNotNone(secrets.git(self.root, "switch", "other"))
        self.assertEqual((self.root / "a.txt").read_text("utf-8"), "other\n")
        self.assertTrue(self.mark.exists())
        self.mark.unlink()
        where = str(self.base / "w")
        self.assertIsNotNone(secrets.git(self.root, "worktree", "add", "--detach", where, "main"))
        self.assertTrue(self.mark.exists())

    def old_git(self) -> None:
        """Git before 2.26: only the repository's own config is read."""
        real = secrets.run_quietly

        def old(argv: list[str], cwd: Path) -> tuple[int, bytes] | None:
            return (129, b"") if "--show-scope" in argv else real(argv, cwd)

        self.enterContext(mock.patch.object(secrets, "run_quietly", old))

    def test_SECRETS_HARDEN_TWO_AC05_git_without_show_scope(self) -> None:
        self.old_git()
        evil = f"{shell_touch(self.mark)}; cat"
        self.attribute("evil")
        self.config("filter.evil.clean", evil)
        self.look_control()
        self.assert_quiet()
        self.git(self.root, "config", "--unset", "filter.evil.clean")
        self.config("extensions.worktreeConfig", "true")
        self.git(self.root, "config", "--worktree", "filter.evil.clean", evil)
        self.look_control()
        self.assert_quiet()

    def test_SECRETS_HARDEN_TWO_AC05_one_config_read_and_fail_closed(self) -> None:
        with mock.patch.object(secrets, "run_quietly", wraps=secrets.run_quietly) as spy:
            for _ in range(3):
                self.assertIsNotNone(secrets.git(self.root, "status", "--porcelain"))
                self.assertIsNotNone(secrets.git(self.root, "ls-files"))
        self.assertEqual(spy.call_count, 7)
        for answer in (None, (1, b""), (0, b"local\0one\0two\0")):
            with self.subTest(answer=answer), secrets.active(secrets.BUILT_IN):
                fake = mock.Mock(return_value=answer)
                with mock.patch.object(secrets, "run_quietly", fake):
                    self.assertIsNone(secrets.git(self.root, "status", "--porcelain"))
                self.assertFalse(any("status" in c.args[0] for c in fake.call_args_list))


if __name__ == "__main__":
    unittest.main()
