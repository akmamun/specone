"""Tests for ACTION-HARDENING: review Action fixes from the v0.21.0 audit.

ACTION-HARDENING-AC01: `inputs.config_specs_dir(root)` reads
`.specone/config.toml` only when it is a regular file inside the checkout: a
symlinked `.specone` folder (leading outside or inside the checkout) and a
symlinked `config.toml` are ignored like a missing file, so the default specs
folder is used.

ACTION-HARDENING-AC02: a `spec.md` (head or base tree), another file the spec
map reads as text, or `.specone/config.toml` that is not UTF-8 makes
`mapping.build_map` / `config_specs_dir` raise `ReviewError` naming the
repo-relative path, so `cli.main` prints one `specone-review: error:` line
and returns 1, with no Python traceback.

The code under test is called inside each test, and an escaping
`UnicodeDecodeError` is turned into an assertion failure.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import tempfile
import unittest
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any
from unittest import mock

from specone_review import cli, inputs, mapping, run
from specone_review.diff import FileDiff
from specone_review.errors import ReviewError
from specone_review.specone_cli import SpeconeCli
from tests import test_review_map as review_map
from tests.support.fake_specone import TreeSpeconeRunner
from tests.test_action_io import input_env, no_network_no_subprocess, pull_request_payload

CONFIG_REL = ".specone/config.toml"
NOT_UTF8 = b"\xff\xfe\x80 not utf-8 \xc3\x28\n"


def symlink_or_skip(case: unittest.TestCase, target: str | Path, link: Path) -> None:
    """Makes a symlink, or skips the test where symlinks are not allowed."""
    try:
        os.symlink(target, link)
    except (OSError, NotImplementedError):
        case.skipTest("os.symlink is not available here")


def write_config(folder: Path, specs_dir: str) -> Path:
    """Writes a `config.toml` that sets `specs_dir` into `folder`."""
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "config.toml"
    path.write_text(f'specs_dir = "{specs_dir}"\n', encoding="utf-8")
    return path


def read_config(case: unittest.TestCase, root: Path) -> str | None:
    """Calls `config_specs_dir`, failing the test on an escaping decode error."""
    try:
        return inputs.config_specs_dir(root)
    except UnicodeDecodeError:
        case.fail("config_specs_dir let a UnicodeDecodeError escape")


def run_cli(
    case: unittest.TestCase, workspace: Path, run_effect: Callable[..., int] | None = None
) -> tuple[int, str, mock.Mock]:
    """Runs `cli.main` on `workspace` with `run.run` faked; returns code, stderr, fake.

    Any exception that escapes `cli.main` (a traceback in the Action log)
    fails the test.
    """
    event_path = workspace.parent / "event.json"
    event_path.write_text(json.dumps(pull_request_payload(fork=False)), encoding="utf-8")
    env = {
        **input_env(),
        "GITHUB_EVENT_NAME": "pull_request",
        "GITHUB_EVENT_PATH": str(event_path),
        "GITHUB_REPOSITORY": "owner/repo",
        "GITHUB_WORKSPACE": str(workspace),
    }
    fake_run = mock.Mock(side_effect=run_effect or (lambda *a, **k: 0))
    stderr = io.StringIO()
    with (
        mock.patch.dict(os.environ, env, clear=True),
        no_network_no_subprocess(),
        mock.patch.object(run, "run", fake_run),
        contextlib.redirect_stderr(stderr),
    ):
        try:
            code = cli.main([])
        except Exception as err:  # any escape is the failure under test
            case.fail(f"cli.main raised {type(err).__name__} instead of one error line")
    return code, stderr.getvalue(), fake_run


def assert_one_error_line(case: unittest.TestCase, code: int, stderr: str, rel: str) -> None:
    """Checks exit 1 and exactly one `specone-review: error:` line naming `rel`."""
    case.assertEqual(code, 1, stderr)
    case.assertNotIn("Traceback", stderr)
    lines = stderr.strip().splitlines()
    case.assertEqual(len(lines), 1, stderr)
    case.assertTrue(lines[0].startswith("specone-review: error: "), lines[0])
    case.assertIn(rel, lines[0])


# --- ACTION-HARDENING-AC01: the config is read only from inside the checkout


class ConfigInsideCheckoutTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.root = self.tmp / "checkout"
        self.root.mkdir()

    def test_ACTION_HARDENING_AC01_regular_config_is_read(self) -> None:
        write_config(self.root / ".specone", "docs/specs")
        self.assertEqual(read_config(self, self.root), "docs/specs")

    def test_ACTION_HARDENING_AC01_specone_folder_symlink_outside_is_ignored(self) -> None:
        outside = self.tmp / "outside"
        write_config(outside, "elsewhere/specs")
        symlink_or_skip(self, outside, self.root / ".specone")
        self.assertIsNone(read_config(self, self.root))

    def test_ACTION_HARDENING_AC01_specone_folder_symlink_inside_is_ignored(self) -> None:
        write_config(self.root / "real-config", "inside/specs")
        symlink_or_skip(self, "real-config", self.root / ".specone")
        self.assertIsNone(read_config(self, self.root))

    def test_ACTION_HARDENING_AC01_config_symlink_outside_is_ignored(self) -> None:
        outside = write_config(self.tmp / "outside", "elsewhere/specs")
        (self.root / ".specone").mkdir()
        symlink_or_skip(self, outside, self.root / ".specone" / "config.toml")
        self.assertIsNone(read_config(self, self.root))

    def test_ACTION_HARDENING_AC01_config_symlink_inside_and_huge_config_still_ignored(
        self,
    ) -> None:
        folder = self.root / ".specone"
        write_config(self.root / "other", "inside/specs")
        folder.mkdir()
        symlink_or_skip(self, "../other/config.toml", folder / "config.toml")
        self.assertIsNone(read_config(self, self.root))
        (folder / "config.toml").unlink()
        big = 'specs_dir = "big/specs"\n' + "#" * inputs.MAX_CONFIG_BYTES + "\n"
        (folder / "config.toml").write_text(big, encoding="utf-8")
        self.assertIsNone(read_config(self, self.root))

    def test_ACTION_HARDENING_AC01_action_uses_default_specs_path_for_outside_folder(
        self,
    ) -> None:
        outside = self.tmp / "outside"
        write_config(outside, "elsewhere/specs")
        symlink_or_skip(self, outside, self.root / ".specone")
        code, stderr, fake_run = run_cli(self, self.root)
        self.assertEqual(code, 0, stderr)
        fake_run.assert_called_once()
        self.assertEqual(fake_run.call_args.args[0].specs_path, inputs.DEFAULT_SPECS_PATH)


# --- ACTION-HARDENING-AC02: a non-UTF-8 file gives a one-line error -------


class ConfigNotUtf8Test(unittest.TestCase):
    def test_ACTION_HARDENING_AC02_non_utf8_config_gives_one_error_line(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "checkout"
            (root / ".specone").mkdir(parents=True)
            (root / CONFIG_REL).write_bytes(b'specs_dir = "' + NOT_UTF8 + b'"\n')
            code, stderr, fake_run = run_cli(self, root)
        assert_one_error_line(self, code, stderr, CONFIG_REL)
        fake_run.assert_not_called()


class SpecMapNotUtf8Test(review_map.MapCase):
    """Builds valid trees, then overwrites one file with non-UTF-8 bytes."""

    def bad_trees(
        self, head: Mapping[str, bytes], *, bad: Sequence[tuple[str, str]]
    ) -> tuple[Path, Path, list[FileDiff]]:
        """Writes the trees, then makes each (tree name, path) in `bad` non-UTF-8."""
        base_dir, head_dir, diff = self.trees(review_map.base_files(), head)
        for tree, rel in bad:
            ((base_dir if tree == "base" else head_dir) / rel).write_bytes(NOT_UTF8)
        return base_dir, head_dir, diff

    def map_error(
        self,
        base_dir: Path,
        head_dir: Path,
        diff: Sequence[FileDiff],
        trees: Mapping[str, Mapping[str, Any]],
        rel: str,
    ) -> None:
        """Checks `build_map` raises a `ReviewError` naming `rel`, and the CLI line."""
        specone = SpeconeCli(["specone"], TreeSpeconeRunner(trees))

        def build(*_args: Any, **_kwargs: Any) -> int:
            mapping.build_map(base_dir, head_dir, diff, specone, review_map.SPECS)
            return 0

        try:
            with no_network_no_subprocess():
                build()
        except ReviewError as err:
            self.assertEqual(err.exit_code, 1)
            self.assertIn(rel, str(err))
        except UnicodeDecodeError:
            self.fail(f"build_map let a UnicodeDecodeError escape for {rel}")
        else:
            self.fail(f"build_map read non-UTF-8 {rel} without an error")
        workspace = self.tmp / "workspace"
        workspace.mkdir(exist_ok=True)
        code, stderr, _fake_run = run_cli(self, workspace, build)
        assert_one_error_line(self, code, stderr, rel)

    def test_ACTION_HARDENING_AC02_non_utf8_head_spec_gives_one_error_line(self) -> None:
        changed = review_map.login_md().replace("Good password", "Strong password").encode()
        rel = review_map.LOGIN_SPEC
        base_dir, head_dir, diff = self.bad_trees(
            self.head_with({rel: changed}), bad=[("head", rel)]
        )
        self.map_error(base_dir, head_dir, diff, self.specone_trees(head_dir), rel)

    def test_ACTION_HARDENING_AC02_non_utf8_base_spec_gives_one_error_line(self) -> None:
        changed = review_map.login_md().replace("Good password", "Strong password").encode()
        rel = review_map.LOGIN_SPEC
        base_dir, head_dir, diff = self.bad_trees(
            self.head_with({rel: changed}), bad=[("base", rel)]
        )
        self.map_error(base_dir, head_dir, diff, self.specone_trees(head_dir), rel)

    def test_ACTION_HARDENING_AC02_non_utf8_spec_read_by_front_matter_fallback(self) -> None:
        # Without `specone map`, every spec.md under specs-path is read for its globs.
        rel = review_map.SIGNUP_SPEC
        head = self.head_with({"src/auth.py": b"def login(user, password):\n    return True\n"})
        base_dir, head_dir, diff = self.bad_trees(head, bad=[("head", rel), ("base", rel)])
        trees = self.specone_trees(head_dir, with_map=False)
        self.map_error(base_dir, head_dir, diff, trees, rel)

    def test_ACTION_HARDENING_AC02_non_utf8_mapped_spec_of_changed_code(self) -> None:
        # `specone map` names the spec of a changed code file; its unchanged
        # spec.md is read for the touched ACs.
        rel = review_map.LOGIN_SPEC
        head = self.head_with({"src/auth.py": b"def login(user, password):\n    return True\n"})
        base_dir, head_dir, diff = self.bad_trees(head, bad=[("head", rel), ("base", rel)])
        trees = self.specone_trees(head_dir)

        def handle(files: Sequence[str]) -> dict[str, Any]:
            owners = review_map.DEFAULT_OWNERS
            mapped = [{"file": f, "specs": sorted(owners[f])} for f in files if f in owners]
            return {
                "schema": "specone.map/1",
                "ok": True,
                "files": mapped,
                "specs": [{"id": "LOGIN", "file": rel, "acs": []}],
                "unmapped": [f for f in files if f not in owners],
            }

        for name in ("base", "head"):
            trees[name]["map"] = handle
        self.map_error(base_dir, head_dir, diff, trees, rel)


if __name__ == "__main__":
    unittest.main()
