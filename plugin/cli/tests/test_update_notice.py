"""Tests for UPDATE-NOTICE: specone tells the user when a newer release is out."""

from __future__ import annotations

import io
import json
import os
import tempfile
import threading
import time
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from specone import __version__, update
from tests.support import run_cli
from tests.test_approve import ApproveCase

NEWER = "v99.0.0"


def response(tag: str) -> io.BytesIO:
    return io.BytesIO(json.dumps({"tag_name": tag}).encode("utf-8"))


class UpdateCase(ApproveCase):
    """A project and an empty cache folder, with the check turned on."""

    def setUp(self) -> None:
        super().setUp()
        self.cache = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        env = {k: v for k, v in os.environ.items() if k not in ("SPECONE_NO_UPDATE_CHECK", "CI")}
        env["XDG_CACHE_HOME"] = str(self.cache)
        env["LOCALAPPDATA"] = str(self.cache)
        self.enterContext(mock.patch.dict(os.environ, env, clear=True))
        self.root = self.project()

    def next_json(self, opener: Any) -> dict[str, Any]:
        with mock.patch("urllib.request.urlopen", opener):
            code, out, err = run_cli(["next", "--root", str(self.root), "--json"])
        self.assertEqual(code, 0, (out, err))
        payload: dict[str, Any] = json.loads(out)
        return payload

    def cache_file(self) -> Path:
        return self.cache / "specone" / "latest-release.json"


