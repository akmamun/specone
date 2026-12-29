"""Tests for DEV-PORTABLE: dev checks and the release gate on more machines.

Every test name carries the AC it covers. Outside programs are fakes on
PATH; `make` and `node` tests skip when the program is missing.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
MESSAGE = "the repository path has a space; move the repository to a path without spaces"
NODE_TEST = "node --test 'src/todos/**/*.test.js' 'src/todos/**/*_test.js'"
RELEASE = REPO / ".github" / "workflows" / "release.yml"
GATE_STEP = "- name: macOS tests passed on the tagged commit"


def make(folder: Path, *args: str) -> subprocess.CompletedProcess[str]:
    """Runs make in a folder with a copy of the repository Makefile."""
    shutil.copy(REPO / "Makefile", folder / "Makefile")
    return subprocess.run(
        ["make", "-C", str(folder), *args], capture_output=True, text=True, check=False
    )


@unittest.skipIf(shutil.which("make") is None, "make not installed")
class SpacePathTest(unittest.TestCase):
    def test_DEV_PORTABLE_AC01_space_in_path_stops_before_any_tool(self) -> None:
        folder = Path(self.enterContext(tempfile.TemporaryDirectory())) / "has space"
        folder.mkdir()
        for target in ("setup", "check", "test"):
            with self.subTest(target=target):
                done = make(folder, target)
                self.assertNotEqual(done.returncode, 0)
                self.assertIn(MESSAGE, done.stderr)
                self.assertNotIn("par_tests", done.stdout + done.stderr)
                self.assertFalse((folder / ".venv").exists())

    def test_DEV_PORTABLE_AC01_path_without_space_runs_as_before(self) -> None:
        folder = Path(self.enterContext(tempfile.TemporaryDirectory())) / "nospace"
        folder.mkdir()
        done = make(folder, "-n", "test")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("scripts/par_tests.py", done.stdout)
        self.assertNotIn(MESSAGE, done.stderr)


class NodeSeedTest(unittest.TestCase):
    def test_DEV_PORTABLE_AC02_seeds_and_scenario_name_the_test_files(self) -> None:
        for seed in ("node-test-script", "node-verify-scripts"):
            package = json.loads(
                (REPO / "evals" / "seeds" / seed / "package.json").read_text(encoding="utf-8")
            )
            with self.subTest(seed=seed):
                self.assertEqual(package["scripts"]["test"], NODE_TEST)
        scenario = REPO / "evals" / "implement" / "09-green-retry-limit.toml"
        commands = tomllib.loads(scenario.read_text("utf-8"))["setup"]["commands"]
        self.assertIn(f'npm pkg set scripts.test="{NODE_TEST} && exit 1"', " ".join(commands))

    @unittest.skipIf(shutil.which("node") is None, "node not installed")
    def run_seed(self, name: str, body: str) -> int:
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (root / "src" / "todos").mkdir(parents=True)
        test = f"require('node:test')('t', () => {{ {body} }});\n"
        (root / "src" / "todos" / name).write_text(test, encoding="utf-8")
        done = subprocess.run(
            ["sh", "-c", NODE_TEST], cwd=root, capture_output=True, text=True, check=False
        )
        return done.returncode

    @unittest.skipIf(shutil.which("node") is None, "node not installed")
    def test_DEV_PORTABLE_AC02_command_runs_the_seed_tests(self) -> None:
        for name in ("important_test.js", "important.test.js"):
            with self.subTest(name=name):
                self.assertEqual(self.run_seed(name, ""), 0)

    @unittest.skipIf(shutil.which("node") is None, "node not installed")
    def test_DEV_PORTABLE_AC02_other_tests_do_not_run(self) -> None:
        # A failing test outside src/todos/ (the seed's TypeScript test) is not run.
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (root / "src" / "lib").mkdir(parents=True)
        (root / "src" / "lib" / "price.test.js").write_text("throw new Error('x');\n", "utf-8")
        (root / "src" / "todos").mkdir()
        ok = "require('node:test')('t', () => {});\n"
        (root / "src" / "todos" / "a").mkdir()
        (root / "src" / "todos" / "a" / "deep_test.js").write_text(ok, encoding="utf-8")
        done = subprocess.run(
            ["sh", "-c", NODE_TEST], cwd=root, capture_output=True, text=True, check=False
        )
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

    @unittest.skipIf(shutil.which("node") is None, "node not installed")
    def test_DEV_PORTABLE_AC02_failing_test_in_either_style_fails(self) -> None:
        # Review finding glob-skips-dot-test-files: a red test is never skipped.
        for name in ("important_test.js", "important.test.js"):
            with self.subTest(name=name):
                self.assertNotEqual(self.run_seed(name, "throw new Error('red');"), 0)


def gate_script() -> str:
    """The run script of the release gate step, from release.yml."""
    lines = RELEASE.read_text(encoding="utf-8").splitlines()
    start = next(i for i, line in enumerate(lines) if line.strip() == GATE_STEP)
    run = next(i for i in range(start, len(lines)) if lines[i].strip() == "run: |")
    indent = len(lines[run + 1]) - len(lines[run + 1].lstrip())
    body = []
    for line in lines[run + 1 :]:
        if line.strip() and len(line) - len(line.lstrip()) < indent:
            break
        body.append(line[indent:])
    return "\n".join(body) + "\n"


FAKE_GH = """#!{python}
import json, os, sys
answers = json.loads(os.environ["FAKE_GH"])
url = sys.argv[2]
for part, text in answers.items():
    if part in url:
        print(text)
        sys.exit(0)
