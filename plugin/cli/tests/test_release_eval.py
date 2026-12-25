"""One paid eval run per release on the built dist (spec: RELEASE-EVAL).

AC01: `make release-eval` builds the dist and runs the six release scenarios on it
(the sixth, the Go scenario, since GO-FIXTURE-AC05).
AC02: the result table ends the version's CHANGELOG section; a re-run replaces it.
AC03: a scenario that passed before and fails now is a regression (exit 1).
AC04: a run that cannot finish leaves CHANGELOG.md unchanged (exit 2, or 130).
AC05: `make release-check` reads the table as a sixth part.
AC06: the release rules in CONTRIBUTING.md name the eval run.
RELEASE-EVAL-DEBUG-AC02 amends AC02: the table gains a sixth column, `Failed checks`.

No test starts a model: the dist build and the runner are stubbed, and the
runner's own options are tested with a fake agent.
"""

from __future__ import annotations

import contextlib
import functools
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import tomllib
import unittest
from collections.abc import Sequence
from pathlib import Path
from typing import Any
from unittest import mock

from tests.git_support import git

REPO = Path(__file__).resolve().parents[3]
SCRIPT = REPO / "scripts" / "release_eval.py"
CHECK_SCRIPT = REPO / "scripts" / "release_check.py"
RUNNER_PATH = REPO / "evals" / "agent" / "runner.py"
CONTRIBUTING = REPO / "CONTRIBUTING.md"
SCENARIOS = [
    "evals/init/01-confirm-stack.toml",
    "evals/spec/05-valid-draft.toml",
    "evals/spec-review/01-po-review.toml",
    "evals/fix/01-new-owning-spec.toml",
    "evals/secure/01-no-spec-needed.toml",
    "evals/build/13-go-quick-lane.toml",
]
GO_SCENARIO = REPO / "evals" / "build" / "13-go-quick-lane.toml"
LABELS = [
    "init/01-confirm-stack",
    "spec/05-valid-draft",
    "spec-review/01-po-review",
    "fix/01-new-owning-spec",
    "secure/01-no-spec-needed",
    "build/13-go-quick-lane",
]
GO_LABEL = "build/13-go-quick-lane"
COMMIT = "0123456789abcdef0123456789abcdef01234567"
# The table as written since RELEASE-EVAL-DEBUG-AC02 (amends RELEASE-EVAL-AC02).
HEADER = "| Scenario | Result | Agent calls | Previous result | Previous calls | Failed checks |"
# The table of releases before RELEASE-EVAL-DEBUG; still read as a previous table.
OLD_HEADER = "| Scenario | Result | Agent calls | Previous result | Previous calls |"
# The header line since EVAL-FLAKY-AC02 (amends RELEASE-EVAL-AC02).
NEW_HEADER_LINE = (
    f"Built dist from {COMMIT[:12]}, 1 run per scenario, a failed scenario run once more, "
    "model main."
)


def load(path: Path, name: str) -> Any:
    """Imports a script from its file, failing (not erroring) when it is missing.

    Typed `Any` so tests can patch the module's functions (run, head_commit, GIT).
    """
    if not path.is_file():
        raise AssertionError(f"{path.name} missing")
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def table(
    rows: Sequence[tuple[str, ...]], commit: str = "aaaaaaaaaaaa", failed: bool = False
) -> str:
    """An `### Evals` subsection with the given (scenario, result, calls) rows.

    The old 5-column form by default; `failed=True` gives the 6-column form, with
    each row's fourth item (else `-`) as its `Failed checks` cell.
    """
    header = HEADER if failed else OLD_HEADER
    width = len(cells_of(header))
    body = [
        "### Evals",
        "",
        f"Built dist from {commit}, 1 run per scenario, model main.",
        "",
        header,
        "|" + "---|" * width,
    ]
    for row in rows:
        extra = f" {row[3] if len(row) > 3 else '-'} |" if failed else ""
        body.append(f"| {row[0]} | {row[1]} | {row[2]} | - | - |{extra}")
    return "\n".join(body) + "\n"


@functools.cache
def table_script() -> Any:
    """The release-eval script, loaded once for its table helpers (unpatched copy)."""
    return load(SCRIPT, "release_eval_table_helpers")


def cells_of(line: str) -> list[str]:
    """The cells of one Markdown table line, split by the script's own `cells`."""
    cells: list[str] = table_script().cells(line)
    return cells


def changelog(current: str = "", older: str = "", older2: str = "") -> str:
    """A CHANGELOG with 0.3.0 (current), 0.2.0 and 0.1.0 sections."""
    return (
        "# Changelog\n\n## [Unreleased]\n\n"
        f"## [0.3.0] - 2026-12-23\n\n### Added\n\n- new thing\n\n{current}\n"
        f"## [0.2.0] - 2026-12-10\n\n### Added\n\n- older thing\n\n{older}\n"
        f"## [0.1.0] - 2026-12-01\n\n### Added\n\n- first\n\n{older2}"
    )


def section(text: str, version: str) -> list[str]:
    """The lines of one version section, heading excluded."""
    lines = text.splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith(f"## [{version}]"))
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    return lines[start + 1 : end]


def rows(text: str, version: str) -> dict[str, list[str]]:
    """The Evals table rows of a section: scenario -> its cells."""
    found: dict[str, list[str]] = {}
    for line in section(text, version):
        cells = cells_of(line)
        if line.startswith("|") and cells[0] not in ("Scenario",) and not cells[0].startswith("-"):
            found[cells[0]] = cells
    return found


def outcome(
    passed: bool, calls: int = 3, skipped: list[str] | None = None, runs: int = 1
) -> dict[str, Any]:
    """One scenario of the runner's JSON for one run (`runs=0`: the runner skipped it)."""
    return {
        "name": "x",
        "runs": runs,
        "passed": 1 if passed else 0,
        "pass_rate": 1.0 if passed else 0.0,
        "accepted": passed,
        "failed_checks": {} if passed else {"1:transcript": 1},
        "skipped": skipped or [],
        "agent_calls": calls,
    }


class Project:
    """A temp release checkout with a version file and a CHANGELOG."""

    def __init__(self, test: unittest.TestCase, text: str, version: str = "0.3.0") -> None:
        self.root = Path(tempfile.mkdtemp(prefix="re-test-"))
        test.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        init = self.root / "plugin" / "cli" / "src" / "specone" / "__init__.py"
        init.parent.mkdir(parents=True)
        init.write_text(f'"""specone."""\n\n__version__ = "{version}"\n', encoding="utf-8")
        self.changelog = self.root / "CHANGELOG.md"
        self.changelog.write_text(text, encoding="utf-8")

    def text(self) -> str:
        return self.changelog.read_text(encoding="utf-8")


