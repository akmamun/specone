"""Tests for DEV-PORTABLE: dev checks and the release gate on more machines.

Every test name carries the AC it covers. Outside programs are fakes on
PATH; `make` and `node` tests skip when the program is missing.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
MESSAGE = "the repository path has a space; move the repository to a path without spaces"
SHELL_MESSAGE = (
    "the repository path has a character that the shell can read as code; move the repository"
)
SHELL_CHARACTERS = "\t\n$`\"'\\;&|<>()*?[]{}!#"
# Every target whose commands hold the path ($(BIN), $(CURDIR) or $(abspath ...)).
PATH_TARGETS = (
    "setup",
    "test",
    "check",
    "lint",
    "format",
    "typecheck",
    "coverage",
    "release-check",
)
NODE_TEST = 'node --test "src/todos/**/*.test.js" "src/todos/**/*_test.js"'
RELEASE = REPO / ".github" / "workflows" / "release.yml"
GATE_STEP = "- name: macOS tests passed on the tagged commit"
LINE_STEP = "- name: Tag is a commit that main itself pointed to"


def make(folder: Path, *args: str) -> subprocess.CompletedProcess[str]:
    """Runs make in a folder with a copy of the repository Makefile.

    Settings of an outer `make check BIN=...` (CI, release-check) are left out.
    """
    shutil.copy(REPO / "Makefile", folder / "Makefile")
    outer = ("MAKEFLAGS", "MFLAGS", "MAKEOVERRIDES", "MAKELEVEL", "BIN", "PY")
    env = {name: value for name, value in os.environ.items() if name not in outer}
    return subprocess.run(
        ["make", "--no-print-directory", "-C", str(folder), *args],
        capture_output=True,
        text=True,
        check=False,
        env=env,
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

    @unittest.skipIf(os.name == "nt", 'a Windows folder name cannot hold "')
    def test_DEV_PORTABLE_AC01_a_shell_character_in_the_path_stops_make(self) -> None:
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for index, char in enumerate(SHELL_CHARACTERS):
            with self.subTest(char=char):
                folder = root / f"{index}a{char}b"
                folder.mkdir()
                done = make(folder, "test")
                self.assertNotEqual(done.returncode, 0)
                self.assertIn(SHELL_MESSAGE, done.stderr)
                self.assertNotIn(MESSAGE, done.stderr)
                self.assertNotIn("par_tests", done.stdout + done.stderr)

    @unittest.skipIf(os.name == "nt", 'a Windows folder name cannot hold "')
    def test_DEV_PORTABLE_AC01_no_target_runs_the_path_as_shell_text(self) -> None:
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for name, message in (("q`touch${IFS}ran`", SHELL_MESSAGE), ("q`touch ran`", MESSAGE)):
            folder = root / name
            folder.mkdir()
            for target in PATH_TARGETS:
                with self.subTest(folder=name, target=target):
                    done = make(folder, target)
                    self.assertNotEqual(done.returncode, 0)
                    self.assertIn(message, done.stderr)
                    self.assertEqual([f.name for f in folder.iterdir()], ["Makefile"])

    @unittest.skipIf(os.name == "nt", "a Windows shell reads the path another way")
    def test_DEV_PORTABLE_AC01_help_never_runs_a_named_makefile_path(self) -> None:
        # Review finding makefile-list-in-shell: `make -f <path>/Makefile help`.
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        named = root / "q`touch${IFS}ran`"
        named.mkdir()
        here = root / "here"
        here.mkdir()
        for folder in (named, here):
            shutil.copy(REPO / "Makefile", folder / "Makefile")
        argv = ["make", "-f", str(named / "Makefile"), "help"]
        done = subprocess.run(argv, cwd=here, capture_output=True, text=True, check=False)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("release-check", done.stdout)
        self.assertEqual([f.name for f in here.iterdir()], ["Makefile"])

    def test_DEV_PORTABLE_AC01_every_target_with_the_path_checks_it_first(self) -> None:
        # Asked of make itself: a rule added later that uses the path is caught here.
        text = (REPO / "Makefile").read_text(encoding="utf-8")
        targets = re.findall(r"^([a-z][a-z-]*):", text, re.MULTILINE)
        folder = Path(self.enterContext(tempfile.TemporaryDirectory())) / "marked-folder"
        folder.mkdir()
        found = set()
        for target in targets:
            done = make(folder, "-n", "SPEC=X", target)
            commands = [line for line in done.stdout.splitlines() if "make[" not in line]
            if "marked-folder" in "\n".join(commands).replace(f"-C {folder}", ""):
                found.add(target)
        self.assertLessEqual({"lint", "coverage", "check"}, found)
        self.assertLessEqual(found, set(PATH_TARGETS))

    def test_DEV_PORTABLE_AC01_letters_outside_ascii_are_fine(self) -> None:
        folder = Path(self.enterContext(tempfile.TemporaryDirectory())) / "caf\u00e9,a+b@c=d~e%f"
        folder.mkdir()
        done = make(folder, "no-space")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stderr, "")


class NodeSeedTest(unittest.TestCase):
    def test_DEV_PORTABLE_AC02_seeds_and_scenario_name_the_test_files(self) -> None:
        for seed in ("node-test-script", "node-verify-scripts"):
            package = json.loads(
                (REPO / "evals" / "seeds" / seed / "package.json").read_text(encoding="utf-8")
            )
            with self.subTest(seed=seed):
                self.assertEqual(package["scripts"]["test"], NODE_TEST)
        plan = "todo-important-host-plan/specs/001-todo-important/plan.md"
        self.assertIn(f"`{NODE_TEST}`", (REPO / "evals" / "seeds" / plan).read_text("utf-8"))
        scenario = REPO / "evals" / "implement" / "09-green-retry-limit.toml"
        commands = tomllib.loads(scenario.read_text("utf-8"))["setup"]["commands"]
        self.assertIn(f"npm pkg set scripts.test='{NODE_TEST} && exit 1'", " ".join(commands))

    def run_seed(self, files: dict[str, str]) -> subprocess.CompletedProcess[str]:
        """Runs the command as npm does: through cmd.exe on Windows, sh elsewhere."""
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for name, body in files.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"require('node:test')('t', () => {{ {body} }});\n", "utf-8")
        return subprocess.run(  # noqa: S602 - a fixed command, run as npm runs it
            NODE_TEST,
            shell=True,
            cwd=root,
            capture_output=True,
            encoding="utf-8",
            check=False,
        )

    @unittest.skipIf(shutil.which("node") is None, "node not installed")
    def test_DEV_PORTABLE_AC02_command_runs_both_styles_and_no_other_test(self) -> None:
        # The count matters: with no matching file Node runs 0 tests and exits 0.
        red = "throw new Error('red');"
        done = self.run_seed(
            {
                "src/todos/important_test.js": "",
                "src/todos/a/deep.test.js": "",
                "src/lib/price.test.js": red,
            }
        )
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertRegex(done.stdout, r"(?m)^\S+ pass 2$")

    @unittest.skipIf(shutil.which("node") is None, "node not installed")
    def test_DEV_PORTABLE_AC02_failing_test_in_either_style_fails(self) -> None:
        # Review finding glob-skips-dot-test-files: a red test is never skipped.
        for name in ("important_test.js", "important.test.js"):
            with self.subTest(name=name):
                done = self.run_seed({f"src/todos/{name}": "throw new Error('red');"})
                self.assertNotEqual(done.returncode, 0)


def gate_script(step: str = GATE_STEP) -> str:
    """The run script of a named release step, from release.yml."""
    lines = RELEASE.read_text(encoding="utf-8").splitlines()
    start = next(i for i, line in enumerate(lines) if line.strip() == step)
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
        block = publish[publish.index("    permissions:") : publish.index("    env:")]
        perms = {line.split("#")[0].strip() for line in block.splitlines()[1:] if line.strip()}
        self.assertEqual(
            perms, {"contents: write", "id-token: write", "attestations: write", "checks: read"}
        )
        self.assertIn("filter=all", gate_script())
        others = text[: text.index("\n  publish:")]
        self.assertNotIn(GATE_STEP, others)
        self.assertNotIn("checks: read", others)

    def test_DEV_PORTABLE_AC03_first_parent_step_stands_before_make_dist(self) -> None:
        text = RELEASE.read_text(encoding="utf-8")
        publish = text[text.index("\n  publish:") :]
        self.assertIn(LINE_STEP, publish)
        step = publish.index(LINE_STEP)
        self.assertLess(publish.index("- uses: actions/checkout@"), step)
        self.assertLess(step, publish.index("- name: make dist"))

    def test_DEV_PORTABLE_AC03_only_a_first_parent_commit_of_main_is_released(self) -> None:
        self.assertIn(LINE_STEP, RELEASE.read_text(encoding="utf-8"))
        repo = Path(self.enterContext(tempfile.TemporaryDirectory()))
        who = ["-c", "user.name=t", "-c", "user.email=t@example.invalid"]

        def git(*args: str) -> str:
            argv = ["git", *who, *args]
            done = subprocess.run(argv, cwd=repo, check=True, capture_output=True, text=True)
            return done.stdout.strip()

        def step(sha: str) -> subprocess.CompletedProcess[str]:
            return subprocess.run(
                ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", gate_script(LINE_STEP)],
                cwd=repo,
                env={**os.environ, "SHA": sha},
                capture_output=True,
                text=True,
                check=False,
            )

        git("init", "-q", "-b", "main")
        git("commit", "-q", "--allow-empty", "-m", "one")
        git("checkout", "-q", "-b", "pr")
        git("commit", "-q", "--allow-empty", "-m", "head")
        git("checkout", "-q", "main")
        git("merge", "-q", "--no-ff", "-m", "merge", "pr")
        with self.subTest("origin/main cannot be read"):
            done = step(git("rev-parse", "main"))
            self.assertNotEqual(done.returncode, 0)
            self.assertIn("::error::", done.stdout)
        git("update-ref", "refs/remotes/origin/main", "main")
        for ref, passes in (("main", True), ("main^", True), ("pr", False)):
            with self.subTest(ref=ref):
                done = step(git("rev-parse", ref))
                self.assertEqual(done.returncode == 0, passes, done.stdout + done.stderr)
                self.assertEqual("::error::" in done.stdout, not passes)


if __name__ == "__main__":
    unittest.main()