sys.exit(1)
"""


@unittest.skipIf(sys.platform == "win32" or shutil.which("bash") is None, "bash step")
class ReleaseGateTest(unittest.TestCase):
    def gate(self, runs: str, branches: dict[str, str]) -> subprocess.CompletedProcess[str]:
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        fake = folder / "gh"
        fake.write_text(FAKE_GH.format(python=sys.executable), encoding="utf-8")
        fake.chmod(0o755)
        answers = {"/check-runs": runs, **{f"/check-suites/{k}": v for k, v in branches.items()}}
        env = {
            "PATH": f"{folder}{os.pathsep}{os.environ['PATH']}",
            "FAKE_GH": json.dumps(answers),
            "GITHUB_REPOSITORY": "o/r",
            "SHA": "a" * 40,
        }
        return subprocess.run(
            ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", gate_script()],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_DEV_PORTABLE_AC03_passing_push_run_on_main_lets_the_release_go(self) -> None:
        runs = "7 github-actions completed skipped\n9 github-actions completed success"
        done = self.gate(runs, {"7": "x", "9": "main"})
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

    def test_DEV_PORTABLE_AC03_queue_only_failed_or_missing_run_stops_it(self) -> None:
        cases = {
            "queue": ("5 github-actions completed success", {"5": "gh-readonly-queue/main/pr-1"}),
            "failed": ("9 github-actions completed failure", {"9": "main"}),
            "running": ("9 github-actions in_progress null", {"9": "main"}),
            # review finding gate-trusts-any-app-check-run: only GitHub Actions counts
            "other app": ("9 some-app completed success", {"9": "main"}),
            "missing": ("", {}),
        }
        for name, (runs, branches) in cases.items():
            with self.subTest(case=name):
                done = self.gate(runs, branches)
                self.assertNotEqual(done.returncode, 0)
                self.assertIn("os-tests (macos-latest)", done.stdout)

    def test_DEV_PORTABLE_AC03_gate_is_publish_first_step_with_checks_read(self) -> None:
        text = RELEASE.read_text(encoding="utf-8")
        publish = text[text.index("\n  publish:") :]
        steps = publish[publish.index("    steps:") :].splitlines()[1:]
        first = next(line.strip() for line in steps if not line.strip().startswith("#"))
        self.assertEqual(first, GATE_STEP)
        block = publish[publish.index("    permissions:") : publish.index("    steps:")]
        perms = {line.split("#")[0].strip() for line in block.splitlines()[1:] if line.strip()}
        self.assertIn("checks: read", perms)
        self.assertIn("filter=all", gate_script())
        others = text[: text.index("\n  publish:")]
        self.assertNotIn(GATE_STEP, others)
        self.assertNotIn("checks: read", others)


if __name__ == "__main__":
    unittest.main()
