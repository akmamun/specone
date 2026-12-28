"""Tests for FIX-BATCH-SIX: small CLI and skill bugs from the 2026-12-28 review.

Every test name carries the AC it covers.
"""

from __future__ import annotations

import os
import re
import stat
import sys
import tempfile
import threading
import time
import tomllib
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from specone import audit, state, workflow
from tests.support import make_project, run_cli

REPO = Path(__file__).resolve().parents[3]
PLUGIN = REPO / "plugin"
TEMPLATES = PLUGIN / "cli" / "src" / "specone" / "templates"
# A plain YAML value must not hold `: ` or ` #`; quoted, block and flow values may.
PLAIN = re.compile(r"""^([A-Za-z_-]+):[ \t]+([^"'|>\[{\s].*)$""")


def front_lines(path: Path) -> list[str]:
    """The front matter lines of a Markdown file, or [] without front matter."""
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0] != "---":
        return []
    return lines[1 : lines.index("---", 1)]


class FrontMatterTest(unittest.TestCase):
    def files(self) -> list[Path]:
        found = [*PLUGIN.glob("skills/*/SKILL.md"), *PLUGIN.glob("agents/*.md")]
        found += [*TEMPLATES.glob("skills/*/SKILL.md"), *TEMPLATES.glob("skills/*/references/*.md")]
        self.assertGreater(len(found), 20)
        return found

    def test_FIX_BATCH_SIX_AC01_plain_values_hold_no_colon_space_or_comment(self) -> None:
        for path in self.files():
            for line in front_lines(path):
                match = PLAIN.match(line)
                with self.subTest(file=str(path.relative_to(REPO)), line=line):
                    if match:
                        self.assertNotIn(": ", match[2])
                        self.assertNotIn(" #", match[2])

    def test_FIX_BATCH_SIX_AC01_descriptions_read_the_same(self) -> None:
        want = {
            "spec": "Turn your feature idea into tested, working code: write the spec, get your "
            "OK, then build and review it. Or give a spec ID to pick up where you left off.",
            "fix": "Fix a bug the safe way: write down what should happen, prove the bug with a "
            "failing test, then fix the code. Use when something works wrong.",
        }
        for name, text in want.items():
            for path in (
                PLUGIN / "skills" / name / "SKILL.md",
                TEMPLATES / "skills" / f"specone-{name}" / "SKILL.md",
            ):
                with self.subTest(path=str(path.relative_to(REPO))):
                    line = next(x for x in front_lines(path) if x.startswith("description:"))
                    value = line.removeprefix("description:").strip()
                    if value[:1] in ("'", '"') and value[-1:] == value[:1]:
                        value = value[1:-1]  # one pair of outer quotes, as YAML reads it
                    self.assertEqual(value, text)


class NewCleanupTest(unittest.TestCase):
    def setUp(self) -> None:
        self.root = make_project(Path(self.enterContext(tempfile.TemporaryDirectory())), {})
        self.folder = self.root / "specs" / "features" / "pwreset"

    def new(self) -> int:
        code, _out, _err = run_cli(["new", "PWRESET", "--title", "Reset", "--root", str(self.root)])
        return code

    def test_FIX_BATCH_SIX_AC02_failed_spec_write_removes_the_folder(self) -> None:
        real = Path.write_text

        def fail_spec(path: Path, *args: Any, **kwargs: Any) -> int:
            if path.name == "spec.md":
                raise PermissionError("denied")
            return real(path, *args, **kwargs)

        with mock.patch.object(Path, "write_text", fail_spec):
            self.assertNotEqual(self.new(), 0)
        self.assertFalse(self.folder.exists())
        self.assertEqual(self.new(), 0)
        self.assertTrue((self.folder / "spec.md").is_file())

    def test_FIX_BATCH_SIX_AC02_failed_state_write_removes_the_folder(self) -> None:
        with mock.patch.object(workflow, "create_state", side_effect=OSError("disk full")):
            self.assertNotEqual(self.new(), 0)
        self.assertFalse(self.folder.exists())
        self.assertEqual(self.new(), 0)


class WaiveLockTest(unittest.TestCase):
    def setUp(self) -> None:
        self.root = make_project(Path(self.enterContext(tempfile.TemporaryDirectory())), {})

    def waive(self, ident: str) -> None:
        argv = ["audit", "waive", ident, "--reason", "not reachable", "--by", "t"]
        code, out, err = run_cli([*argv, "--root", str(self.root)])
        self.assertEqual(code, 0, out + err)

    def test_FIX_BATCH_SIX_AC03_two_overlapping_waives_keep_both(self) -> None:
        real = audit.load_waivers

        def slow_load(*args: Any, **kwargs: Any) -> Any:
            loaded = real(*args, **kwargs)
            time.sleep(0.3)  # without the lock, the other waive loads the same old file
            return loaded

        with mock.patch.object(audit, "load_waivers", slow_load):
            runs = [
                threading.Thread(target=self.waive, args=(ident,))
                for ident in ("GHSA-aaaa-bbbb-0001", "GHSA-aaaa-bbbb-0002")
            ]
            for run in runs:
                run.start()
            for run in runs:
                run.join()
        stored = tomllib.loads((self.root / audit.WAIVER_FILE).read_text(encoding="utf-8"))
        ids = sorted(entry["id"] for entry in next(iter(stored.values())))
        self.assertEqual(ids, ["GHSA-aaaa-bbbb-0001", "GHSA-aaaa-bbbb-0002"])

    @unittest.skipIf(sys.platform == "win32", "flock check")
    def test_FIX_BATCH_SIX_AC03_read_and_write_under_the_lock(self) -> None:
        import fcntl

        lock = self.root / (audit.WAIVER_FILE + ".lock")
        held: list[bool] = []
        real = audit.write_waivers

        def check_write(*args: Any, **kwargs: Any) -> None:
            with open(lock, "a+b") as handle:  # a second open file: blocked while held
                try:
                    fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    held.append(True)
                else:
                    fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
                    held.append(False)
            real(*args, **kwargs)

        with mock.patch.object(audit, "write_waivers", check_write):
            self.waive("GHSA-aaaa-bbbb-0003")
        self.assertEqual(held, [True])


class UmaskTest(unittest.TestCase):
    def test_FIX_BATCH_SIX_AC04_write_never_calls_umask(self) -> None:
        current = os.umask(0o022)
        os.umask(current)
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        with mock.patch.object(os, "umask", side_effect=AssertionError("umask called")) as umask:
            state.write_text_atomic(folder / "a.txt", "a\n")
        umask.assert_not_called()
        mode = stat.S_IMODE((folder / "a.txt").stat().st_mode)
        if sys.platform != "win32":
            self.assertEqual(mode, 0o666 & ~current)


if __name__ == "__main__":
    unittest.main()
