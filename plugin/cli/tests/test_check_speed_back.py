"""The merge-queue check back at or under 5 minutes (spec: CHECK-SPEED-BACK).

AC01: `par_tests.py --coverage --coverage-dir DIR PROJECT...` runs every
project's test files in one queue and gives each worker its project's data
file (`DIR/<folder name>/.coverage`) and absolute `pyproject.toml`.
AC02: the Makefile `coverage` recipe runs both suites in one `par_tests.py`
call, then combines and reports each project's data with the same floors.
AC03: the `check` job in ci.yml runs 8 workers.

par_tests is loaded from its file and run in-process with `subprocess.run`
mocked, so the worker environment can be read; one test runs real coverage.
The recipe tests run the real Makefile on fixture projects (PARALLEL-CHECK).
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import os
import re
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from types import ModuleType
from typing import Any
from unittest import mock

from tests.test_ci_fast import ci_text
from tests.test_ci_tool_check import job_block, steps
from tests.test_ci_windows_fast import project
from tests.test_guard_coverage import GUARD_FLOOR, env_value, recipe_commands
from tests.test_parallel_check import (
    FAILING_TEST,
    MARKER_TEST,
    SPLIT,
    FixtureRunCase,
    make_fixture,
    recipe_status,
    totals,
)
from tests.test_test_fast import load
from tests.test_test_hygiene import REPO, make_recipe

HAS_COVERAGE = importlib.util.find_spec("coverage") is not None
CLI_DATA = "$$dir/cli/.coverage"
REVIEW_DATA = "$$dir/review/.coverage"
RCFILE = '[tool.coverage.run]\nbranch = true\nsource = ["src"]\n'
# Two tests that import the fixture's split module (so its coverage stays 93%).
TWO_TESTS = """\
import unittest

import split


class T(unittest.TestCase):
    def test_one(self):
        self.assertEqual(split.pick(False), 19)

    def test_two(self):
        self.assertEqual(split.pick(False), 19)