def failed_rows(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The rows a re-run gets by default (EVAL-FLAKY-AC01): each failed row fails again."""
    return [json.loads(json.dumps(r)) for r in results if r["runs"] > 0 and r["passed"] < r["runs"]]


class Eval:
    """Runs `release_eval.main` in-process with a stubbed build and runner.

    The first runner call answers `results`; a second call (the re-run of
    EVAL-FLAKY-AC01) answers `rerun`, by default the failed rows failing again
    with the same labels. `rerun_*` options make the second call fail;
    `first_out` makes the first call answer that text instead of the report.
    """

    def __init__(self, test: unittest.TestCase) -> None:
        self.test = test
        self.module = load(SCRIPT, "release_eval_under_test")
        self.calls: list[list[str]] = []

    def runner_calls(self) -> list[list[str]]:
        """The argv of each runner call, in order."""
        return [c for c in self.calls if "evals/agent/runner.py" in c]

    def main(
        self,
        project: Project,
        results: list[dict[str, Any]] | None = None,
        build: int = 0,
        runner: int | None = None,
        stop: bool = False,
        argv: list[str] | None = None,
        on_build: Any = None,
        on_runner: Any = None,
        rerun: list[dict[str, Any]] | None = None,
        rerun_runner: int | None = None,
        rerun_stop: bool = False,
        rerun_cannot_start: bool = False,
        rerun_out: str | None = None,
        first_out: str | None = None,
    ) -> tuple[int, str, str]:
        results = results if results is not None else [outcome(True) for _ in SCENARIOS]
        second = rerun if rerun is not None else failed_rows(results)
        first_call = len(self.runner_calls())  # earlier main() calls on this stub

        def fake_run(command: list[str], env: Any = None, capture: bool = False) -> Any:
            self.calls.append(list(command))
            if "scripts/dist.py" in command:
                if on_build is not None:
                    on_build()
                return build, ""
            if on_runner is not None:
                on_runner()
            if len(self.runner_calls()) - first_call > 1:
                if rerun_cannot_start:
                    raise OSError(2, "No such file or directory")
                if rerun_stop:
                    raise KeyboardInterrupt
                if rerun_out is not None:
                    return (rerun_runner if rerun_runner is not None else 1), rerun_out
                accepted = all(r["accepted"] for r in second)
                code = rerun_runner if rerun_runner is not None else (0 if accepted else 1)
                return code, json.dumps({"scenarios": second, "rejected": []})
            if stop:
                raise KeyboardInterrupt
            if first_out is not None:
                return (runner if runner is not None else 0), first_out
            report = {"scenarios": results, "rejected": []}
            code = (
                runner if runner is not None else (0 if all(r["accepted"] for r in results) else 1)
            )
            return code, json.dumps(report)

        self.module.run = fake_run
        self.module.head_commit = lambda root: COMMIT
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = self.module.main(argv if argv is not None else ["--py", "P"], root=project.root)
        return code, out.getvalue(), err.getvalue()


def every(*results: str) -> list[tuple[str, ...]]:
    """Rows for the release scenarios with the given results, in order."""
    return [(label, result, "4") for label, result in zip(LABELS, results, strict=True)]


class OneTargetAC01(unittest.TestCase):
    """RELEASE-EVAL-AC01: one target runs the release scenarios on the built dist."""

    def test_RELEASE_EVAL_AC01_builds_then_runs_six_scenarios_in_order(self) -> None:
        # RELEASE-EVAL-DEBUG-AC01 amends the command: --jobs 3 --keep-failed before the scenarios.
        run = Eval(self)
        project = Project(self, changelog())
        code, _out, err = run.main(project)
        self.assertEqual(code, 0, err)
        self.assertEqual(run.calls[0], ["P", "scripts/dist.py", "build", "--repo", "."])
        self.assertEqual(
            run.calls[1],
            [
                "P",
                "evals/agent/runner.py",
                "--runs",
                "1",
                "--model-main",
                "--json",
                "--plugin-dir",
                "build/dist/plugin",
                "--jobs",
                "3",
                "--keep-failed",
                "build/release-eval",
                *SCENARIOS,
            ],
        )
        for path in SCENARIOS:
            self.assertTrue((REPO / path).is_file(), path)

    @unittest.skipUnless(shutil.which("make"), "make not installed")
    def test_RELEASE_EVAL_AC01_make_target_runs_the_script(self) -> None:
        proc = subprocess.run(
            ["make", "-n", "release-eval", "PY=/the/py"],
            cwd=REPO,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        call = [line for line in proc.stdout.splitlines() if "scripts/release_eval.py" in line]
        self.assertEqual(len(call), 1, proc.stdout)
        self.assertTrue(call[0].lstrip().startswith("/the/py "), call[0])


class RunnerOptionsAC01(unittest.TestCase):
    """RELEASE-EVAL-AC01: the runner's --plugin-dir and agent_calls."""

    def setUp(self) -> None:
        self.runner = load(RUNNER_PATH, "agent_runner_release_eval")
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def scenario(self, runs: int = 1) -> Path:
        path = self.tmp / "01-demo.toml"
        body = f"""
            name = "01-demo"
            fixture = "empty"
            runs = {runs}
            [user_script]
            say = ["/specone:help"]
            [[user_script.answers]]
            when = '(?i)which name\\?'
            answer = "Use DEMO."
            [[checks]]
            kind = "transcript"
            match = 'Done'
            """
        path.write_text(textwrap.dedent(body), encoding="utf-8")
        return path

    def main(self, args: list[str], agent: Any = None) -> tuple[int, dict[str, Any]]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = self.runner.main([*args, "--json"], agent=agent)
        return code, json.loads(out.getvalue())

    def test_RELEASE_EVAL_AC01_plugin_dir_in_dry_run_else_source_plugin(self) -> None:
        dist = self.tmp / "dist-plugin"
        dist.mkdir()
        path = str(self.scenario())
        _code, plan = self.main([path, "--dry-run", "--plugin-dir", str(dist)])
        command = plan["command"]
        self.assertEqual(command[command.index("--plugin-dir") + 1], str(dist.resolve()))
        _code, plan = self.main([path, "--dry-run"])
        command = plan["command"]
        self.assertEqual(command[command.index("--plugin-dir") + 1], str(self.runner.PLUGIN))

    @unittest.skipIf(os.name == "nt", "a POSIX script as the agent program")
    def test_RELEASE_EVAL_AC01_plugin_dir_in_every_agent_call(self) -> None:
        dist = self.tmp / "dist-plugin"
        dist.mkdir()
        record = self.tmp / "argv.jsonl"
        fake = self.tmp / "fake-claude"
        result = json.dumps({"type": "result", "result": "Done.", "session_id": "s1"})
        fake.write_text(
            f"#!{sys.executable}\nimport json, sys\n"
            f"open({str(record)!r}, 'a').write(json.dumps(sys.argv[1:]) + '\\n')\n"
            f"print({result!r})\n",
            encoding="utf-8",
        )
        fake.chmod(0o755)
        code, _report = self.main(
            [str(self.scenario(runs=2)), "--agent-cmd", str(fake), "--plugin-dir", str(dist)]
        )
        self.assertEqual(code, 0)
        calls = [json.loads(line) for line in record.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(calls), 2)
        for argv in calls:
            self.assertEqual(argv[argv.index("--plugin-dir") + 1], str(dist.resolve()))
            self.assertNotIn(str(self.runner.PLUGIN), argv)

    def test_RELEASE_EVAL_AC01_agent_calls_counts_every_turn_of_every_run(self) -> None:
        replies: list[str] = []

        def agent(message: str, session: str | None, cwd: Path) -> Any:
            text = "Which name? Suggested: DEMO" if message == "/specone:help" else "Done."
            replies.append(text)
            return "s1", text, []

        code, report = self.main([str(self.scenario(runs=2))], agent)
        self.assertEqual(code, 0, report)
        self.assertEqual(report["scenarios"][0]["agent_calls"], 4)
        self.assertEqual(len(replies), 4)

    def test_RELEASE_EVAL_AC01_agent_calls_keeps_turns_of_a_run_that_errors(self) -> None:
        # Review F1: a runner_error run still counts the calls it made before the error.
        def agent(message: str, session: str | None, cwd: Path) -> Any:
            if message != "/specone:help":
                raise RuntimeError("agent broke")
            return "s1", "Which name? Suggested: DEMO", []

        _code, report = self.main([str(self.scenario())], agent)
        row = report["scenarios"][0]
        self.assertEqual(row["failed_checks"], {"runner_error": 1})
        self.assertEqual(row["agent_calls"], 1)


class TableAC02(unittest.TestCase):
    """RELEASE-EVAL-AC02: the result table goes into the release notes."""

    def test_RELEASE_EVAL_AC02_section_ends_with_evals_line_and_table(self) -> None:
        # RELEASE-EVAL-DEBUG-AC02 amends the header: a sixth column, Failed checks.
        # EVAL-FLAKY-AC02 amends the header line and sums both runs' calls of a FAIL row.
        run = Eval(self)
        project = Project(self, changelog())
        results = [outcome(True, calls=i + 2) for i in range(len(SCENARIOS))]
        results[2] = outcome(False, calls=9)
        code, _out, err = run.main(project, results)
        self.assertEqual(code, 0, err)
        lines = [line for line in section(project.text(), "0.3.0") if line.strip()]
        start = lines.index("### Evals")
        self.assertEqual(lines[start + 1], NEW_HEADER_LINE)
        self.assertEqual(re.sub(r"\s+", " ", lines[start + 2]), HEADER)
        body = lines[start + 4 :]
        self.assertEqual([c.split("|")[1].strip() for c in body], LABELS)
        got = rows(project.text(), "0.3.0")
        self.assertEqual(got["init/01-confirm-stack"][1:3], ["pass", "2"])
        self.assertEqual(got["spec-review/01-po-review"][1:3], ["FAIL", "18"])

    def test_RELEASE_EVAL_AC02_skipped_checks_count_neither_way(self) -> None:
        run = Eval(self)
        project = Project(self, changelog())
        results = [outcome(True, skipped=["check 3:subagent"]) for _ in SCENARIOS]
        code, _out, err = run.main(project, results)
        self.assertEqual(code, 0, err)
        self.assertEqual({r[1] for r in rows(project.text(), "0.3.0").values()}, {"pass"})

    def test_RELEASE_EVAL_AC02_rerun_replaces_table_other_lines_unchanged(self) -> None:
        run = Eval(self)
        original = changelog(older=table(every(*["pass"] * len(LABELS))))
        project = Project(self, original)
        self.assertEqual(run.main(project)[0], 0)
        fails = [outcome(False, calls=7) for _ in SCENARIOS]
        run.main(project, fails)
        text = project.text()
        self.assertEqual(section(text, "0.3.0").count("### Evals"), 1)
        # EVAL-FLAKY-AC02: a FAIL row's Agent calls is the sum of both runs (7 + 7).
        self.assertEqual({r[1:3][1] for r in rows(text, "0.3.0").values()}, {"14"})
        current = section(text, "0.3.0")
        kept = current[: current.index("### Evals")]
        new_lines = text.splitlines()
        start = new_lines.index("## [0.3.0] - 2026-12-23")
        rebuilt = [*new_lines[: start + 1], *kept, *new_lines[start + 1 + len(current) :]]
        self.assertEqual(
            [line for line in rebuilt if line.strip()],
            [line for line in original.splitlines() if line.strip()],
        )


class RegressionAC03(unittest.TestCase):
    """RELEASE-EVAL-AC03: a scenario that passed before and fails now is a regression."""

    def test_RELEASE_EVAL_AC03_previous_from_nearest_older_table_else_dash(self) -> None:
        run = Eval(self)
        nearest = table(
            [(LABELS[0], "pass", "5"), (LABELS[1], "FAIL", "6"), (LABELS[2], "pass", "7")]
        )
        oldest = table([(label, "FAIL", "1") for label in LABELS])
        project = Project(self, changelog(older=nearest, older2=oldest))
        run.main(project)
        got = rows(project.text(), "0.3.0")
        self.assertEqual(got[LABELS[0]][3:5], ["pass", "5"])
        self.assertEqual(got[LABELS[1]][3:5], ["FAIL", "6"])
        self.assertEqual(got[LABELS[3]][3:5], ["-", "-"])
        bare = Project(self, changelog())
        run.main(bare)
        self.assertEqual({tuple(r[3:5]) for r in rows(bare.text(), "0.3.0").values()}, {("-", "-")})

    def test_RELEASE_EVAL_AC03_pass_then_fail_is_regression_exit_1(self) -> None:
        run = Eval(self)
        project = Project(self, changelog(older=table(every(*["pass"] * len(LABELS)))))
        results = [outcome(True) for _ in SCENARIOS]
        results[3] = outcome(False)
        code, _out, _err = run.main(project, results)
        self.assertEqual(code, 1)
        self.assertEqual(rows(project.text(), "0.3.0")[LABELS[3]][1], "FAIL (regression)")
        code, _out, _err = run.main(project)
        self.assertEqual(code, 0)

    def test_RELEASE_EVAL_AC03_failing_again_or_first_time_is_plain_fail(self) -> None:
        run = Eval(self)
        previous = [
            (LABELS[0], "FAIL", "1"),
            (LABELS[1], "FAIL (regression)", "1"),
            (LABELS[2], "FAIL (accepted: flaky model)", "1"),
        ]
        project = Project(self, changelog(older=table(previous)))
        results = [outcome(False) for _ in SCENARIOS]
        code, _out, _err = run.main(project, results)
        self.assertEqual(code, 0)
        self.assertEqual({r[1] for r in rows(project.text(), "0.3.0").values()}, {"FAIL"})

    def test_RELEASE_EVAL_AC03_unreadable_previous_table_warns_and_counts_as_none(self) -> None:
        run = Eval(self)
        broken = "### Evals\n\nBuilt dist from aaaaaaaaaaaa, 1 run per scenario, model main.\n\n"
        broken += "| Name | Outcome |\n|---|---|\n| init/01-confirm-stack | pass |\n"
        project = Project(self, changelog(older=broken))
        results = [outcome(False) for _ in SCENARIOS]
        code, out, err = run.main(project, results)
        self.assertEqual(code, 0)
        self.assertRegex(out + err, r"(?i)warning.*0\.2\.0")
        self.assertEqual(
            {tuple(r[3:5]) for r in rows(project.text(), "0.3.0").values()}, {("-", "-")}
        )
        empty = Project(
            self, changelog(older="### Evals\n\n" + OLD_HEADER + "\n|---|---|---|---|---|\n")
        )
        code, out, err = run.main(empty, results)
        self.assertRegex(out + err, r"(?i)warning.*0\.2\.0")


class NothingWrittenAC04(unittest.TestCase):
    """RELEASE-EVAL-AC04: a run that cannot finish writes nothing."""

    def test_RELEASE_EVAL_AC04_missing_section_build_or_runner_failure_exit_2(self) -> None:
        cases: list[tuple[str, dict[str, Any], str, str]] = [
            ("section", {}, "0.4.0", r"make release VERSION=0\.4\.0"),
            ("build", {"build": 1}, "0.3.0", r"(?i)build"),
            ("runner", {"runner": 2}, "0.3.0", r"(?i)runner"),
        ]
        for name, kwargs, version, message in cases:
            with self.subTest(case=name):
                run = Eval(self)
                project = Project(self, changelog(), version=version)
                before = project.changelog.read_bytes()
                code, out, err = run.main(project, **kwargs)
                self.assertEqual(code, 2)
                self.assertRegex(out + err, message)
                self.assertEqual(project.changelog.read_bytes(), before)
                if name == "section":
                    self.assertEqual(run.calls, [])

    def test_RELEASE_EVAL_AC04_ctrl_c_exits_130_unchanged(self) -> None:
        run = Eval(self)
        project = Project(self, changelog())
        before = project.changelog.read_bytes()
        code, _out, _err = run.main(project, stop=True)
        self.assertEqual(code, 130)
        self.assertEqual(project.changelog.read_bytes(), before)


KEEP_DIR = "build/release-eval"
RERUN_DIR = "build/release-eval/rerun"


def assert_names_both_folders(test: unittest.TestCase, output: str) -> None:
    """EVAL-FLAKY-AC01: the transcript message names the first-run and the re-run folder."""
    line = next((x for x in output.splitlines() if "transcripts of the failed runs" in x), "")
    test.assertTrue(line, f"no transcript message in: {output!r}")
    test.assertRegex(line, r"build/release-eval(?!/)", "the first-run folder is not named")
    test.assertIn(RERUN_DIR, line, "the re-run folder is not named")


def clock(*values: float) -> Any:
    """A stub CLOCK that returns the given values in order, then the last one again."""
    queue = list(values)

    def now() -> float:
        return queue.pop(0) if len(queue) > 1 else queue[0]

    return now


class KeepFailedDebugAC01(unittest.TestCase):
    """RELEASE-EVAL-DEBUG-AC01: failed transcripts kept, old ones removed, wall time printed."""

    def test_RELEASE_EVAL_DEBUG_AC01_old_transcripts_removed_after_build_before_runner(
        self,
    ) -> None:
        run = Eval(self)
        project = Project(self, changelog())
        old = project.root / KEEP_DIR / "init-01-confirm-stack-1.json"
        old.parent.mkdir(parents=True)
        old.write_text("{}", encoding="utf-8")
        seen: dict[str, bool] = {}
        code, _out, err = run.main(
            project,
            on_build=lambda: seen.update(at_build=old.exists()),
            on_runner=lambda: seen.update(at_runner=old.exists()),
        )
        self.assertEqual(code, 0, err)
        self.assertTrue(seen.get("at_build"), "the old transcript was removed before the build")
        self.assertIn("at_runner", seen, "the runner was not called")
        self.assertFalse(seen["at_runner"], "an old transcript is still there at the runner")

    def test_RELEASE_EVAL_DEBUG_AC01_folder_that_cannot_be_removed_exits_2_unchanged(
        self,
    ) -> None:
        run = Eval(self)
        project = Project(self, changelog())
        blocker = project.root / KEEP_DIR
        blocker.parent.mkdir(parents=True)
        blocker.write_text("not a folder", encoding="utf-8")
        before = project.changelog.read_bytes()
        code, out, err = run.main(project)
        self.assertEqual(code, 2, "a build/release-eval that cannot be removed must stop the run")
        self.assertIn(KEEP_DIR, out + err)
        self.assertEqual(project.changelog.read_bytes(), before)
        self.assertEqual(len(run.calls), 1, "the runner must not start")

    def test_RELEASE_EVAL_DEBUG_AC01_prints_the_runner_wall_time(self) -> None:
        run = Eval(self)
        run.module.CLOCK = clock(100.0, 225.0)
        project = Project(self, changelog())
        code, out, err = run.main(project)
        self.assertEqual(code, 0, err)
        self.assertIn("release-eval: the runner took 2 min 5 s", out + err)

    def test_RELEASE_EVAL_DEBUG_AC01_transcript_line_unless_only_runner_error(self) -> None:
        # EVAL-FLAKY-AC01 amends the message: it names both folders (first runs, re-runs).
        run = Eval(self)
        run.module.CLOCK = clock(0.0, 61.0)
        project = Project(self, changelog())
        results = [outcome(True) for _ in SCENARIOS]
        results[0] = outcome(False)
        results[0]["failed_checks"] = {"3:questions": 1}
        code, out, err = run.main(project, results)
        self.assertEqual(code, 0, err)
        assert_names_both_folders(self, out + err)
        self.assertIn("release-eval: the runner took 1 min 1 s", out + err)
        run = Eval(self)
        run.module.CLOCK = clock(0.0, 61.0)
        project = Project(self, changelog())
        results[0]["failed_checks"] = {"runner_error": 1}
        code, out, err = run.main(project, results)
        self.assertNotIn("transcripts of the failed runs", out + err)
        self.assertIn("release-eval: the runner took 1 min 1 s", out + err)


def runner_argv(keep: str, *paths: str) -> list[str]:
    """The release runner call with the given --keep-failed folder and scenario files."""
    return [
        "P",
        "evals/agent/runner.py",
        "--runs",
        "1",
        "--model-main",
        "--json",
        "--plugin-dir",
        "build/dist/plugin",
        "--jobs",
        "3",
        "--keep-failed",
        keep,
        *paths,
    ]


class RerunFlakyAC01(unittest.TestCase):
    """EVAL-FLAKY-AC01: a failed scenario runs once more."""

    def test_EVAL_FLAKY_AC01_second_call_runs_only_failed_files_in_order(self) -> None:
        run = Eval(self)
        project = Project(self, changelog())
        results = [outcome(True) for _ in SCENARIOS]
        results[1] = outcome(False)
        results[4] = outcome(False)
        results[-1] = outcome(False, calls=0, runs=0, skipped=["needs go"])
        results[-1]["accepted"] = True
        code, _out, err = run.main(project, results)
        self.assertIn(code, (0, 1), err)
        calls = run.runner_calls()
        self.assertEqual(len(calls), 2, "a failed scenario must run once more")
        self.assertEqual(calls[0], runner_argv(KEEP_DIR, *SCENARIOS))
        self.assertEqual(calls[1], runner_argv(RERUN_DIR, SCENARIOS[1], SCENARIOS[4]))

    def test_EVAL_FLAKY_AC01_no_second_call_when_nothing_failed(self) -> None:
        run = Eval(self)
        project = Project(self, changelog())
        results = [outcome(True) for _ in SCENARIOS]
        results[-1] = outcome(False, calls=0, runs=0, skipped=["needs go"])
        results[-1]["accepted"] = True
        code, _out, err = run.main(project, results)
        self.assertEqual(code, 0, err)
        self.assertEqual(len(run.runner_calls()), 1)
        # The new table proves the run got through the place where a re-run would start.
        self.assertIn(LABELS[0], rows(project.text(), "0.3.0"))

    def test_EVAL_FLAKY_AC01_wall_time_is_the_sum_of_both_calls(self) -> None:
        run = Eval(self)
        run.module.CLOCK = clock(0.0, 61.0, 100.0, 164.0)
        project = Project(self, changelog())
        results = [outcome(True) for _ in SCENARIOS]
        results[2] = outcome(False)
        code, out, err = run.main(project, results)
        self.assertEqual(code, 0, err)
        self.assertEqual(len(run.runner_calls()), 2, "a failed scenario must run once more")
        self.assertIn("release-eval: the runner took 2 min 5 s", out + err)

    def test_EVAL_FLAKY_AC01_wall_time_printed_before_a_bad_report_stops_the_run(self) -> None:
        # RELEASE-EVAL-DEBUG-AC01: after the runner exits 0 or 1, the wall time is printed,
        # even when its output is not the expected report.
        for runner in (0, 1):
            with self.subTest(runner=runner):
                run = Eval(self)
                run.module.CLOCK = clock(10.0, 75.0)
                project = Project(self, changelog())
                before = project.changelog.read_bytes()
                code, out, err = run.main(project, runner=runner, first_out="not json")
                self.assertEqual(len(run.runner_calls()), 1)
                self.assertIn("release-eval: the runner took 1 min 5 s", out + err)
                self.assertEqual(code, 2, out + err)
                self.assertEqual(project.changelog.read_bytes(), before)

    def test_EVAL_FLAKY_AC01_transcript_message_names_both_folders_for_a_flaky_row(
        self,
    ) -> None:
        run = Eval(self)
        project = Project(self, changelog())
        results = [outcome(True) for _ in SCENARIOS]
        results[4] = outcome(False)
        results[4]["failed_checks"] = {"3:questions": 1}
        code, out, err = run.main(project, results, rerun=[outcome(True)])
        self.assertEqual(code, 0, err)
        self.assertEqual(len(run.runner_calls()), 2, "a failed scenario must run once more")
        assert_names_both_folders(self, out + err)

    def test_EVAL_FLAKY_AC01_second_call_failure_exits_2_unchanged(self) -> None:
        two_failed = [outcome(False), outcome(False)]
        cases: list[tuple[str, dict[str, Any]]] = [
            ("cannot start", {"rerun_cannot_start": True}),
            ("exit 2", {"rerun_runner": 2}),
            ("wrong count", {"rerun": two_failed}),
            ("bad JSON", {"rerun_out": "not json"}),
        ]
        for name, kwargs in cases:
            with self.subTest(case=name):
                run = Eval(self)
                project = Project(self, changelog())
                before = project.changelog.read_bytes()
                results = [outcome(True) for _ in SCENARIOS]
                results[3] = outcome(False)
                code, out, err = run.main(project, results, **kwargs)
                self.assertEqual(len(run.runner_calls()), 2, "a failed scenario must run once more")
                self.assertEqual(code, 2, out + err)
                self.assertEqual(project.changelog.read_bytes(), before)

    def test_EVAL_FLAKY_AC01_ctrl_c_in_second_call_exits_130_unchanged(self) -> None:
        run = Eval(self)
        project = Project(self, changelog())
        before = project.changelog.read_bytes()
        results = [outcome(True) for _ in SCENARIOS]
        results[0] = outcome(False)
        code, _out, _err = run.main(project, results, rerun_stop=True)
        self.assertEqual(len(run.runner_calls()), 2, "a failed scenario must run once more")
        self.assertEqual(code, 130)
        self.assertEqual(project.changelog.read_bytes(), before)


class FailedChecksDebugAC02(unittest.TestCase):
    """RELEASE-EVAL-DEBUG-AC02: the table names the failed checks."""

    def test_RELEASE_EVAL_DEBUG_AC02_sixth_column_sorted_labels_dash_for_pass_and_skipped(
        self,
    ) -> None:
        run = Eval(self)
        project = Project(self, changelog(older=table([(LABELS[1], "pass", "4")])))
        results = [outcome(True) for _ in SCENARIOS]
        results[0] = outcome(False)
        results[0]["failed_checks"] = {"3:questions": 1, "1:transcript": 2}
        results[1] = outcome(False)
        results[1]["failed_checks"] = {"runner_error": 1}
        results[-1] = outcome(False, calls=0, runs=0, skipped=["needs go"])
        results[-1]["accepted"] = True
        _code, _out, err = run.main(project, results)
        lines = section(project.text(), "0.3.0")
        header = next((line for line in lines if line.startswith("| Scenario")), "")
        self.assertEqual(cells_of(header), cells_of(HEADER), err)
        got = rows(project.text(), "0.3.0")
        # EVAL-FLAKY-AC02: a FAIL row's Agent calls is the sum of both runs (3 + 3).
        self.assertEqual(got[LABELS[0]][1:], ["FAIL", "6", "-", "-", "1:transcript, 3:questions"])
        self.assertEqual(got[LABELS[1]][1], "FAIL (regression)")
        self.assertEqual(got[LABELS[1]][5:], ["runner_error"])
        self.assertEqual(got[LABELS[2]][1:], ["pass", "3", "-", "-", "-"])
        self.assertEqual(got[GO_LABEL][1:], ["skipped", "0", "-", "-", "-"])

    def test_RELEASE_EVAL_DEBUG_AC02_pipe_in_a_label_is_escaped(self) -> None:
        run = Eval(self)
        project = Project(self, changelog())
        results = [outcome(True) for _ in SCENARIOS]
        results[3] = outcome(False)
        results[3]["failed_checks"] = {"2:command (a|b)": 1}
        _code, _out, err = run.main(project, results)
        row = rows(project.text(), "0.3.0").get(LABELS[3], [])
        self.assertEqual(len(row), 6, err)
        self.assertEqual(row[5], "2:command (a\\|b)")

    def test_RELEASE_EVAL_DEBUG_AC02_line_break_in_a_label_is_one_space(self) -> None:
        run = Eval(self)
        project = Project(self, changelog())
        results = [outcome(True) for _ in SCENARIOS]
        results[3] = outcome(False)
        results[3]["failed_checks"] = {"2:a\nb": 1, "3:c\r\nd\re": 1, "4:f\u2028g": 1}
        _code, _out, err = run.main(project, results)
        row = rows(project.text(), "0.3.0").get(LABELS[3], [])
        self.assertEqual(len(row), 6, err)
        self.assertEqual(row[5], "2:a b, 3:c d e, 4:f g")
        self.assertEqual(len(rows(project.text(), "0.3.0")), len(SCENARIOS), err)

    def test_RELEASE_EVAL_DEBUG_AC02_old_five_column_previous_table_still_read(self) -> None:
        run = Eval(self)
        older = table(every(*["pass"] * len(LABELS)))
        self.assertIn(OLD_HEADER, older)
        project = Project(self, changelog(older=older))
        results = [outcome(True) for _ in SCENARIOS]
        results[0] = outcome(False)
        results[0]["failed_checks"] = {"3:questions": 1}
        code, _out, err = run.main(project, results)
        self.assertEqual(code, 1, err)
        got = rows(project.text(), "0.3.0")
        # EVAL-FLAKY-AC02: a FAIL row's Agent calls is the sum of both runs (3 + 3).
        self.assertEqual(got[LABELS[0]][1:], ["FAIL (regression)", "6", "pass", "4", "3:questions"])
        self.assertEqual(got[LABELS[2]][1:], ["pass", "3", "pass", "4", "-"])

    def test_RELEASE_EVAL_DEBUG_AC02_row_without_failed_checks_exits_2_unchanged(self) -> None:
        for name, value in (("missing", None), ("not an object", ["3:questions"])):
            with self.subTest(case=name):
                run = Eval(self)
                project = Project(self, changelog())
                before = project.changelog.read_bytes()
                results = [outcome(True) for _ in SCENARIOS]
                results[2] = outcome(False)
                if value is None:
                    del results[2]["failed_checks"]
                else:
                    results[2]["failed_checks"] = value
                code, out, err = run.main(project, results)
                self.assertEqual(code, 2, "a row with no failed_checks object must stop the run")
                self.assertRegex(out + err, r"(?i)not the expected JSON")
                self.assertEqual(project.changelog.read_bytes(), before)


class FlakyTableAC02(unittest.TestCase):
    """EVAL-FLAKY-AC02: the table shows flaky results, which never count as regressions."""

    def test_EVAL_FLAKY_AC02_header_line_says_a_failed_scenario_runs_once_more(self) -> None:
        run = Eval(self)
        project = Project(self, changelog())
        code, _out, err = run.main(project)
        self.assertEqual(code, 0, err)
        lines = [" ".join(line.split()) for line in section(project.text(), "0.3.0")]
        self.assertIn(NEW_HEADER_LINE, lines)

    def test_EVAL_FLAKY_AC02_results_pass_flaky_fail_skipped_and_summed_calls(self) -> None:
        run = Eval(self)
        project = Project(self, changelog())
        results = [outcome(True, calls=2) for _ in SCENARIOS]
        results[1] = outcome(False, calls=3)
        results[2] = outcome(False, calls=3)
        results[-1] = outcome(False, calls=0, runs=0, skipped=["needs go"])
        results[-1]["accepted"] = True
        rerun = [outcome(True, calls=4), outcome(False, calls=5)]
        code, _out, err = run.main(project, results, rerun=rerun)
        self.assertEqual(code, 0, err)
        got = rows(project.text(), "0.3.0")
        self.assertEqual(got[LABELS[0]][1:3], ["pass", "2"])
        self.assertEqual(got[LABELS[1]][1:3], ["flaky", "7"])
        self.assertEqual(got[LABELS[2]][1:3], ["FAIL", "8"])
        self.assertEqual(got[GO_LABEL][1:3], ["skipped", "0"])

    def test_EVAL_FLAKY_AC02_failed_checks_first_run_for_flaky_both_runs_for_fail(self) -> None:
        run = Eval(self)
        project = Project(self, changelog())
        results = [outcome(True) for _ in SCENARIOS]
        results[1] = outcome(False)
        results[1]["failed_checks"] = {"3:questions": 1}
        results[2] = outcome(False)
        results[2]["failed_checks"] = {"3:questions": 1, "1:transcript": 1}
        second = outcome(False)
        second["failed_checks"] = {"5:state": 1, "3:questions": 1}
        code, _out, err = run.main(project, results, rerun=[outcome(True), second])
        self.assertEqual(code, 0, err)
        got = rows(project.text(), "0.3.0")
        self.assertEqual(got[LABELS[1]][1], "flaky")
        self.assertEqual(got[LABELS[1]][5], "3:questions")
        self.assertEqual(got[LABELS[2]][5], "1:transcript, 3:questions, 5:state")

    def test_EVAL_FLAKY_AC02_flaky_is_never_a_regression_exit_0(self) -> None:
        run = Eval(self)
        project = Project(self, changelog(older=table(every(*["pass"] * len(LABELS)))))
        results = [outcome(True) for _ in SCENARIOS]
        results[3] = outcome(False)
        code, _out, err = run.main(project, results, rerun=[outcome(True)])
        self.assertEqual(code, 0, err)
        self.assertEqual(rows(project.text(), "0.3.0")[LABELS[3]][1], "flaky")

    def test_EVAL_FLAKY_AC02_previous_flaky_then_two_failures_is_regression_exit_1(
        self,
    ) -> None:
        run = Eval(self)
        project = Project(self, changelog(older=table([(LABELS[3], "flaky", "6")])))
        results = [outcome(True) for _ in SCENARIOS]
        results[3] = outcome(False)
        code, _out, err = run.main(project, results)
        self.assertEqual(code, 1, err)
        self.assertEqual(rows(project.text(), "0.3.0")[LABELS[3]][1], "FAIL (regression)")


@unittest.skipUnless(shutil.which("git"), "git not installed")
class ReleaseCheckPartAC05(unittest.TestCase):
    """RELEASE-EVAL-AC05: the release check reads the table."""

    def repo(self, tables: str) -> tuple[Project, str]:
        """A git repo whose HEAD has plugin/ and a CHANGELOG naming its own commit."""
        project = Project(self, changelog())
        git(project.root, "init", "-q")
        (project.root / "plugin" / "skill.md").write_text("one\n", encoding="utf-8")
        git(project.root, "add", "-A")
        git(project.root, "commit", "-q", "-m", "release")
        head = git(project.root, "rev-parse", "HEAD")
        project.changelog.write_text(
            changelog(current=tables.format(c=head[:12])), encoding="utf-8"
        )
        git(project.root, "commit", "-q", "-am", "evals")
        return project, head

    def check(self, project: Project, git_program: str | None = None) -> tuple[int, str]:
        module = load(SCRIPT, "release_eval_check_under_test")

        def no_run(*_args: Any, **_kwargs: Any) -> Any:
            raise AssertionError("--check started a process through run()")

        module.run = no_run
        if git_program is not None:
            module.GIT = git_program
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = module.main(["--check"], root=project.root)
        return code, out.getvalue()

    def good(self, *results: str) -> str:
        rows_ = every(*results) if results else every(*["pass"] * len(LABELS))
        return table(rows_, commit="{c}")

    def test_RELEASE_EVAL_AC05_sixth_part_last_reads_only(self) -> None:
        module = load(CHECK_SCRIPT, "release_check_six")
        got = module.parts("/b/", "/p")
        names = [part[0] for part in got]
        self.assertEqual(names[-1], "release-eval")  # last, after releases-stale
        self.assertLess(names.index("releases-stale"), names.index("release-eval"))
        self.assertEqual(got[-1][1], ["/p", "scripts/release_eval.py", "--check"])
        project, _head = self.repo(self.good())
        code, out = self.check(project)
        self.assertEqual(code, 0, out)

    def test_RELEASE_EVAL_AC05_missing_table_or_regression_fails(self) -> None:
        project = Project(self, changelog())
        code, out = self.check(project)
        self.assertEqual(code, 1)
        self.assertIn("make release-eval", out)
        project, _head = self.repo(
            self.good("pass", "FAIL (regression)", "pass", "pass", "pass", "pass")
        )
        code, out = self.check(project)
        self.assertEqual(code, 1)
        self.assertIn("spec/05-valid-draft", out)
        self.assertRegex(out, r"(?i)regression")

    def test_RELEASE_EVAL_AC05_plugin_change_after_eval_commit_is_stale(self) -> None:
        project, _head = self.repo(self.good())
        (project.root / "docs.md").write_text("docs only\n", encoding="utf-8")
        git(project.root, "add", "-A")
        git(project.root, "commit", "-q", "-m", "docs")
        self.assertEqual(self.check(project)[0], 0)
        (project.root / "plugin" / "skill.md").write_text("two\n", encoding="utf-8")
        git(project.root, "commit", "-q", "-am", "skill change")
        code, out = self.check(project)
        self.assertEqual(code, 1)
        self.assertRegex(out, r"(?i)stale")
        self.assertIn("plugin/skill.md", out)

    def test_RELEASE_EVAL_AC05_cli_tests_change_alone_is_not_stale(self) -> None:
        project, _head = self.repo(self.good())
        tests = project.root / "plugin" / "cli" / "tests"
        tests.mkdir(parents=True)
        (tests / "test_x.py").write_text("x = 1\n", encoding="utf-8")
        git(project.root, "add", "-A")
        git(project.root, "commit", "-q", "-m", "test-only fix")
        code, out = self.check(project)
        self.assertEqual(code, 0, out)
        (project.root / "plugin" / "cli" / "tool.py").write_text("y = 2\n", encoding="utf-8")
        git(project.root, "add", "-A")
        git(project.root, "commit", "-q", "-m", "cli change")
        code, out = self.check(project)
        self.assertEqual(code, 1)
        self.assertIn("plugin/cli/tool.py", out)
        self.assertNotIn("test_x.py", out)

    def test_RELEASE_EVAL_AC05_unknown_commit_or_no_git_is_stale_with_reason(self) -> None:
        project, _head = self.repo(table(every(*["pass"] * len(LABELS)), "deadbeef0000"))
        code, out = self.check(project)
        self.assertEqual(code, 1)
        self.assertRegex(out, r"(?i)stale.*not in the history")
        project, _head = self.repo(self.good())
        code, out = self.check(project, git_program=str(project.root / "no-such-git"))
        self.assertEqual(code, 1)
        self.assertRegex(out, r"(?i)stale.*git cannot run")

    def test_RELEASE_EVAL_AC05_accepted_with_reason_passes_plain_fail_too(self) -> None:
        accepted = self.good("pass", "FAIL (accepted: flaky model)", "FAIL", "pass", "pass", "pass")
        project, _head = self.repo(accepted)
        code, out = self.check(project)
        self.assertEqual(code, 0, out)
        empty = self.good("pass", "FAIL (accepted: )", "pass", "pass", "pass", "pass")
        project, _head = self.repo(empty)
        self.assertEqual(self.check(project)[0], 1)

    def test_RELEASE_EVAL_DEBUG_AC02_release_check_reads_the_six_column_table(self) -> None:
        fresh = table(
            [
                (LABELS[0], "FAIL (accepted: flaky model)", "4", "3:questions"),
                (LABELS[1], "FAIL", "4", "2:command (a\\|b), runner_error"),
                *[(label, "pass", "4", "-") for label in LABELS[2:]],
            ],
            commit="{c}",
            failed=True,
        )
        project, _head = self.repo(fresh)
        code, out = self.check(project)
        self.assertEqual(code, 0, out)
        regressed = table(
            [(LABELS[0], "FAIL (regression)", "4", "3:questions")],
            commit="{c}",
            failed=True,
        )
        project, _head = self.repo(regressed)
        code, out = self.check(project)
        self.assertEqual(code, 1, out)
        self.assertIn(f"unaccepted regression: {LABELS[0]}", out)

    def test_EVAL_FLAKY_AC02_release_check_passes_a_flaky_row(self) -> None:
        fresh = table(
            [
                (LABELS[0], "flaky", "7", "3:questions"),
                *[(label, "pass", "4", "-") for label in LABELS[1:]],
            ],
            commit="{c}",
            failed=True,
        )
        project, _head = self.repo(fresh)
        code, out = self.check(project)
        self.assertEqual(code, 0, out)

    def test_GO_FIXTURE_AC05_release_check_passes_with_a_skipped_row(self) -> None:
        results = ["pass"] * (len(LABELS) - 1) + ["skipped"]
        project, _head = self.repo(table(every(*results), commit="{c}"))
        code, out = self.check(project)
        self.assertEqual(code, 0, out)


class GoScenarioAC05(unittest.TestCase):
    """GO-FIXTURE-AC05: one live Go scenario in the release eval (no model starts)."""

    def scenario(self) -> dict[str, Any]:
        return tomllib.loads(GO_SCENARIO.read_text(encoding="utf-8"))

    def test_GO_FIXTURE_AC05_scenario_names_fixture_seed_go_and_script(self) -> None:
        data = self.scenario()
        self.assertEqual(data["fixture"], "go-module")
        self.assertEqual(data["setup"]["seeds"], ["go-greet-shout-spec"])
        self.assertEqual(
            data["setup"]["states"], [{"spec": "GREET-SHOUT", "state": "approved", "lane": "quick"}]
        )
        self.assertEqual(data["host"]["requires"], ["go"])
        self.assertEqual(data["user_script"]["say"], ["/specone:spec GREET-SHOUT"])
        seed = REPO / "evals" / "seeds" / "go-greet-shout-spec" / "specs" / "features"
        spec = (seed / "greet-shout" / "spec.md").read_text(encoding="utf-8")
        self.assertIn("id: GREET-SHOUT\n", spec)
        shout_ac = "GREET-SHOUT" + "-AC" + "01"  # built from parts (TEST-HYGIENE-AC03)
        self.assertEqual(re.findall(r"^### (GREET-SHOUT-AC\d+)", spec, re.M), [shout_ac])
        self.assertIn('greet.Shout("ana")', spec)
        self.assertIn('"HELLO ANA!"', spec)

    def test_GO_FIXTURE_AC05_checks_runs_done_test_file_and_go_test(self) -> None:
        checks = self.scenario()["checks"]
        phases = {
            c["phase"]
            for c in checks
            if c["kind"] == "runs" and c["spec"] == "GREET-SHOUT" and c.get("ok") is True
        }
        self.assertEqual(phases, {"red", "green", "verify"})
        self.assertIn({"kind": "state", "spec": "GREET-SHOUT", "state": "done"}, checks)
        commands = [c for c in checks if c["kind"] == "command"]
        self.assertTrue(
            any("GREET[-_]SHOUT[-_]AC01" in c["run"] and "greet/" in c["run"] for c in commands)
        )
        self.assertIn({"kind": "command", "run": "go test ./...", "exit_code": 0}, commands)
        order = [c for c in checks if c["kind"] == "order"]
        self.assertTrue(
            any("red" in c["first"]["match"] and "green" in c["then"]["match"] for c in order)
        )

    def test_GO_FIXTURE_AC05_without_go_the_runner_skips_with_needs_go(self) -> None:
        runner = load(RUNNER_PATH, "agent_runner_go_skip")

        def no_agent(*_args: Any) -> Any:
            raise AssertionError("an agent started without go")

        with mock.patch.object(runner.shutil, "which", lambda _name: None):
            got = runner.run_scenario(GO_SCENARIO, 1, no_agent).to_dict()
        self.assertEqual((got["runs"], got["passed"]), (0, 0))
        self.assertEqual(got["skipped"], ["needs go"])

    def test_GO_FIXTURE_AC05_go_row_is_sixth_and_first_previous_is_dash(self) -> None:
        run = Eval(self)
        older = table([(label, "pass", "4") for label in LABELS[:5]])
        project = Project(self, changelog(older=older))
        code, _out, err = run.main(project)
        self.assertEqual(code, 0, err)
        self.assertEqual(SCENARIOS[-1], "evals/build/13-go-quick-lane.toml")
        got = rows(project.text(), "0.3.0")
        self.assertEqual(list(got)[-1], GO_LABEL)
        self.assertEqual(got[GO_LABEL][1], "pass")
        self.assertEqual(got[GO_LABEL][3:5], ["-", "-"])

    def test_GO_FIXTURE_AC05_skipped_is_neither_pass_nor_regression(self) -> None:
        run = Eval(self)
        project = Project(self, changelog(older=table(every(*["pass"] * len(LABELS)))))
        results = [outcome(True) for _ in SCENARIOS]
        results[-1] = outcome(False, calls=0, runs=0, skipped=["needs go"])
        results[-1]["accepted"] = True  # the runner accepts a skipped scenario
        code, out, err = run.main(project, results)
        self.assertEqual(code, 0, out + err)
        self.assertEqual(rows(project.text(), "0.3.0")[GO_LABEL][1:3], ["skipped", "0"])
        later = Project(self, changelog(older=table([(GO_LABEL, "skipped", "0")])))
        results = [outcome(True) for _ in SCENARIOS]
        results[-1] = outcome(False)
        code, _out, _err = run.main(later, results)
        self.assertEqual(code, 0)
        self.assertEqual(rows(later.text(), "0.3.0")[GO_LABEL][1], "FAIL")


class ReleaseRulesAC06(unittest.TestCase):
    """RELEASE-EVAL-AC06: the release rules name the eval run."""

    def test_RELEASE_EVAL_AC06_rules_name_run_cost_owner_and_acceptance(self) -> None:
        text = CONTRIBUTING.read_text(encoding="utf-8")
        start = text.index("Commits, versions and pull requests")
        end = text.find("\n## ", start)
        section_ = " ".join(text[start : end if end != -1 else None].split())
        bullets = [b for b in section_.split(" - ") if "make release-eval" in b]
        self.assertTrue(bullets)
        rule = " ".join(bullets).lower()
        self.assertLess(
            section_.index("make release VERSION=X.Y.Z"), section_.index("make release-eval")
        )
        self.assertIn("make release-check", rule)
        self.assertLess(rule.index("make release-eval"), rule.index("make release-check"))
        self.assertIn("money", rule)
        self.assertIn("owner", rule)
        self.assertIn("changelog.md", rule)
        self.assertIn("fail (accepted: <reason>)", rule)
        self.assertRegex(rule, r"agent never")
        self.assertNotIn(
            "--accept", SCRIPT.read_text(encoding="utf-8") if SCRIPT.is_file() else "--accept"
        )


if __name__ == "__main__":
    unittest.main()
