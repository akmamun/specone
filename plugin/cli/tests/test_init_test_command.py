"""Tests for the init test-command program check (spec: INIT-TEST-COMMAND, AC01).

Every test name carries the AC it covers. `specone.init` is loaded inside the
tests (through `init_module`), so a missing function fails only the tests that
need it. The apps are fakes with only the `name` and `commands.test` that
`_command_warnings` reads, except one test that goes through `plan_init` with
a detected fixture app; PATH is a temporary folder.
"""

from __future__ import annotations

import dataclasses
import os
import stat
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from tests.support import copy_fixture
from tests.test_init import init_module, temp_dir

PROGRAM = "specone-fake-runner"
NOT_FOUND = "test_command_not_found"


def fake_app(command: str) -> Any:
    """Builds a fake app with only a name and a test command.

    Args:
        command: The app's test command.

    Returns:
        An object with `name` and `commands.test`.
    """
    return SimpleNamespace(name="cli", commands=SimpleNamespace(test=command))


def put_program(folder: Path, name: str) -> None:
    """Writes an executable file named `name` (plus `.exe` on Windows) into a folder.

    Args:
        folder: The folder that serves as PATH.
        name: The program name.
    """
    path = folder / (name + (".exe" if os.name == "nt" else ""))
    path.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8", newline="\n")
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


def command_warnings(command: str, path: Path) -> list[dict[str, Any]]:
    """Runs `_command_warnings` for one fake app with PATH set to one folder.

    Args:
        command: The app's test command.
        path: The only PATH folder.

    Returns:
        The `test_command_not_found` warnings.
    """
    init = init_module()
    warnings = init._command_warnings([fake_app(command)], {"PATH": str(path)})
    return [w for w in warnings if w.get("code") == NOT_FOUND]


class InitTestCommandTests(unittest.TestCase):
    """INIT-TEST-COMMAND-AC01: leading NAME=value words are not the program."""

    def test_INIT_TEST_COMMAND_AC01_env_prefix_program_on_path_no_warning(self) -> None:
        with temp_dir() as tmp:
            put_program(tmp, PROGRAM)
            found = command_warnings(f"PYTHONPATH=src FOO=1 {PROGRAM} -m unittest", tmp)
            self.assertEqual(found, [], "program after NAME=value words is on PATH")

    def test_INIT_TEST_COMMAND_AC01_env_prefix_program_missing_names_program(self) -> None:
        with temp_dir() as tmp:
            found = command_warnings(f"PYTHONPATH=src FOO=1 {PROGRAM} -m unittest", tmp)
            self.assertEqual(len(found), 1, "one warning for the missing program")
            message = found[0]["message"]
            self.assertIn(f"`{PROGRAM}` is not on PATH", message)
            self.assertNotIn("`PYTHONPATH=src` is not on PATH", message)
            self.assertNotIn("`FOO=1` is not on PATH", message)

    def test_INIT_TEST_COMMAND_AC01_plan_init_skips_env_prefix(self) -> None:
        # INIT-TEST-COMMAND-AC01: through `plan_init`, as `specone init` plans the setup.
        init = init_module()
        from specone.stack.detect import detect

        command = f"PYTHONPATH=src FOO=1 {PROGRAM} -m unittest"
        with temp_dir() as tmp:
            root = copy_fixture("python-flask", tmp)
            detection = detect(root)
            self.assertTrue(detection.apps, "the fixture has an app")
            apps = tuple(
                dataclasses.replace(a, commands=dataclasses.replace(a.commands, test=command))
                for a in detection.apps
            )
            detection = dataclasses.replace(detection, apps=apps)
            bin_dir = tmp / "bin"
            bin_dir.mkdir()

            def found() -> list[dict[str, Any]]:
                plan = init.plan_init(
                    root, detection, "2001-02-03", cli_bin=tmp / "none", env={"PATH": str(bin_dir)}
                )
                return [w for w in plan.warnings if w.get("code") == NOT_FOUND]

            missing = found()
            self.assertEqual(len(missing), len(apps), "one warning per app for the missing program")
            for warning in missing:
                self.assertIn(f"`{PROGRAM}` is not on PATH", warning["message"])
                self.assertNotIn("`PYTHONPATH=src` is not on PATH", warning["message"])
            put_program(bin_dir, PROGRAM)
            self.assertEqual(found(), [], "program after NAME=value words is on PATH")

    def test_INIT_TEST_COMMAND_AC01_only_env_words_no_warning(self) -> None:
        with temp_dir() as tmp:
            found = command_warnings("PYTHONPATH=src FOO=1", tmp)
            self.assertEqual(found, [], "a command of only NAME=value words has no program")

    def test_INIT_TEST_COMMAND_AC01_plain_program_missing_still_warns(self) -> None:
        with temp_dir() as tmp:
            found = command_warnings(f"{PROGRAM} -m unittest", tmp)
            self.assertEqual(len(found), 1)
            self.assertIn(f"`{PROGRAM}` is not on PATH", found[0]["message"])


if __name__ == "__main__":
    unittest.main()