"""


def with_pyproject(folder: Path) -> Path:
    """Adds a pyproject.toml to a fixture project; returns the folder."""
    (folder / "pyproject.toml").write_text(RCFILE, encoding="utf-8")
    return folder


class ParTestsCase(unittest.TestCase):
    """Loads par_tests and builds `cli` and `review` fixture projects."""

    def setUp(self) -> None:
        self.mod: ModuleType = load("par_tests")
        env = mock.patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        for name in [k for k in os.environ if k.startswith("COVERAGE_")]:
            del os.environ[name]
        for name in ("CI", "SPECONE_TEST_JOBS"):
            os.environ.pop(name, None)
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.tmp = Path(work.name).resolve()
        self.cli = with_pyproject(
            project(self.tmp, "cli", {"test_c_small": 200, "test_c_mid": 400})
        )
        self.review = with_pyproject(
            project(self.tmp, "review", {"test_r_big": 4000, "test_r_tiny": 100})
        )
        self.calls: list[dict[str, Any]] = []

    def fake_run(self, argv: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        """Records one worker start and reports one passing test."""
        env = dict(kwargs.get("env") or {})
        data = env.get("COVERAGE_FILE")
        self.calls.append(
            {
                "argv": list(argv),
                "cwd": Path(kwargs["cwd"]),
                "env": env,
                "data_folder_exists": bool(data) and Path(data).parent.is_dir(),
            }
        )
        return subprocess.CompletedProcess(argv, 0, "Ran 1 test\n", "")

    def main(self, *argv: str) -> tuple[int, str, str]:
        """Runs par_tests.main with workers mocked; returns (code, stdout, stderr)."""
        out, err = io.StringIO(), io.StringIO()
        with (
            mock.patch.object(self.mod.subprocess, "run", self.fake_run),
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(err),
        ):
            try:
                code = self.mod.main(list(argv))
            except SystemExit as stop:
                code = stop.code if isinstance(stop.code, int) else 1
        return code, out.getvalue(), err.getvalue()


class OneQueueTest(ParTestsCase):
    """CHECK-SPEED-BACK-AC01: one coverage queue across projects."""

    def test_CHECK_SPEED_BACK_AC01_both_projects_run_in_one_queue(self) -> None:
        # CHECK-SPEED-BACK-AC01: biggest file first across both projects, not one
        # project after the other (the queue of CI-WINDOWS-FAST-AC01).
        out_dir = self.tmp / "data"
        code, out, err = self.main(
            "--coverage", "--coverage-dir", str(out_dir), "--jobs", "1",
            str(self.cli), str(self.review),
        )  # fmt: skip
        self.assertEqual(code, 0, out + err)
        self.assertEqual(
            [(c["cwd"].name, c["argv"][-2]) for c in self.calls],
            [
                ("review", "tests.test_r_big"),
                ("cli", "tests.test_c_mid"),
                ("cli", "tests.test_c_small"),
                ("review", "tests.test_r_tiny"),
            ],
        )
        self.assertIn("OK: 4 modules, 4 tests", out)

    def test_CHECK_SPEED_BACK_AC01_each_worker_gets_its_project_data_and_rcfile(self) -> None:
        # CHECK-SPEED-BACK-AC01: COVERAGE_FILE = DIR/<project folder name>/.coverage and
        # COVERAGE_RCFILE = the absolute path of that project's pyproject.toml.
        out_dir = self.tmp / "data"
        code, out, err = self.main(
            "--coverage", "--coverage-dir", str(out_dir), "--jobs", "2",
            str(self.cli), str(self.review),
        )  # fmt: skip
        self.assertEqual(code, 0, out + err)
        self.assertEqual(len(self.calls), 4)
        for call in self.calls:
            name = call["cwd"].name
            with self.subTest(project=name, module=call["argv"][-2]):
                self.assertIn("--parallel-mode", call["argv"])
                self.assertEqual(
                    call["env"].get("COVERAGE_FILE"), str(out_dir / name / ".coverage")
                )
                rcfile = call["env"].get("COVERAGE_RCFILE", "")
                self.assertTrue(Path(rcfile).is_absolute(), rcfile)
                self.assertEqual(Path(rcfile), self.tmp / name / "pyproject.toml")

    def test_CHECK_SPEED_BACK_AC01_relative_dir_is_resolved_and_folders_made(self) -> None:
        # CHECK-SPEED-BACK-AC01: a relative DIR is resolved before any worker starts and
        # DIR/<name>/ exists by then; no data path points into a project folder.
        old = Path.cwd()
        os.chdir(self.tmp)
        self.addCleanup(os.chdir, old)
        code, out, err = self.main(
            "--coverage", "--coverage-dir", "rel/data", "--jobs", "1",
            str(self.cli), str(self.review),
        )  # fmt: skip
        self.assertEqual(code, 0, out + err)
        self.assertEqual(len(self.calls), 4)
        for call in self.calls:
            name = call["cwd"].name
            data = call["env"].get("COVERAGE_FILE", "")
            with self.subTest(project=name):
                self.assertTrue(Path(data).is_absolute(), data)
                self.assertEqual(Path(data), self.tmp / "rel" / "data" / name / ".coverage")
                self.assertTrue(call["data_folder_exists"], f"{data}: folder missing")
                self.assertNotIn(call["cwd"], Path(data).parents)

    def test_CHECK_SPEED_BACK_AC01_plain_coverage_keeps_the_callers_data_file(self) -> None:
        # CHECK-SPEED-BACK-AC01: `--coverage` without `--coverage-dir` behaves as before:
        # workers inherit the caller's COVERAGE_FILE and get no COVERAGE_RCFILE of their own.
        os.environ["COVERAGE_FILE"] = str(self.tmp / "caller" / ".coverage")
        code, out, err = self.main("--coverage", "--jobs", "2", str(self.cli), str(self.review))
        self.assertEqual(code, 0, out + err)
        self.assertEqual(len(self.calls), 4)
        for call in self.calls:
            with self.subTest(project=call["cwd"].name):
                self.assertEqual(call["env"].get("COVERAGE_FILE"), os.environ["COVERAGE_FILE"])
                self.assertNotIn("COVERAGE_RCFILE", call["env"])

    def test_CHECK_SPEED_BACK_AC01_shard_jobs_and_slowest_list_still_work(self) -> None:
        # CHECK-SPEED-BACK-AC01: with --coverage-dir, `--shard`, SPECONE_TEST_JOBS and the
        # slowest-tests list (CI set) work as before.
        os.environ["SPECONE_TEST_JOBS"] = "3"
        os.environ["CI"] = "true"
        code, out, err = self.main(
            "--coverage", "--coverage-dir", str(self.tmp / "data"), "--shard", "1/2",
            str(self.cli), str(self.review),
        )  # fmt: skip
        self.assertEqual(code, 0, out + err)
        # Shard 1/2 of the 4-item queue: positions 0 and 2.
        self.assertEqual(
            sorted((c["cwd"].name, c["argv"][-2]) for c in self.calls),
            [("cli", "tests.test_c_small"), ("review", "tests.test_r_big")],
        )
        self.assertIn("OK: 2 modules, 2 tests, 3 workers, shard 1/2", out)
        self.assertIn("slowest tests", out)
        for call in self.calls:
            self.assertIn("--timing-file", call["argv"])

    def assert_refused(self, code: int, out: str, err: str) -> None:
        self.assertEqual(code, 2, out + err)
        self.assertIn("--coverage-dir", err)
        # The option must be known; argparse's "unrecognized" error is not the refusal.
        self.assertNotIn("unrecognized arguments", err)
        self.assertEqual(self.calls, [], "a test ran before the refusal")

    def test_CHECK_SPEED_BACK_AC01_coverage_dir_without_coverage_exits_2(self) -> None:
        # CHECK-SPEED-BACK-AC01: `--coverage-dir` without `--coverage` exits 2, no test runs.
        code, out, err = self.main(
            "--coverage-dir", str(self.tmp / "data"), str(self.cli), str(self.review)
        )
        self.assert_refused(code, out, err)
        self.assertFalse((self.tmp / "data").exists(), "the data folder was made")

    def test_CHECK_SPEED_BACK_AC01_two_projects_with_one_folder_name_exit_2(self) -> None:
        # CHECK-SPEED-BACK-AC01: two projects named `cli` would share a data file: exit 2.
        other = with_pyproject(project(self.tmp / "other", "cli", {"test_o": 300}))
        code, out, err = self.main(
            "--coverage", "--coverage-dir", str(self.tmp / "data"), str(self.cli), str(other)
        )
        self.assert_refused(code, out, err)


@unittest.skipUnless(HAS_COVERAGE, "coverage is not installed for this interpreter")
class RealCoverageTest(unittest.TestCase):
    """CHECK-SPEED-BACK-AC01: a real run keeps each project's data apart."""

    def test_CHECK_SPEED_BACK_AC01_combined_data_holds_only_its_own_files(self) -> None:
        # CHECK-SPEED-BACK-AC01: with a relative DIR, both data files land under the
        # resolved DIR (none in the project folders), and after `coverage combine` each
        # project's data holds only its own files.
        import coverage

        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        root = Path(work.name).resolve()
        for name in ("cli", "review"):
            make_fixture(root, name, {f"{name}_mod.py": SPLIT}, {"test_x.py": ""})
            (root / name / "tests/test_x.py").write_text(
                TWO_TESTS.replace("import split", f"import {name}_mod as split"), "utf-8"
            )
        env = {
            k: v
            for k, v in os.environ.items()
            if not k.startswith("COVERAGE_") and k not in ("CI", "SPECONE_TEST_JOBS")
        }
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        result = subprocess.run(
            [
                sys.executable, str(REPO / "scripts/par_tests.py"), "--coverage",
                "--coverage-dir", "data", "--jobs", "2", "cli", "review",
            ],
            cwd=root, env=env, capture_output=True, text=True, check=False, timeout=300,
        )  # fmt: skip
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        for name in ("cli", "review"):
            left = sorted(p.name for p in (root / name).glob(".coverage*"))
            self.assertEqual(left, [], f"coverage data landed in the {name} project")
        for name, other in (("cli", "review"), ("review", "cli")):
            with self.subTest(project=name):
                data_file = root / "data" / name / ".coverage"
                parts = list(data_file.parent.glob(".coverage.*"))
                self.assertTrue(parts, f"no parallel data under data/{name}/")
                combine_env = {**env, "COVERAGE_FILE": str(data_file)}
                combine_env["COVERAGE_RCFILE"] = str(root / name / "pyproject.toml")
                done = subprocess.run(
                    [sys.executable, "-m", "coverage", "combine", "-q"],
                    cwd=root / name, env=combine_env,
                    capture_output=True, text=True, check=False, timeout=120,
                )  # fmt: skip
                self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
                data = coverage.CoverageData(basename=str(data_file))
                data.read()
                files = sorted(Path(f).name for f in data.measured_files())
                self.assertIn(f"{name}_mod.py", files)
                self.assertNotIn(f"{other}_mod.py", files)