class CheckAC01Test(UpdateCase):
    def test_UPDATE_NOTICE_AC01_one_request_then_cached_for_a_day(self) -> None:
        opener = mock.Mock(side_effect=lambda *a, **k: response(NEWER))
        first = self.next_json(opener)
        second = self.next_json(opener)
        self.assertEqual(opener.call_count, 1)
        self.assertEqual(first["update"]["latest"], "99.0.0")
        self.assertEqual(second["update"], first["update"])
        request = opener.call_args.args[0]
        self.assertEqual(request.full_url, update.URL)
        self.assertEqual(request.header_items(), [("User-agent", f"specone/{__version__}")])
        self.assertEqual(opener.call_args.kwargs["timeout"], 2)

    def test_UPDATE_NOTICE_AC01_old_cache_asks_again(self) -> None:
        self.cache_file().parent.mkdir(parents=True)
        old = time.time() - 25 * 3600
        self.cache_file().write_text(json.dumps({"checked_at": old, "latest": "1.0.0"}))
        opener = mock.Mock(side_effect=lambda *a, **k: response(NEWER))
        self.assertEqual(self.next_json(opener)["update"]["latest"], "99.0.0")
        self.assertEqual(opener.call_count, 1)

    def test_UPDATE_NOTICE_AC01_failure_is_silent_and_cached(self) -> None:
        opener = mock.Mock(side_effect=OSError("offline"))
        first = self.next_json(opener)
        second = self.next_json(opener)
        self.assertIsNone(first["update"])
        self.assertIsNone(second["update"])
        self.assertEqual(opener.call_count, 1)

    def test_UPDATE_NOTICE_AC01_bad_json_shows_nothing(self) -> None:
        opener = mock.Mock(side_effect=lambda *a, **k: io.BytesIO(b"not json"))
        self.assertIsNone(self.next_json(opener)["update"])

    def test_UPDATE_NOTICE_AC01_unwritable_cache_shows_nothing_extra(self) -> None:
        with mock.patch.dict(os.environ, {"SPECONE_NO_UPDATE_CHECK": "1"}):
            plain = self.next_json(mock.Mock(side_effect=AssertionError))
        (self.cache / "specone").write_text("a file, not a folder")
        opener = mock.Mock(side_effect=lambda *a, **k: response(NEWER))
        with mock.patch("urllib.request.urlopen", opener):
            code, out, err = run_cli(["next", "--root", str(self.root), "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertEqual(json.loads(out), plain)
        opener = mock.Mock(side_effect=OSError("offline"))
        with mock.patch("urllib.request.urlopen", opener):
            code, out, err = run_cli(["next", "--root", str(self.root), "--json"])
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(json.loads(out), plain)

    def test_UPDATE_NOTICE_AC01_no_home_folder_shows_nothing(self) -> None:
        for name in ("XDG_CACHE_HOME", "LOCALAPPDATA"):
            os.environ.pop(name, None)
        home = mock.patch.object(Path, "home", side_effect=RuntimeError("no home"))
        opener = mock.Mock(side_effect=lambda *a, **k: response(NEWER))
        with home, mock.patch("urllib.request.urlopen", opener):
            code, out, err = run_cli(["next", "--root", str(self.root), "--json"])
        self.assertEqual((code, err), (0, ""), out)
        self.assertIsNone(json.loads(out)["update"])

    def test_UPDATE_NOTICE_AC01_slow_request_stops_at_the_deadline(self) -> None:
        # UPDATE-NOTICE-AC01 (review F1): the 2 seconds bound the whole request
        # (a slow DNS answer or a slow-drip body), not each socket operation.
        release = threading.Event()
        self.addCleanup(release.set)

        def slow(*_args: object, **_kwargs: object) -> io.BytesIO:
            release.wait(10)
            return response(NEWER)

        with mock.patch.object(update, "DEADLINE_S", 0.2):
            start = time.monotonic()
            payload = self.next_json(mock.Mock(side_effect=slow))
            elapsed = time.monotonic() - start
        self.assertIsNone(payload["update"])
        self.assertLess(elapsed, 5)
        cached = json.loads(self.cache_file().read_text(encoding="utf-8"))
        self.assertIsNone(cached["latest"])

    def test_UPDATE_NOTICE_AC01_oversized_response_shows_nothing(self) -> None:
        big = json.dumps({"tag_name": NEWER, "pad": "x" * (2 * 1024 * 1024)}).encode("utf-8")
        opener = mock.Mock(side_effect=lambda *a, **k: io.BytesIO(big))
        self.assertIsNone(self.next_json(opener)["update"])


class OffAC02Test(UpdateCase):
    def test_UPDATE_NOTICE_AC02_env_ci_and_config_turn_it_off(self) -> None:
        cases = [
            {"SPECONE_NO_UPDATE_CHECK": "1"},
            {"SPECONE_NO_UPDATE_CHECK": "yes"},
            {"CI": "true"},
            {"CI": "FALSE"},
        ]
        for extra in cases:
            with self.subTest(env=extra), mock.patch.dict(os.environ, extra):
                opener = mock.Mock(side_effect=AssertionError("no request"))
                self.assertIsNone(self.next_json(opener)["update"])
                self.assertFalse(self.cache_file().exists())

    def test_UPDATE_NOTICE_AC02_zero_and_false_keep_it_on(self) -> None:
        for extra in ({"SPECONE_NO_UPDATE_CHECK": "0"}, {"CI": "false"}):
            with self.subTest(env=extra), mock.patch.dict(os.environ, extra):
                self.cache_file().unlink(missing_ok=True)
                opener = mock.Mock(side_effect=lambda *a, **k: response(NEWER))
                self.assertIsNotNone(self.next_json(opener)["update"])

    def test_UPDATE_NOTICE_AC02_config_turns_it_off(self) -> None:
        config = self.root / ".specone" / "config.toml"
        config.write_text(config.read_text() + "\n[updates]\ncheck = false\n")
        opener = mock.Mock(side_effect=AssertionError("no request"))
        self.assertIsNone(self.next_json(opener)["update"])

    def test_UPDATE_NOTICE_AC02_other_commands_never_ask(self) -> None:
        opener = mock.Mock(side_effect=AssertionError("no request"))
        with mock.patch("urllib.request.urlopen", opener):
            run_cli(["context", "DEMO", "--root", str(self.root), "--json"])
            run_cli(["status", "--root", str(self.root), "--json"])
        opener.assert_not_called()


class NoticeAC03Test(UpdateCase):
    def test_UPDATE_NOTICE_AC03_notice_above_next_step_fields_unchanged(self) -> None:
        with mock.patch.dict(os.environ, {"SPECONE_NO_UPDATE_CHECK": "1"}):
            plain = self.next_json(mock.Mock(side_effect=AssertionError))
        payload = self.next_json(mock.Mock(side_effect=lambda *a, **k: response(NEWER)))
        for key in ("action", "command", "cli_command", "owner_command", "reason"):
            self.assertEqual(payload[key], plain[key], key)
        self.assertEqual(payload["update"]["current"], __version__)
        with mock.patch("urllib.request.urlopen", mock.Mock(side_effect=AssertionError)):
            code, out, _ = run_cli(["next", "--root", str(self.root)])
        self.assertEqual(code, 0)
        lines = out.rstrip().splitlines()
        index = lines.index(payload["update"]["text"])
        self.assertLess(index, len(lines) - 1, "the notice is above the next step")

    def test_UPDATE_NOTICE_AC03_equal_lower_or_odd_tags_show_nothing(self) -> None:
        for tag in (f"v{__version__}", "v0.0.1", "v99.0.0-rc1", "dist-v99.0.0", "99"):
            with self.subTest(tag=tag):
                self.cache_file().unlink(missing_ok=True)
                opener = mock.Mock(side_effect=lambda *a, t=tag, **k: response(t))
                self.assertIsNone(self.next_json(opener)["update"])

    def test_UPDATE_NOTICE_AC03_future_or_broken_cache_counts_as_missing(self) -> None:
        self.cache_file().parent.mkdir(parents=True, exist_ok=True)
        for content in (
            json.dumps({"checked_at": time.time() + 3600, "latest": "1.0.0"}),
            "{broken",
        ):
            with self.subTest(content=content[:20]):
                self.cache_file().write_text(content)
                opener = mock.Mock(side_effect=lambda *a, **k: response(NEWER))
                self.assertEqual(self.next_json(opener)["update"]["latest"], "99.0.0")
                self.assertEqual(opener.call_count, 1)


class OwnerNoCheckAC02Test(UpdateCase):
    def test_UPDATE_NOTICE_AC02_owner_step_makes_no_request(self) -> None:
        # UPDATE-NOTICE-AC02: only `specone next` checks; an owner step that shows
        # the next step makes no request.
        opener = mock.Mock(side_effect=lambda *a, **k: response(NEWER))
        with (
            mock.patch("urllib.request.urlopen", opener),
            mock.patch("sys.stdin", io.StringIO("NOPE\n")),
        ):
            run_cli(["owner", "approve", "--root", str(self.root), "--exit-zero"])
        self.assertEqual(opener.call_count, 0)
        self.assertFalse(self.cache_file().exists())


class HowAC04Test(unittest.TestCase):
    def test_UPDATE_NOTICE_AC04_text_per_install_type(self) -> None:
        root = Path("/work/app")
        cases = {
            Path("/home/u/.claude/plugins/cache/specone/specone/0.31.0/cli/src/specone"): (
                # UPDATE-NOTICE-AC04 amended by INSTALL-DIST (INSTALL-DIST-AC03).
                "`claude plugin marketplace update specone`, then "
                "`claude plugin update specone@specone` (`--scope project` for a project "
                "install), restart, then `/specone:init` (pinned `#dist-v...` install: "
                "`claude plugin marketplace remove specone`, then "
                "`/plugin install specone --marketplace visieai/specone#dist`)"
            ),
            root / "tools" / "specone" / "plugin" / "cli" / "src" / "specone": (
                "`git submodule update --remote tools/specone`, then "
                "`.specone/bin/specone init` (docs/install.md)"
            ),
            Path("/home/u/.local/share/uv/tools/specone/lib/specone"): (
                '`uv tool install --force "git+https://github.com/visieai/specone.git'
                '@v99.0.0#subdirectory=plugin/cli"`, then `specone init` '
                "(pipx and `@dist`: docs/install.md)"
            ),
        }
        env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE_")}
        # The submodule path comes from .gitmodules (init's submodule_cli).
        gitmodules_cli = root.resolve() / "tools" / "specone" / "plugin" / "cli" / "bin" / "specone"
        for where, how in cases.items():
            with (
                self.subTest(where=str(where)),
                mock.patch.dict(os.environ, env, clear=True),
                mock.patch("specone.init.submodule_cli", return_value=gitmodules_cli),
            ):
                text = update.notice_text("99.0.0", "0.31.0", where, root)
                self.assertEqual(text, f"specone 99.0.0 is out (you have 0.31.0). Update: {how}")

    def test_UPDATE_NOTICE_AC04_plugin_found_like_init_finds_it(self) -> None:
        # A moved plugin cache (CLAUDE_CODE_PLUGIN_CACHE_DIR) is still a plugin install.
        with tempfile.TemporaryDirectory() as tmp:
            cache = Path(tmp).resolve() / "plugin-cache"
            where = cache / "cache" / "specone" / "specone" / "0.31.0" / "cli" / "src" / "specone"
            env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE_")}
            env["CLAUDE_CODE_PLUGIN_CACHE_DIR"] = str(cache)
            with mock.patch.dict(os.environ, env, clear=True):
                text = update.notice_text("99.0.0", "0.31.0", where, Path("/work/app"))
        # INSTALL-DIST-AC03: the plugin text names `#dist`, never a pinned tag.
        self.assertIn("claude plugin update specone@specone", text)
        self.assertIn("visieai/specone#dist`", text)
        self.assertNotIn("#dist-v99.0.0", text)

    def test_UPDATE_NOTICE_AC04_project_venv_install_is_not_a_submodule(self) -> None:
        # A uv/pip install in a venv inside the project is not run through a submodule.
        root = Path("/work/app")
        where = root / ".venv" / "lib" / "python3.12" / "site-packages" / "specone"
        env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE_")}
        with mock.patch.dict(os.environ, env, clear=True):
            text = update.notice_text("99.0.0", "0.31.0", where, root)
        self.assertIn('`uv tool install --force "git+https://github.com/visieai/specone.git', text)
        self.assertNotIn("git submodule", text)

    def test_UPDATE_NOTICE_AC04_submodule_path_from_gitmodules(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            folder = root / "vendor" / "specone"
            (folder / "plugin" / "cli" / "bin").mkdir(parents=True)
            (folder / "plugin" / "cli" / "bin" / "specone").write_text("", encoding="utf-8")
            (folder / "specone").write_text("", encoding="utf-8")
            (root / ".gitmodules").write_text(
                '[submodule "specone"]\n\tpath = vendor/specone\n', encoding="utf-8"
            )
            where = folder / "plugin" / "cli" / "src" / "specone"
            text = update.notice_text("99.0.0", "0.31.0", where, root)
        self.assertIn(
            "`git submodule update --remote vendor/specone`, then `.specone/bin/specone init`",
            text,
        )

    def test_UPDATE_NOTICE_AC04_no_gitmodules_entry_gives_no_submodule_line(self) -> None:
        # A project copy below the root with no specone entry in .gitmodules:
        # the submodule path comes only from .gitmodules, so no submodule line.
        root = Path("/work/app")
        where = root / "vendor" / "specone" / "plugin" / "cli" / "src" / "specone"
        env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE_")}
        with mock.patch.dict(os.environ, env, clear=True):
            text = update.notice_text("99.0.0", "0.31.0", where, root)
        self.assertNotIn("git submodule", text)
        self.assertIn('`uv tool install --force "git+https://github.com/visieai/specone.git', text)

    def test_UPDATE_NOTICE_AC04_checkout_at_root_is_not_a_submodule(self) -> None:
        # Running from a specone checkout at the project root (no .gitmodules
        # entry, no submodule folder): no made-up submodule path.
        root = Path("/work/specone")
        where = root / "plugin" / "cli" / "src" / "specone"
        env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE_")}
        with mock.patch.dict(os.environ, env, clear=True):
            text = update.notice_text("99.0.0", "0.31.0", where, root)
        self.assertNotIn("git submodule", text)
        self.assertIn('`uv tool install --force "git+https://github.com/visieai/specone.git', text)


if __name__ == "__main__":
    unittest.main()
