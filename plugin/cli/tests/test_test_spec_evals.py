"""Tests for TEST-SPEC-EVALS: eval tool tests in `make test-spec` and `make check`.

AC01: `make test-spec` also searches `evals/*/tests`, with the eval tool's folder
as the project folder. AC02: `make check` runs the agent and A/B eval tests as a
fifth job, `evals`, and par_tests fails closed on a folder with no test file.
AC03: the EVAL-REPLAY loader module is gone and EVAL-REPLAY stays tested.
AC04: the spec skill's draft rules ask for fail-closed rules in the ACs.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.support import run_cli
from tests.test_agent_loop_check_jobs import IS_POSIX, TAIL, CheckJobsCase
from tests.test_test_fast import FAILING, PASSING, load, make_project, quiet
from tests.test_test_hygiene import MAKEFILE, REPO, make_recipe

CONTRIBUTING = REPO / "CONTRIBUTING.md"
NEW_SPEC = REPO / "plugin/skills/spec/new-spec.md"
NEW_SPEC_COPY = REPO / "plugin/cli/src/specone/templates/skills/specone-spec/new-spec.md"
SPEC_SKILL = REPO / "plugin/skills/spec/SKILL.md"
LOADER = REPO / "plugin/cli/tests/test_eval_replay.py"
# A test that passes only when its working directory is its project folder `tool`.
CWD_CHECK = (
    "import os\nimport unittest\n\n\nclass T(unittest.TestCase):\n"
    "    def test_cwd(self):\n"
    "        self.assertEqual(os.path.basename(os.getcwd()), 'tool')\n"
)


def flat(text: str) -> str:
    """Joins wrapped lines into one line of single spaces, so layout does not matter."""
    return " ".join(text.split())


class TestSpecFindsEvalsTest(unittest.TestCase):
    """TEST-SPEC-EVALS-AC01: `make test-spec` also searches `evals/*/tests`."""

    def setUp(self) -> None:
        self.mod = load("test_spec")
        env = mock.patch.dict(os.environ)  # par_tests runs the same locally and in CI
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("CI", None)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def fake_repo(self) -> Path:
        """Writes a repo with the CLI and review suites and three eval folders."""
        make_project(self.root, {"test_a.py": PASSING}, "plugin/cli")
        make_project(self.root, {"test_r.py": PASSING}, "review")
        make_project(self.root, {"test_x.py": PASSING}, "evals/agent")
        make_project(self.root, {"test_y.py": PASSING}, "evals/ab")
        (self.root / "evals" / "seeds").mkdir()  # no tests/ folder
        (self.root / "evals" / "README.md").write_text("x\n", encoding="utf-8")
        return self.root

    def test_TEST_SPEC_EVALS_AC01_default_projects_add_eval_folders_with_tests(self) -> None:
        # TEST-SPEC-EVALS-AC01: every evals/<tool> with a tests/ folder is a project.
        root = self.fake_repo()
        projects = self.mod.default_projects(root)
        self.assertEqual(
            [p.relative_to(root).as_posix() for p in projects],
            ["plugin/cli", "review", "evals/ab", "evals/agent"],
        )

    def test_TEST_SPEC_EVALS_AC01_folder_without_tests_is_skipped(self) -> None:
        # TEST-SPEC-EVALS-AC01: evals/seeds (no tests/) and a plain file are skipped, no error.
        root = self.fake_repo()
        names = [p.name for p in self.mod.default_projects(root)]
        self.assertNotIn("seeds", names)
        self.assertNotIn("README.md", names)

    def test_TEST_SPEC_EVALS_AC01_no_evals_folder_is_not_an_error(self) -> None:
        # TEST-SPEC-EVALS-AC01: a repo with no evals/ folder keeps the two suites.
        make_project(self.root, {"test_a.py": PASSING}, "plugin/cli")
        names = [p.name for p in self.mod.default_projects(self.root)]
        self.assertEqual(names, ["cli", "review"])

    def test_TEST_SPEC_EVALS_AC01_real_repo_includes_agent_and_ab(self) -> None:
        # TEST-SPEC-EVALS-AC01: this repo's evals/agent and evals/ab are searched by default.
        found = {p.relative_to(REPO).as_posix() for p in self.mod.default_projects()}
        self.assertTrue({"plugin/cli", "review", "evals/agent", "evals/ab"} <= found, found)

    def test_TEST_SPEC_EVALS_AC01_runs_cli_and_eval_files_in_one_run(self) -> None:
        # TEST-SPEC-EVALS-AC01: a spec named in a CLI file and an eval file runs both at once,
        # the eval file with its tool folder as the working directory; exit 0.
        cli = make_project(self.root, {"test_a.py": PASSING + "# FOO-BAR" + "-AC01\n"}, "cli")
        tool = make_project(self.root, {"test_e.py": CWD_CHECK + "# FOO-BAR" + "-AC02\n"}, "tool")
        code, out = quiet(self.mod.main, ["FOO-BAR"], projects=[cli, tool])
        self.assertEqual(code, 0, out)
        self.assertIn("2 modules", out)

    def test_TEST_SPEC_EVALS_AC01_failing_eval_file_exits_1(self) -> None:
        # TEST-SPEC-EVALS-AC01: a failing eval test file fails the run (exit 1).
        tool = make_project(self.root, {"test_e.py": FAILING + "# FOO-BAR" + "-AC01\n"}, "tool")
        code, out = quiet(self.mod.main, ["FOO-BAR"], projects=[tool])
        self.assertEqual(code, 1, out)
        self.assertIn("MARKER-FAILURE-TEXT", out)

    def test_TEST_SPEC_EVALS_AC01_same_runner_and_worker_count(self) -> None:
        # TEST-SPEC-EVALS-AC01: eval files go to the same par_tests run, with the same workers.
        root = self.fake_repo()
        (root / "evals/agent/tests/test_x.py").write_text(
            PASSING + "# FOO-BAR" + "-AC01\n", encoding="utf-8"
        )
        (root / "plugin/cli/tests/test_a.py").write_text(
            PASSING + "# FOO-BAR" + "-AC02\n", encoding="utf-8"
        )
        os.environ["SPECONE_TEST_JOBS"] = "3"
        with mock.patch.object(self.mod.par_tests, "run_modules", return_value=0) as run:
            code, _out = quiet(self.mod.main, ["FOO-BAR"], projects=self.mod.default_projects(root))
        self.assertEqual(code, 0)
        modules, jobs = run.call_args.args[0], run.call_args.args[1]
        self.assertEqual(jobs, 3)
        self.assertEqual(run.call_args.kwargs.get("coverage"), False)
        self.assertEqual(
            {p.relative_to(root).as_posix(): m for p, m in modules.items()},
            {"plugin/cli": ["tests.test_a"], "evals/agent": ["tests.test_x"]},
        )

    def test_TEST_SPEC_EVALS_AC01_nothing_named_anywhere_exits_2(self) -> None:
        # TEST-SPEC-EVALS-AC01 (RUN-SCOPE-AC02): no file in any suite or eval folder names
        # the spec: `No tests found`, exit 2.
        root = self.fake_repo()
        code, out = quiet(self.mod.main, ["NOPE-X"], projects=self.mod.default_projects(root))
        self.assertEqual(code, 2)
        self.assertIn("No tests found", out)


class EvalsCheckJobTest(unittest.TestCase):
    """TEST-SPEC-EVALS-AC02: `make check` runs the agent and A/B eval tests as `evals`."""

    def test_TEST_SPEC_EVALS_AC02_check_passes_five_jobs_in_order(self) -> None:
        # TEST-SPEC-EVALS-AC02: lint, typecheck, coverage, validate-specs, evals, in that order.
        recipe = " ".join(line.rstrip("\\") for line in make_recipe("check"))
        self.assertIn("scripts/check_jobs.py", recipe)
        names = re.findall(r"(?:^|\s)([a-z-]+)=\"", recipe)
        self.assertEqual(names, ["lint", "typecheck", "coverage", "validate-specs", "evals"])
        self.assertRegex(recipe, r"evals=\"\$\(MAKE\)[^\"]*\bevals\"")

    def test_TEST_SPEC_EVALS_AC02_evals_target_runs_agent_and_ab_without_coverage(self) -> None:
        # TEST-SPEC-EVALS-AC02: the evals target runs par_tests.py on evals/agent and
        # evals/ab (strict runner), with no coverage; it is phony (evals/ is a folder).
        recipe = " ".join(make_recipe("evals"))
        self.assertIn("scripts/par_tests.py", recipe)
        self.assertRegex(recipe, r"par_tests\.py\s+evals/agent\s+evals/ab\b")
        self.assertNotIn("coverage", recipe)
        phony = next(
            line
            for line in MAKEFILE.read_text(encoding="utf-8").splitlines()
            if line.startswith(".PHONY:")
        )
        self.assertIn("evals", phony.split())

    def test_TEST_SPEC_EVALS_AC02_docs_name_the_evals_job(self) -> None:
        # TEST-SPEC-EVALS-AC02: the check help text, and the make check and make test-spec
        # rows of CONTRIBUTING.md, name the new job and search.
        help_line = next(
            line
            for line in MAKEFILE.read_text(encoding="utf-8").splitlines()
            if line.startswith("check:")
        )
        self.assertIn("evals", help_line)
        rows = {
            m.group(1): m.group(2)
            for m in re.finditer(
                r"^\| `(make [a-z-]+)[^`]*` \| (.*)\|\s*$",
                CONTRIBUTING.read_text(encoding="utf-8"),
                re.M,
            )
        }
        self.assertIn("`evals`", rows["make check"])
        self.assertIn("A/B", rows["make check"])
        self.assertIn("`evals/*/tests`", rows["make test-spec"])


@unittest.skipUnless(IS_POSIX, "fake tools are sh scripts (macOS and Linux only)")
class EvalsJobFailsCheckTest(CheckJobsCase):
    """TEST-SPEC-EVALS-AC02: a failing `evals` job fails `make check`."""

    def test_TEST_SPEC_EVALS_AC02_failing_evals_job_is_named_last(self) -> None:
        # TEST-SPEC-EVALS-AC02: only evals fails: exit 1, last line `FAILED: evals`.
        jobs = ["lint", "typecheck", "coverage", "validate-specs", "evals"]
        code, out = self.run_jobs([self.job(n, int(n == "evals"), count=5) for n in jobs])
        self.assertEqual(code, 1, out[-TAIL:])
        self.assertEqual(out.rstrip().splitlines()[-1].strip(), "FAILED: evals")


class ParTestsFailClosedTest(unittest.TestCase):
    """TEST-SPEC-EVALS-AC02: par_tests never passes on zero tests from one folder."""

    def setUp(self) -> None:
        self.mod = load("par_tests")
        env = mock.patch.dict(os.environ)  # par_tests runs the same locally and in CI
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("CI", None)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def test_TEST_SPEC_EVALS_AC02_missing_folder_fails_naming_it(self) -> None:
        # TEST-SPEC-EVALS-AC02: a missing eval folder exits non-zero and names the folder.
        good = make_project(self.root, {"test_a.py": PASSING}, "agent")
        missing = self.root / "ab"
        code, out = quiet(self.mod.run_all, [good, missing], jobs=1, coverage=False)
        self.assertNotEqual(code, 0)
        self.assertIn(f"par_tests: no test files found in {missing}", out)

    def test_TEST_SPEC_EVALS_AC02_folder_with_no_test_file_fails_naming_it(self) -> None:
        # TEST-SPEC-EVALS-AC02: a tests/ folder with no test file is refused, never a pass.
        good = make_project(self.root, {"test_a.py": PASSING}, "agent")
        empty = make_project(self.root, {}, "ab")
        code, out = quiet(self.mod.main, [str(good), str(empty), "--jobs", "1"])
        self.assertNotEqual(code, 0)
        self.assertIn(f"par_tests: no test files found in {empty}", out)


class LoaderGoneTest(unittest.TestCase):
    """TEST-SPEC-EVALS-AC03: the loader module is gone; EVAL-REPLAY stays tested."""

    def test_TEST_SPEC_EVALS_AC03_loader_module_is_deleted(self) -> None:
        # TEST-SPEC-EVALS-AC03: plugin/cli/tests/test_eval_replay.py no longer exists.
        self.assertFalse(LOADER.exists(), f"{LOADER} still exists")

    @unittest.skipUnless(IS_POSIX, "test_runner.py starts sh scripts (macOS and Linux only)")
    def test_TEST_SPEC_EVALS_AC03_test_spec_eval_replay_runs_the_runner_tests(self) -> None:
        # TEST-SPEC-EVALS-AC03: `make test-spec SPEC=EVAL-REPLAY` runs
        # evals/agent/tests/test_runner.py and exits 0.
        mod = load("test_spec")
        found = mod.find_modules("EVAL-REPLAY", mod.default_projects())
        self.assertEqual(
            [(p.relative_to(REPO).as_posix(), m) for p, m in found],
            [("evals/agent", "tests.test_runner")],
        )
        with mock.patch.dict(os.environ):
            os.environ.pop("CI", None)
            code, out = quiet(mod.main, ["EVAL-REPLAY"])
        self.assertEqual(code, 0, out[-TAIL:])
        self.assertIn("OK: 1 modules", out)

    def test_TEST_SPEC_EVALS_AC03_eval_replay_trace_and_validate_still_pass(self) -> None:
        # TEST-SPEC-EVALS-AC03: trace reports 5 of 5 ACs tested; validate --require-tests passes.
        _code, out, _err = run_cli(["--root", str(REPO), "trace", "EVAL-REPLAY", "--json"])
        spec = json.loads(out)["specs"][0]
        self.assertEqual((spec["tested"], spec["total"]), (5, 5))
        code, out, _err = run_cli(
            ["--root", str(REPO), "validate", "EVAL-REPLAY", "--require-tests", "--json"]
        )
        report = json.loads(out)
        errors = [i for i in report["issues"] if i.get("severity") == "error"]
        self.assertEqual((code, report["ok"], errors), (0, True, []))


class FailClosedRuleTest(unittest.TestCase):
    """TEST-SPEC-EVALS-AC04: the spec skill asks for fail-closed rules up front."""

    RULE = (
        "fail-closed",
        "guard",
        "gate",
        "parser",
        "validator",
        "missing, empty, malformed or unknown input",
        "never passed silently",
    )

    def step_five(self, path: Path) -> str:
        """Returns step 5 of a new-spec.md file, wrapped lines joined."""
        text = flat(path.read_text(encoding="utf-8"))
        start = text.find("5. **Write `spec.md`**")
        end = text.find("6. **Validate.**")
        self.assertGreaterEqual(start, 0, f"{path}: no step 5")
        self.assertGreater(end, start, f"{path}: no step 6 after step 5")
        return text[start:end]

    def test_TEST_SPEC_EVALS_AC04_both_new_spec_files_hold_the_rule_in_step_5(self) -> None:
        # TEST-SPEC-EVALS-AC04: the plugin part and its portable copy hold the rule in step 5.
        for path in (NEW_SPEC, NEW_SPEC_COPY):
            step = self.step_five(path)
            for phrase in self.RULE:
                with self.subTest(file=path.name, phrase=phrase):
                    self.assertIn(phrase, step)
            with self.subTest(file=path.name, phrase="refused or fails with a message"):
                self.assertRegex(step, r"refused or fails?,? with a message naming it")

    def test_TEST_SPEC_EVALS_AC04_rule_is_not_in_skill_md(self) -> None:
        # TEST-SPEC-EVALS-AC04: the rule lives in new-spec.md, not in the route's SKILL.md.
        self.assertNotIn("fail-closed", SPEC_SKILL.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