def run_index(commands: list[str]) -> int:
    """Returns the index of the one `par_tests.py` command (asserted elsewhere), or -1."""
    return next((i for i, c in enumerate(commands) if "par_tests.py" in c), -1)


class RecipeTest(unittest.TestCase):
    """CHECK-SPEED-BACK-AC02: the `coverage` recipe runs both suites at once."""

    def test_CHECK_SPEED_BACK_AC02_one_par_tests_call_for_both_projects(self) -> None:
        # CHECK-SPEED-BACK-AC02: one `par_tests.py --coverage --coverage-dir <run folder>`
        # for plugin/cli and review, inside the `mktemp -d` folder and its trap.
        commands = recipe_commands()
        runs = [c for c in commands if "par_tests.py" in c]
        self.assertEqual(len(runs), 1, runs)
        run = runs[0]
        self.assertIn("--coverage ", run + " ")
        match = re.search(r"--coverage-dir[ =](\S+)", run)
        self.assertIsNotNone(match, f"no --coverage-dir: {run}")
        assert match is not None
        self.assertEqual(match.group(1).strip("'\""), "$$dir")
        self.assertIn("$(CLI)", run)
        self.assertIn("$(REVIEW)", run)
        recipe = " ".join(make_recipe("coverage"))
        self.assertIn("dir=$$(mktemp -d ", recipe)
        self.assertLess(recipe.index("trap "), recipe.index("par_tests.py"))

    def test_CHECK_SPEED_BACK_AC02_erase_then_run_then_reports_in_order(self) -> None:
        # CHECK-SPEED-BACK-AC02: erase both data paths, run once, then CLI combine and
        # report, the guard.py floor, then review combine and report.
        commands = recipe_commands()
        run = run_index(commands)
        self.assertNotEqual(run, -1, commands)

        def steps_for(data: str, part: list[str]) -> list[str]:
            found = []
            for command in part:
                if env_value(command, "COVERAGE_FILE") != data:
                    continue
                verb = re.search(r"coverage (erase|combine|report)", command)
                if verb:
                    is_guard = GUARD_FLOOR in command
                    found.append("guard" if is_guard else verb.group(1))
            return found

        before, after = commands[:run], commands[run + 1 :]
        self.assertEqual(steps_for(CLI_DATA, before), ["erase"], before)
        self.assertEqual(steps_for(REVIEW_DATA, before), ["erase"], before)
        self.assertEqual(steps_for(CLI_DATA, after), ["combine", "report", "guard"], after)
        self.assertEqual(steps_for(REVIEW_DATA, after), ["combine", "report"], after)
        last_cli = max(i for i, c in enumerate(after) if env_value(c, "COVERAGE_FILE") == CLI_DATA)
        first_review = min(
            i for i, c in enumerate(after) if env_value(c, "COVERAGE_FILE") == REVIEW_DATA
        )
        self.assertLess(last_cli, first_review, "the review report must follow the CLI part")

    def test_CHECK_SPEED_BACK_AC02_floors_and_child_measurement_unchanged(self) -> None:
        # CHECK-SPEED-BACK-AC02: 90% in each pyproject.toml (D0025), 90% for guard.py
        # (GUARD-COVERAGE-AC02), and the CLI still patches subprocess.
        for path in ("plugin/cli/pyproject.toml", "review/pyproject.toml"):
            data = tomllib.loads((REPO / path).read_text(encoding="utf-8"))
            with self.subTest(path=path):
                self.assertEqual(data["tool"]["coverage"]["report"].get("fail_under"), 90)
        cli = tomllib.loads((REPO / "plugin/cli/pyproject.toml").read_text(encoding="utf-8"))
        self.assertIn("subprocess", cli["tool"]["coverage"]["run"].get("patch", []))
        self.assertTrue(any(GUARD_FLOOR in c for c in recipe_commands()))


