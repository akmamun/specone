"""Tests for INSTALL-DIST-AC06: a fresh-install check runs every documented path.

The contract scripts/install_check.py follows (the tests rely on it):

- `run(argv: list[str], env: dict[str, str], cwd: str | Path) -> tuple[int, str]`:
  the one module-level function every command goes through (returns the exit
  code and the combined output). The tests replace it with a fake, so no
  network, no real `claude` and no real pip is used. The virtual environment is
  made through it too (`<python> -m venv <dir>`).
- `have_claude() -> bool` (`shutil.which("claude")`) and `have_network() -> bool`:
  module-level, patched by the tests. A missing one gives `skipped (<reason>)`
  rows; the reason names `claude` or `network`.
- `main(argv: Sequence[str] | None = None) -> int`: prints one row per path, eight
  paths: the documented install line; the upgrade line (on a fresh HOME a no-op,
  so its row label says "commands run"); the project install plus a teammate
  install in a fresh git repository; the CLI install from the documented git URL
  in a temporary venv; `specone init` in a fresh git repository; a source switch
  (marketplace added from `visieai/specone#dist-v<version>`, then the `#dist`
  install line is refused with "source doesn't match", which counts as pass for
  that step, then `claude plugin marketplace remove specone` and the `#dist`
  install succeeds); the Remove commands (`claude plugin uninstall
  specone@specone`, then `claude plugin marketplace remove specone`); the team
  two-command form in a fresh git repository (`claude plugin marketplace add
  visieai/specone#dist --scope project`, then `claude plugin install
  specone@specone --scope project`), which passes only when the repository's
  `.claude/settings.json` then holds `extraKnownMarketplaces` (`specone`, github
  source `visieai/specone`, ref `dist`) and `enabledPlugins` `specone@specone`.
  A row holds `pass`, `FAIL` with the last output line of the failed command,
  or `skipped (<reason>)`; otherwise a path fails when one of its commands exits
  non-zero. Returns 1 when a path fails, else 0. The output, or the module
  docstring, says Windows and uv/pipx are not covered (pip from the git URL
  stands in).
- Every `env` passed to `run` has `HOME` set to an empty temporary folder (one
  per path, the teammate gets its own), never the real `HOME`.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from types import ModuleType
from typing import Any
from unittest import mock

from tests.test_test_hygiene import MAKEFILE, REPO, make_recipe

SCRIPT = REPO / "scripts" / "install_check.py"
CONTRIBUTING = REPO / "CONTRIBUTING.md"
GIT_URL = "git+https://github.com/visieai/specone.git"
ROW = re.compile(r"(?<![\w-])(pass|FAIL|skipped \([^)]+\))(?![\w-])")
PATH_COUNT = 8
CLAUDE_PATHS = 6  # install, upgrade, project, source switch, remove, team
REFUSAL = "source doesn't match"


def load() -> ModuleType:
    """Imports scripts/install_check.py from its file."""
    if not SCRIPT.is_file():
        raise AssertionError("scripts/install_check.py missing")
    spec = importlib.util.spec_from_file_location("ic_install_check", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def rows(output: str) -> list[str]:
    """The printed lines that hold a result cell."""
    return [line for line in output.splitlines() if ROW.search(line)]


def result(line: str) -> str:
    """The result cell of a row: `pass`, `FAIL` or `skipped (<reason>)`."""
    found = ROW.search(line)
    return found.group(1) if found else ""


def words(argv: list[str]) -> str:
    """The argv as one string, for loose matching."""
    return " ".join(str(a) for a in argv)


def is_claude(argv: list[str]) -> bool:
    return bool(argv) and Path(str(argv[0])).name == "claude"


def merge_settings(folder: str, key: str, value: dict[str, Any]) -> None:
    """Merges one top-level key into <folder>/.claude/settings.json, as Claude Code does."""
    path = Path(folder) / ".claude" / "settings.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    data = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    data.setdefault(key, {}).update(value)
    path.write_text(json.dumps(data), encoding="utf-8")


TEAM_MARKETPLACE = {
    "specone": {"source": {"source": "github", "repo": "visieai/specone", "ref": "dist"}}
}


class FakeRun:
    """Stands in for install_check.run: records each call and the HOME it saw.

    It acts like Claude Code where the tests need it: a `#dist` source after a
    `#dist-v` marketplace in the same HOME is refused with "source doesn't
    match" until `marketplace remove specone`, and project-scope commands write
    the repository's .claude/settings.json (unless write_settings is False).
    """

    def __init__(
        self,
        fail_when: Any = None,
        last_line: str = "MARKER-LAST-LINE",
        write_settings: bool = True,
    ) -> None:
        self.calls: list[tuple[list[str], dict[str, str], str]] = []
        self.homes_first_seen: dict[str, list[str]] = {}
        self.fail_when = fail_when
        self.last_line = last_line
        self.write_settings = write_settings
        self.pinned: set[str] = set()
        self.refused: list[str] = []

    def claude(self, argv: list[str], home: str, cwd: str) -> tuple[int, str]:
        text = words(argv)
        if "marketplace remove specone" in text:
            self.pinned.discard(home)
            return 0, "removed\n"
        if "marketplace add" in text and "#dist-v" in text:
            self.pinned.add(home)
            return 0, "added\n"
        if home in self.pinned and re.search(r"visieai/specone#dist(?!-)", text):
            self.refused.append(home)
            return 1, f"Error: {REFUSAL}\n"
        if self.write_settings and "--scope project" in text:
            if "marketplace add" in text or "--marketplace" in text:
                merge_settings(cwd, "extraKnownMarketplaces", TEAM_MARKETPLACE)
            if "plugin install" in text:
                merge_settings(cwd, "enabledPlugins", {"specone@specone": True})
        return 0, "ok\n"

    def __call__(self, argv: list[str], env: dict[str, str], cwd: Any) -> tuple[int, str]:
        argv = [str(a) for a in argv]
        self.calls.append((argv, dict(env), str(cwd)))
        home = env.get("HOME", "")
        if home and home not in self.homes_first_seen:
            self.homes_first_seen[home] = (
                sorted(os.listdir(home)) if os.path.isdir(home) else ["<missing>"]
            )
        if self.fail_when is not None and self.fail_when(argv):
            return 1, f"first line\n{self.last_line}\n"
        if is_claude(argv):
            return self.claude(argv, home, str(cwd))
        return 0, "ok\n"


class InstallCheckTest(unittest.TestCase):
    """INSTALL-DIST-AC06: rows, exit code and HOME isolation, with a fake `run`."""

    def setUp(self) -> None:
        self.module = load()
        # A stand-in real HOME: the check must never use or touch it.
        self.real_home = tempfile.mkdtemp(prefix="ic-real-home-")
        self.addCleanup(shutil.rmtree, self.real_home, True)

    def check(self, fake: FakeRun, claude: bool = True, network: bool = True) -> tuple[int, str]:
        out = io.StringIO()
        with (
            mock.patch.dict(os.environ, {"HOME": self.real_home}),
            mock.patch.object(self.module, "run", fake),
            mock.patch.object(self.module, "have_claude", lambda: claude),
            mock.patch.object(self.module, "have_network", lambda: network),
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(out),
        ):
            code = self.module.main([])
        return code, out.getvalue()

    def test_INSTALL_DIST_AC06_runs_every_documented_path_and_prints_pass_rows(self) -> None:
        # INSTALL-DIST-AC06 Then: every path runs; one `pass` row per path.
        fake = FakeRun()
        code, output = self.check(fake)
        found = rows(output)
        self.assertEqual(len(found), PATH_COUNT, f"want one row per path, got:\n{output}")
        self.assertTrue(all(result(r) == "pass" for r in found), output)
        self.assertEqual(code, 0, output)
        texts = [words(argv) for argv, _, _ in fake.calls]
        claude_texts = [words(argv) for argv, _, _ in fake.calls if is_claude(argv)]
        self.assertTrue(
            any(
                "plugin install specone" in t and re.search(r"visieai/specone#dist(?!-)", t)
                for t in claude_texts
            ),
            "documented install line (claude plugin install ... visieai/specone#dist) not run",
        )
        self.assertTrue(
            any("plugin marketplace update specone" in t for t in claude_texts),
            "upgrade line not run",
        )
        self.assertTrue(
            any("plugin update specone@specone" in t for t in claude_texts), "upgrade line not run"
        )
        project = [
            env["HOME"]
            for argv, env, _ in fake.calls
            if is_claude(argv) and "--scope project" in words(argv) and "--marketplace" in argv
        ]
        self.assertEqual(
            len(set(project)),
            2,
            "want a project install and a teammate install, each with its own HOME",
        )
        self.assertTrue(
            any(Path(argv[0]).name == "git" and "init" in argv for argv, _, _ in fake.calls),
            "no fresh git repo made",
        )
        self.assertTrue(any("-m venv" in t for t in texts), "no temporary venv made through run")
        self.assertTrue(any(GIT_URL in t for t in texts), f"CLI not installed from {GIT_URL}")
        self.assertTrue(
            any(
                "specone" in words(argv) and "init" in argv
                for argv, _, _ in fake.calls
                if Path(argv[0]).name != "git"
            ),
            "`specone init` not run",
        )

    def test_INSTALL_DIST_AC06_upgrade_row_says_commands_run_and_scope_is_noted(self) -> None:
        # INSTALL-DIST-AC06 Then: the fresh-HOME upgrade row says "commands run";
        # the check states Windows and uv/pipx are not covered.
        fake = FakeRun()
        _, output = self.check(fake)
        upgrade = [r for r in rows(output) if "commands run" in r]
        self.assertEqual(len(upgrade), 1, f"no upgrade row labelled 'commands run':\n{output}")
        self.assertEqual(result(upgrade[0]), "pass", output)
        note = " ".join(f"{output} {self.module.__doc__ or ''}".lower().split())
        for word in ("windows", "uv", "pipx", "not covered"):
            self.assertIn(word, note, f"the check does not say {word!r} (Windows, uv/pipx)")

    def test_INSTALL_DIST_AC06_source_switch_refused_then_remove_then_dist_install(self) -> None:
        # INSTALL-DIST-AC06 Then: a `#dist-v` marketplace, then the `#dist` line is refused
        # ("source doesn't match", a pass for that step), remove, then `#dist` installs.
        fake = FakeRun()
        code, output = self.check(fake)
        self.assertTrue(fake.refused, "no `#dist` install after a `#dist-v` marketplace was tried")
        home = fake.refused[0]
        after = [words(a) for a, env, _ in fake.calls if is_claude(a) and env.get("HOME") == home]
        texts = after[after.index(next(t for t in after if "#dist-v" in t)) :]
        removed = next((i for i, t in enumerate(texts) if "marketplace remove specone" in t), -1)
        self.assertNotEqual(removed, -1, "`claude plugin marketplace remove specone` not run")
        self.assertTrue(
            any(re.search(r"visieai/specone#dist(?!-)", t) for t in texts[removed + 1 :]),
            "the `#dist` install is not run again after the remove",
        )
        self.assertTrue(all(result(r) == "pass" for r in rows(output)), output)
        self.assertEqual(code, 0, output)

    def test_INSTALL_DIST_AC06_remove_commands_run_in_order(self) -> None:
        # INSTALL-DIST-AC06 Then: the Remove path runs uninstall, then marketplace remove.
        fake = FakeRun()
        self.check(fake)
        by_home: dict[str, list[str]] = {}
        for argv, env, _ in fake.calls:
            if is_claude(argv):
                by_home.setdefault(env.get("HOME", ""), []).append(words(argv))
        ordered = []
        for texts in by_home.values():
            uninstall = [i for i, t in enumerate(texts) if "plugin uninstall specone@specone" in t]
            if uninstall:
                ordered += [
                    t for t in texts[uninstall[0] + 1 :] if "plugin marketplace remove specone" in t
                ]
        self.assertTrue(
            ordered,
            "no `claude plugin uninstall specone@specone` then `marketplace remove specone`",
        )

    def test_INSTALL_DIST_AC06_team_row_needs_settings_json(self) -> None:
        # INSTALL-DIST-AC06 Then: the team two-command form passes only when
        # .claude/settings.json holds extraKnownMarketplaces and enabledPlugins.
        fake = FakeRun()
        self.check(fake)
        texts = [words(a) for a, _, _ in fake.calls if is_claude(a)]
        self.assertTrue(
            any(
                re.search(r"marketplace add visieai/specone#dist(?!-)", t)
                and "--scope project" in t
                for t in texts
            ),
            "team `claude plugin marketplace add visieai/specone#dist --scope project` not run",
        )
        self.assertTrue(
            any("plugin install specone@specone" in t and "--scope project" in t for t in texts),
            "team `claude plugin install specone@specone --scope project` not run",
        )
        missing = FakeRun(write_settings=False)
        code, output = self.check(missing)
        failed = [r for r in rows(output) if result(r) == "FAIL"]
        self.assertTrue(failed, f"team row passes without .claude/settings.json:\n{output}")
        self.assertEqual(code, 1, output)

    def test_INSTALL_DIST_AC06_failed_path_prints_FAIL_with_last_line_and_exits_1(self) -> None:
        # INSTALL-DIST-AC06 Then/And: FAIL with the last output line; exit 1 when a path fails.
        fake = FakeRun(fail_when=lambda argv: GIT_URL in words(argv))
        code, output = self.check(fake)
        found = rows(output)
        self.assertEqual(len(found), PATH_COUNT, output)
        failed = [r for r in found if result(r) == "FAIL"]
        self.assertEqual(len(failed), 1, f"only the CLI install path fails:\n{output}")
        self.assertIn("MARKER-LAST-LINE", failed[0])
        self.assertNotIn("first line", failed[0])
        self.assertEqual(code, 1, output)

    def test_INSTALL_DIST_AC06_no_claude_gives_skipped_rows(self) -> None:
        # INSTALL-DIST-AC06 Then: `skipped (<reason>)` when `claude` is missing.
        fake = FakeRun()
        code, output = self.check(fake, claude=False)
        found = rows(output)
        self.assertEqual(len(found), PATH_COUNT, output)
        skipped = [r for r in found if result(r).startswith("skipped") and "claude" in r]
        self.assertEqual(
            len(skipped), CLAUDE_PATHS, f"every claude path skips without claude:\n{output}"
        )
        self.assertFalse(
            [c for c in fake.calls if is_claude(c[0])], "claude was run though it is missing"
        )
        self.assertEqual(code, 0, output)

    def test_INSTALL_DIST_AC06_no_network_gives_skipped_rows(self) -> None:
        # INSTALL-DIST-AC06 Then: `skipped (<reason>)` when the network is missing.
        fake = FakeRun()
        code, output = self.check(fake, network=False)
        found = rows(output)
        self.assertEqual(len(found), PATH_COUNT, output)
        skipped = [r for r in found if result(r).startswith("skipped") and "network" in r]
        self.assertIn(
            len(skipped),
            (PATH_COUNT - 1, PATH_COUNT),
            f"network paths skip without the network:\n{output}",
        )
        self.assertFalse(
            [c for c in fake.calls if GIT_URL in words(c[0])], "git URL install run without network"
        )
        self.assertFalse([c for c in fake.calls if is_claude(c[0])], "claude run without network")
        self.assertEqual(code, 0, output)

    def test_INSTALL_DIST_AC06_every_home_is_a_fresh_temp_dir_never_the_real_one(self) -> None:
        # INSTALL-DIST-AC06 Then/And: an empty HOME in a temporary folder; never the real HOME.
        fake = FakeRun()
        self.check(fake)
        self.assertTrue(fake.calls, "run was never called")
        real = Path(self.real_home).resolve()
        temp_root = Path(tempfile.gettempdir()).resolve()
        for argv, env, _ in fake.calls:
            self.assertIn("HOME", env, f"no HOME in env for {words(argv)}")
            home = Path(env["HOME"]).resolve()
            self.assertNotEqual(home, real, f"real HOME used for {words(argv)}")
            self.assertNotIn(real, home.parents, f"HOME inside the real HOME for {words(argv)}")
            self.assertIn(temp_root, home.parents, f"HOME {home} not in a temporary folder")
        for first_home, entries in fake.homes_first_seen.items():
            self.assertEqual(entries, [], f"HOME {first_home} was not empty at its first use")
        self.assertGreaterEqual(
            len(fake.homes_first_seen), PATH_COUNT + 1, "want one HOME per path plus the teammate's"
        )
        self.assertEqual(os.listdir(self.real_home), [], "the real HOME was touched")

    def test_INSTALL_DIST_AC06_child_env_drops_vars_that_point_into_the_real_home(self) -> None:
        # INSTALL-DIST-AC06 And: never touches the real HOME; inherited variables that
        # point pip, git or Python user files into the real HOME are not passed on.
        home_vars = {
            "PIP_CACHE_DIR": os.path.join(self.real_home, ".cache", "pip"),
            "GIT_CONFIG_GLOBAL": os.path.join(self.real_home, ".gitconfig"),
            "GIT_DIR": os.path.join(self.real_home, "repo", ".git"),
            "PYTHONUSERBASE": os.path.join(self.real_home, ".local"),
        }
        fake = FakeRun()
        with mock.patch.dict(os.environ, home_vars):
            self.check(fake)
        self.assertTrue(fake.calls, "run was never called")
        for argv, env, _ in fake.calls:
            kept = sorted(key for key in home_vars if key in env)
            self.assertEqual(kept, [], f"env for {words(argv)} keeps {kept}")

    def test_INSTALL_DIST_AC06_refuses_a_temp_root_under_the_real_home(self) -> None:
        # INSTALL-DIST-AC06 And: never touches the real HOME; when the temporary folder
        # lies under the real HOME, no command runs and the check exits non-zero.
        fake_home = Path(self.real_home).resolve()
        temp_under_home = fake_home / "tmp"
        temp_under_home.mkdir()
        fake = FakeRun()
        out = io.StringIO()
        with (
            mock.patch.dict(os.environ, {"HOME": str(fake_home), "TMPDIR": str(temp_under_home)}),
            mock.patch.object(tempfile, "tempdir", str(temp_under_home)),
            mock.patch.object(tempfile, "gettempdir", lambda: str(temp_under_home)),
            mock.patch.object(Path, "home", classmethod(lambda cls: fake_home)),
            mock.patch.object(self.module, "run", fake),
            mock.patch.object(self.module, "have_claude", lambda: True),
            mock.patch.object(self.module, "have_network", lambda: True),
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(out),
        ):
            try:
                code = self.module.main([])
            except SystemExit as stop:
                code = stop.code if isinstance(stop.code, int) else 1
                if stop.code and not isinstance(stop.code, int):
                    out.write(str(stop.code))
        output = out.getvalue()
        ran = [words(argv) for argv, _, _ in fake.calls]
        self.assertEqual(ran, [], "commands ran with a temporary folder under the real HOME")
        self.assertNotEqual(
            code, 0, f"exit 0 with a temporary folder under the real HOME:\n{output}"
        )
        said = " ".join(output.lower().split())
        self.assertIn(
            "home", said, f"no message says the temporary folder is under HOME:\n{output}"
        )
        self.assertTrue(
            any(word in said for word in ("temp", "tmp")),
            f"the message does not name the temporary folder:\n{output}",
        )


class InstallCheckWiringTest(unittest.TestCase):
    """INSTALL-DIST-AC06 Given/And: the Makefile target and the release step."""

    def test_INSTALL_DIST_AC06_makefile_install_check_runs_the_script(self) -> None:
        # INSTALL-DIST-AC06 Given: `make install-check` runs scripts/install_check.py.
        self.assertTrue(MAKEFILE.is_file())
        recipe = " ".join(make_recipe("install-check"))
        self.assertIn(
            "scripts/install_check.py",
            recipe,
            "Makefile has no install-check target running the script",
        )

    def test_INSTALL_DIST_AC06_contributing_release_steps_list_it_next_to_tool_live(self) -> None:
        # INSTALL-DIST-AC06 And: CONTRIBUTING's release steps list it next to `make tool-live`.
        text = CONTRIBUTING.read_text(encoding="utf-8")
        start = text.find("## Commits, versions and pull requests")
        self.assertNotEqual(start, -1, "release section missing from CONTRIBUTING.md")
        end = re.compile(r"^#{2,3} ", re.M).search(text, start + 3)
        section = text[start : end.start() if end else len(text)]
        bullets = [" ".join(b.replace("`", "").split()) for b in re.split(r"\n- ", section)]
        tool_live = [i for i, b in enumerate(bullets) if "make tool-live" in b]
        self.assertTrue(tool_live, "no `make tool-live` release step")
        near = bullets[max(tool_live[0] - 1, 0) : tool_live[0] + 2]
        self.assertTrue(
            any("make install-check" in b for b in near),
            "`make install-check` not listed next to `make tool-live`",
        )

    def test_INSTALL_DIST_AC06_contributing_runs_install_check_before_make_release(self) -> None:
        # INSTALL-DIST-AC06 And: run before a release; the `@v<version>` and
        # `#dist-v<version>` rows need the published tag, so the step comes before
        # `make release` (which bumps __version__ to a not-yet-tagged one).
        text = CONTRIBUTING.read_text(encoding="utf-8")
        bullets = [" ".join(b.replace("`", "").split()) for b in re.split(r"\n\s*- ", text)]
        named = [b for b in bullets if "make install-check" in b]
        self.assertTrue(named, "no CONTRIBUTING.md bullet names `make install-check`")
        self.assertTrue(
            any(re.search(r"\bbefore (you run |running )?make release\b", b) for b in named),
            "the `make install-check` bullet does not say it runs before `make release`",
        )


if __name__ == "__main__":
    unittest.main()