class OneRunFixtureTest(FixtureRunCase):
    """CHECK-SPEED-BACK-AC02: the real recipe on fixture projects."""

    def test_CHECK_SPEED_BACK_AC02_review_failure_writes_no_report(self) -> None:
        # CHECK-SPEED-BACK-AC02: a failing review test fails the target with no report
        # written (not even the CLI one); the CLI tests ran in the same queue; the
        # folder is removed.
        cli = make_fixture(self.root, "cli", {"split.py": SPLIT}, {"test_m.py": MARKER_TEST})
        review = make_fixture(self.root, "review", {"split.py": SPLIT}, {"test_f.py": FAILING_TEST})
        code, out = self.run_make(cli, review)
        self.assertNotEqual(code, 0, out)
        self.assertEqual(recipe_status(out), 1, out)
        self.assertTrue(self.marker.exists(), "the CLI tests did not run")
        self.assertIn("PC-FAILURE", out)
        self.assertEqual(totals(out), [], "a report ran after a review test failure")
        self.assert_temp_empty(out)

    def test_CHECK_SPEED_BACK_AC02_one_run_counts_the_tests_of_both(self) -> None:
        # CHECK-SPEED-BACK-AC02: one `OK: <modules> modules, <tests> tests` line whose
        # counts are the sum of both projects (cli: 2 files, 3 tests; review: 1 file, 2).
        cli = make_fixture(
            self.root,
            "cli",
            {"split.py": SPLIT},
            {"test_m.py": MARKER_TEST, "test_t.py": TWO_TESTS},
        )
        review = make_fixture(self.root, "review", {"split.py": SPLIT}, {"test_t.py": TWO_TESTS})
        code, out = self.run_make(cli, review)
        self.assertEqual(code, 0, out)
        oks = re.findall(r"(?m)^OK: (\d+) modules, (\d+) tests\b", out)
        self.assertEqual(oks, [("3", "5")], out)
        self.assertEqual(totals(out), ["93%", "100%", "93%"], out)
        self.assert_temp_empty(out)


class CheckJobWorkersTest(unittest.TestCase):
    """CHECK-SPEED-BACK-AC03: the `check` job runs 8 workers."""

    def setUp(self) -> None:
        self.block = job_block(ci_text(), "check")
        self.assertTrue(self.block, "no check job in ci.yml")
        self.indent = min(len(x) - len(x.lstrip()) for x in self.block if x.strip())

    def job_env(self) -> list[str]:
        """Returns the lines under the job-level `env:` key (stripped, no comments)."""
        found: list[str] = []
        inside = False
        for line in self.block:
            lead = len(line) - len(line.lstrip())
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            if lead == self.indent:
                inside = stripped == "env:"
                continue
            if inside:
                found.append(stripped.split(" #")[0].strip())
        return found

    def test_CHECK_SPEED_BACK_AC03_job_env_sets_8_workers(self) -> None:
        # CHECK-SPEED-BACK-AC03: job-level `env: SPECONE_TEST_JOBS: "8"`.
        values = {}
        for line in self.job_env():
            key, _, value = line.partition(":")
            values[key.strip()] = value.strip()
        self.assertIn("SPECONE_TEST_JOBS", values, self.block)
        self.assertIn(values["SPECONE_TEST_JOBS"], ('"8"', "'8'"))

    def test_CHECK_SPEED_BACK_AC03_comment_names_the_spec_and_the_reason(self) -> None:
        # CHECK-SPEED-BACK-AC03: the comment names CHECK-SPEED-BACK and why (child processes).
        comments = " ".join(
            line.strip().lstrip("#").strip() for line in self.block if line.strip().startswith("#")
        )
        comments = " ".join(comments.split())
        self.assertIn("CHECK-SPEED-BACK", comments)
        self.assertRegex(comments, r"(?i)child process")

    def test_CHECK_SPEED_BACK_AC03_steps_matrix_and_name_unchanged(self) -> None:
        # CHECK-SPEED-BACK-AC03: no step, matrix entry or check name changes (CI-SPEED-AC02).
        heads = [step[0].split("@")[0] for step in steps(self.block)]
        self.assertEqual(
            heads,
            [
                "uses: actions/checkout",
                "uses: actions/setup-python",
                "uses: actions/setup-node",
                "name: Fetch the previous release tag (upgrade tests, CI-FETCH-TAGS)",
                "name: Install dev tools",
                "name: Lint, type check, tests with branch coverage and this repository's "
                'specs (docs/install.md "CI")',
                "name: Type check and tests with branch coverage",
            ],
        )
        runs = [line for step in steps(self.block) for line in step if line.startswith("run:")]
        self.assertEqual(
            runs,
            [
                "run: python scripts/fetch_release_tag.py",
                "run: python -m pip install --require-hashes -r requirements-dev.txt",
                "run: make check BIN=",
                "run: make -j2 --output-sync=target typecheck coverage BIN=",
            ],
        )
        matrix = [line.strip() for line in self.block if line.strip().startswith("python:")]
        self.assertEqual([m.split("#")[0].strip() for m in matrix], ['python: ["3.11", "3.15"]'])


if __name__ == "__main__":
    unittest.main()
