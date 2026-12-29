"""Tests for the build-flow fixes of the v0.30.0 release audit (spec: FIX-BATCH-FOUR).

Every test name carries the AC it covers. The code under test is reached
through the CLI (or imported inside the test), so a missing function fails an
assertion, not the load of this file. Some tests guard behavior that already
holds (a regression guard the AC names); each AC also has at least one test
that fails before the fix.
"""

from __future__ import annotations

import contextlib
import json
import re
import time
import unittest
from pathlib import Path
from typing import Any

from tests.flow_support import (
    json_out,
    portable_skill_text,
    read_state,
    spec_rel,
    with_parts,
    write_state,
)
from tests.git_support import commit_all, git
from tests.support import PY, run_cli
from tests.test_branch import SPEC as BRANCH_SPEC
from tests.test_branch import _BranchProject
from tests.test_human_only import (
    MAX_RATIO,
    MAX_SECONDS,
    PORTABLE,
    SKILLS,
    bash,
    denied,
    short_command_seconds,
    silent,
)
from tests.test_map import FillProject, spec_file
from tests.test_metrics import SPEC as METRICS_SPEC
from tests.test_metrics import MetricsCase
from tests.test_spec_pr_sync import REPO_PREFIX, REVIEWER, SPEC, RefusalCase
from tests.test_workflow import AC1, AC2, WorkflowCase, path_to
from tests.test_workflow import SPEC as FLOW_SPEC


def flat(text: str) -> str:
    """Collapses every run of white space to one space (tests check meaning, not layout)."""
    return " ".join(text.split())


# --- FIX-BATCH-FOUR-AC01: the build claim follows the spec's branch ---------


class ClaimCase(WorkflowCase):
    """A git project with DEMO moved to `implementing` on `main` by Alice, and a second worktree."""

    def setUp(self) -> None:
        self.root = self.project()
        write_state(self.root, FLOW_SPEC, state="approved", history=path_to("approved"))
        git(self.root, "init", "-q", "-b", "main")
        commit_all(self.root, "fixture")
        self.other = self.tmp() / "second"
        git(self.root, "worktree", "add", "-q", "-b", "second", str(self.other))
        for target in ("planned", "implementing"):
            code, data = self.cli(self.root, "state", "set", FLOW_SPEC, target, "--by", "Alice")
            self.assertEqual(code, 0, data)
        self.claim_path = self.root / ".git" / "specone" / "claims" / f"{FLOW_SPEC}.json"

    def claim(self) -> dict[str, Any]:
        """Reads the stored claim file."""
        self.assertTrue(self.claim_path.is_file(), "no claim file")
        data: dict[str, Any] = json.loads(self.claim_path.read_text(encoding="utf-8"))
        return data

    def elsewhere(self, folder: Path, *args: str) -> bool:
        """Runs a command and says whether its output warns `build_elsewhere`."""
        code, data = self.cli(folder, *args)
        self.assertIn(code, (0, 1), data)
        return "build_elsewhere" in json.dumps(data)


class ClaimMovesAC01Test(ClaimCase):
    """FIX-BATCH-FOUR-AC01: the claim moves with `specone branch` and ends at done."""

    def test_FIX_BATCH_FOUR_AC01_branch_moves_claim_to_spec_branch(self) -> None:
        # FIX-BATCH-FOUR-AC01: the claim names main; `specone branch` switches the same
        # folder to feat/demo and the claim follows; no build_elsewhere while there.
        self.assertEqual(self.claim()["branch"], "main")
        code, out = self.cli(self.root, "branch", FLOW_SPEC)
        self.assertEqual(code, 0, out)
        spec_branch = out["branch"]
        self.assertEqual(git(self.root, "branch", "--show-current"), spec_branch)
        claim = self.claim()
        self.assertEqual(claim["branch"], spec_branch)
        self.assertEqual(claim["folder"], str(self.root))
        self.assertFalse(self.elsewhere(self.root, "next", FLOW_SPEC))
        self.assertFalse(
            self.elsewhere(
                self.root, "testrun", FLOW_SPEC, "--phase", "green", "--cmd", "git --version"
            )
        )
        # SPEC-CLAIM-AC02 still holds: another branch in the same folder warns.
        git(self.root, "switch", "-q", "main")
        self.assertTrue(self.elsewhere(self.root, "next", FLOW_SPEC))
        self.assertTrue(
            self.elsewhere(
                self.root, "testrun", FLOW_SPEC, "--phase", "green", "--cmd", "git --version"
            )
        )

    def test_FIX_BATCH_FOUR_AC01_cancel_from_other_folder_finishes_claim(self) -> None:
        # FIX-BATCH-FOUR-AC01: a move to cancelled from another worktree finishes the claim,
        # and `specone status` shows no build activity for it.
        code, data = self.cli(self.other, "state", "set", FLOW_SPEC, "cancelled", "--by", "Bob")
        self.assertEqual(code, 0, data)
        self.assertTrue(self.claim().get("finished"), self.claim())
        row = self.cli(self.root, "status")[1]["specs"][0]
        self.assertNotIn("claim", row)
        self.assertNotIn("build_elsewhere", json.dumps(row))

    def test_FIX_BATCH_FOUR_AC01_cancel_from_other_branch_finishes_claim(self) -> None:
        # FIX-BATCH-FOUR-AC01: a move to cancelled from another branch of the same folder
        # finishes the claim too.
        git(self.root, "switch", "-q", "-c", "elsewhere")
        code, data = self.cli(self.root, "state", "set", FLOW_SPEC, "cancelled", "--by", "Bob")
        self.assertEqual(code, 0, data)
        self.assertTrue(self.claim().get("finished"), self.claim())
        row = self.cli(self.root, "status")[1]["specs"][0]
        self.assertNotIn("claim", row)

    def test_FIX_BATCH_FOUR_AC01_done_from_other_folder_finishes_claim(self) -> None:
        # FIX-BATCH-FOUR-AC01 (GUARD-GAPS constraint, review F6): the real `state set DEMO done`
        # move from another worktree, with a fixture that meets the done guard (no
        # --force on the done move), finishes the claim.
        command = f"{PY} -c pass"
        (self.other / ".specone" / "config.toml").write_text(
            f'[[apps]]\nname = "app"\npath = "."\ntest = {json.dumps(command)}\n',
            encoding="utf-8",
        )
        (self.other / "tests").mkdir(exist_ok=True)
        (self.other / "tests" / "test_demo.py").write_text(
            f"# covers: {AC1}, {AC2}\n", encoding="utf-8"
        )
        commit_all(self.other, "app")
        for target in ("planned", "implementing", "reviewing", "verifying"):  # setup only
            code, data = self.cli(
                self.other,
                "state",
                "set",
                FLOW_SPEC,
                target,
                "--by",
                "Bob",
                "--note",
                "setup",
                "--force",
            )
            self.assertEqual(code, 0, data)
        code, data = self.cli(
            self.other, "testrun", FLOW_SPEC, "--phase", "verify", "--cmd", command
        )
        self.assertEqual(code, 0, data)
        review = self.tmp() / "review.json"
        review.write_text("[]", encoding="utf-8")
        for lens in ("spec-compliance", "security"):  # the end review has two lenses
            code, data = self.cli(
                self.other, "findings", "add", FLOW_SPEC, "--lens", lens, "--input", str(review)
            )
            self.assertEqual(code, 0, data)
        code, data = self.cli(
            self.other, "knowledge", "record", FLOW_SPEC, "--nothing-new", "--reason", "x"
        )
        self.assertEqual(code, 0, data)
        code, data = self.cli(self.other, "state", "set", FLOW_SPEC, "done", "--by", "Bob")
        self.assertEqual(code, 0, data)
        self.assertFalse(data["forced"], data)
        self.assertTrue(self.claim().get("finished"), self.claim())
        row = self.cli(self.root, "status")[1]["specs"][0]
        self.assertNotIn("claim", row)
        self.assertNotIn("build_elsewhere", json.dumps(row))

    def test_FIX_BATCH_FOUR_AC01_dry_run_keeps_claim(self) -> None:
        # FIX-BATCH-FOUR-AC01: `specone branch --dry-run` does not change the claim.
        before = self.claim_path.read_bytes()
        code, out = self.cli(self.root, "branch", FLOW_SPEC, "--dry-run")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.claim_path.read_bytes(), before)

    def test_FIX_BATCH_FOUR_AC01_claim_of_other_folder_kept(self) -> None:
        # FIX-BATCH-FOUR-AC01: `specone branch` in another folder leaves the claim as is.
        before = self.claim_path.read_bytes()
        code, out = self.cli(self.other, "branch", FLOW_SPEC)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.claim_path.read_bytes(), before)


class NoClaimAC01Test(WorkflowCase):
    """FIX-BATCH-FOUR-AC01: with no claim, `specone branch` creates none."""

    def test_FIX_BATCH_FOUR_AC01_no_claim_creates_none(self) -> None:
        root = self.project()
        write_state(root, FLOW_SPEC, state="implementing", history=path_to("implementing"))
        git(root, "init", "-q", "-b", "main")
        commit_all(root, "fixture")
        code, out = self.cli(root, "branch", FLOW_SPEC)
        self.assertEqual(code, 0, out)
        self.assertFalse((root / ".git" / "specone" / "claims" / f"{FLOW_SPEC}.json").exists())


# --- FIX-BATCH-FOUR-AC02: metrics add refuses numbers it cannot read back -----

LIMIT = 10**15
LIMIT_TEXT = re.compile(
    r"10\s*\^\s*15|10\s*\*\*\s*15|10¹⁵|1e15|1[,_ ]?000[,_ ]?000[,_ ]?000[,_ ]?000[,_ ]?000"
)


class MetricsLimitAC02Test(MetricsCase):
    """FIX-BATCH-FOUR-AC02: `metrics add` above 10^15 is a usage error."""

    def works_after(self, root: Path) -> None:
        """`metrics record` and `state get` still work."""
        code, payload = self.cli(root, "record", METRICS_SPEC)
        self.assertEqual(code, 0, payload)
        code, payload = json_out(["state", "get", METRICS_SPEC, "--root", str(root)])
        self.assertEqual(code, 0, payload)

    def test_FIX_BATCH_FOUR_AC02_above_limit_exits_2_file_unchanged(self) -> None:
        root = self.project()
        code, payload = self.cli(root, "add", METRICS_SPEC, "--question", "first")
        self.assertEqual(code, 0, payload)
        path = self.metrics_file(root)
        before = path.read_bytes()
        for args in (
            ["--tokens", str(LIMIT + 1)],
            ["--tokens", "5", "--agents", str(LIMIT + 1)],
            ["--tokens", str(10**20)],
        ):
            with self.subTest(args=args):
                path.write_bytes(before)  # each case starts from the same file
                argv = ["metrics", "add", METRICS_SPEC, *args, "--root", str(root)]
                code, out, err = run_cli(argv)
                self.assertEqual(code, 2, out + err)
                self.assertRegex(out + err, LIMIT_TEXT)
                self.assertEqual(path.read_bytes(), before)
        path.write_bytes(before)
        self.works_after(root)

    def test_FIX_BATCH_FOUR_AC02_exactly_limit_is_accepted(self) -> None:
        root = self.project()
        code, payload = self.cli(
            root, "add", METRICS_SPEC, "--tokens", str(LIMIT), "--agents", str(LIMIT)
        )
        self.assertEqual(code, 0, payload)
        entry = self.read(root)["entries"][-1]
        self.assertEqual((entry["value"], entry["agents"]), (LIMIT, LIMIT))
        self.works_after(root)

    def test_FIX_BATCH_FOUR_AC02_question_and_finding_text_masked(self) -> None:
        # FIX-BATCH-FOUR Constraints (with AC02): secret values in the text are masked as
        # state notes are. The token is fake and built from parts.
        root = self.project()
        fake = "ghp" + "_" + "A1" * 18
        for flag in ("--question", "--spec-finding"):
            with self.subTest(flag=flag):
                code, payload = self.cli(root, "add", METRICS_SPEC, flag, f"token {fake}")
                self.assertEqual(code, 0, payload)
                saved = self.metrics_file(root).read_text(encoding="utf-8")
                self.assertNotIn(fake, saved)
                self.assertEqual(self.read(root)["entries"][-1]["value"], "token ***")


# --- FIX-BATCH-FOUR-AC03: map --fill keeps a one-value list field valid -------


class OneValueFillAC03Test(FillProject):
    """FIX-BATCH-FOUR-AC03: `map --fill` turns a one-value field into a valid list."""

    def fill_with(self, old: str, new: str) -> str:
        """Rewrites one front matter line, runs `map --fill DEMO`, returns the spec text."""
        root = self.branch_project()
        self.root = root
        spec = root / spec_file("DEMO")
        text = spec.read_text(encoding="utf-8")
        self.assertIn(old, text)
        spec.write_text(text.replace(old, new, 1), encoding="utf-8")
        code, payload = self.fill(root)
        self.assertEqual(code, 0, payload)
        return spec.read_text(encoding="utf-8")

    def field(self, text: str, key: str) -> str:
        """The front matter line of `key`, white space collapsed."""
        front = text.split("---", 2)[1]
        lines = [line for line in front.splitlines() if line.startswith(f"{key}:")]
        self.assertEqual(len(lines), 1, front)
        return flat(lines[0])

    def assert_valid(self) -> None:
        """`specone validate DEMO` reports no `frontmatter_syntax` error."""
        with contextlib.chdir(self.root):
            _code, out, err = run_cli(["validate", "DEMO", "--json"])
        self.assertNotIn("frontmatter_syntax", out + err)

    def test_FIX_BATCH_FOUR_AC03_one_value_code_becomes_list(self) -> None:
        text = self.fill_with("code: [src/a.py]\n", "code: src/a.py\n")
        self.assertEqual(self.field(text, "code"), "code: [src/a.py, src/b.py]")
        self.assertEqual(self.field(text, "tests"), "tests: [tests/test_b.py]")
        self.assert_valid()

    def test_FIX_BATCH_FOUR_AC03_one_value_tests_becomes_list(self) -> None:
        text = self.fill_with("tests: []\n", "tests: tests/test_a.py\n")
        self.assertEqual(self.field(text, "tests"), "tests: [tests/test_a.py, tests/test_b.py]")
        self.assert_valid()

    def test_FIX_BATCH_FOUR_AC03_quoted_value_keeps_quotes(self) -> None:
        text = self.fill_with("code: [src/a.py]\n", 'code: "src/a.py"\n')
        self.assertEqual(self.field(text, "code"), 'code: ["src/a.py", src/b.py]')
        self.assert_valid()

    def test_FIX_BATCH_FOUR_AC03_comment_stays_after_bracket(self) -> None:
        text = self.fill_with("code: [src/a.py]\n", "code: src/a.py # main file\n")
        self.assertEqual(self.field(text, "code"), "code: [src/a.py, src/b.py] # main file")
        self.assert_valid()

    def test_FIX_BATCH_FOUR_AC03_comment_list_reads_back_as_list(self) -> None:
        # FIX-BATCH-FOUR-AC03 (review F4): the list with a trailing comment is read back
        # as a list, and a second fill keeps the front matter valid.
        from specone.frontmatter import parse_frontmatter

        text = self.fill_with("code: [src/a.py]\n", "code: src/a.py # main file\n")
        self.assertEqual(
            getattr(parse_frontmatter(text), "values", {}).get("code"), ["src/a.py", "src/b.py"]
        )
        code, payload = self.fill(self.root)
        self.assertEqual(code, 0, payload)
        self.assert_valid()

    def test_FIX_BATCH_FOUR_AC03_block_list_gets_item_line(self) -> None:
        # FIX-BATCH-FOUR-AC03: a block list still gets a new `- item` line (unchanged).
        text = self.fill_with("code: [src/a.py]\n", "code:\n  - src/a.py\n")
        self.assertIn("code:\n  - src/a.py\n  - src/b.py\n", text)
        self.assert_valid()


# --- FIX-BATCH-FOUR-AC04: test runs are classified by what really ran ---------

SUMMARIES = {
    "pytest": "=========== 1 failed, 2 passed in 0.12s ===========",
    "unittest": "Ran 3 tests in 0.004s\n\nFAILED (failures=1)",
    "jest": "Tests:       1 failed, 2 passed, 3 total",
    "vitest": " Test Files  1 failed (1)\n      Tests  1 failed (1)",
    "go": "--- FAIL: TestX (0.00s)\nFAIL\texample.com/app\t0.012s",
}
NOT_FOUND = "sh: 1: helper: command not found"


def _no_tail(run: dict[str, Any]) -> dict[str, Any]:
    """The run without its output, so a failure message never repeats a shell phrase."""
    return {key: value for key, value in run.items() if key != "output_tail"}


class RunKindAC04Test(WorkflowCase):
    """FIX-BATCH-FOUR-AC04: no-tests outputs are collection errors; shell phrases need context."""

    def setUp(self) -> None:
        self.root = self.project()
        write_state(self.root, FLOW_SPEC, state="implementing", history=path_to("implementing"))

    def record_run(self, phase: str, output: str, exit_code: int) -> dict[str, Any]:
        """Records a run whose command prints `output` and exits with `exit_code`."""
        script = self.root / "emit.py"
        script.write_text(
            f"import sys\nprint({output!r})\nsys.exit({exit_code})\n", encoding="utf-8"
        )
        code, payload = self.cli(
            self.root, "testrun", FLOW_SPEC, "--phase", phase, "--cmd", f"{PY} emit.py"
        )
        self.assertIn(code, (0, 1), payload)
        self.assertIn("run", payload, payload)
        run: dict[str, Any] = payload["run"]
        self.assertEqual(run["exit_code"], exit_code, run)
        return run

    def test_FIX_BATCH_FOUR_AC04_no_tests_outputs_are_collection_errors(self) -> None:
        for output in (
            "----------------------------------------------------------------------\n"
            "Ran 0 tests in 0.000s\n\nNO TESTS RAN",
            "No tests found, exiting with code 1\nRun with `--passWithNoTests` to exit with code 0",
            "No test files found, exiting with code 1",
        ):
            with self.subTest(output=output):
                run = self.record_run("red", output, 1)
                self.assertTrue(run["collection_error"], _no_tail(run))
                self.assertFalse(run["matched"], _no_tail(run))

    def test_FIX_BATCH_FOUR_AC04_shell_phrase_with_summary_counts_as_red(self) -> None:
        # FIX-BATCH-FOUR-AC04: a failing run whose output has a runner summary line ran
        # its tests, even when a test printed a shell phrase.
        for runner, summary in SUMMARIES.items():
            with self.subTest(runner=runner):
                run = self.record_run("red", f"{NOT_FOUND}\n{summary}", 1)
                self.assertFalse(run["collection_error"], _no_tail(run))
                self.assertTrue(run["matched"], _no_tail(run))

    def test_FIX_BATCH_FOUR_AC04_shell_phrase_with_exit_0_is_green(self) -> None:
        # FIX-BATCH-FOUR-AC04: the shell phrases mark "could not run" only with a non-zero exit.
        run = self.record_run("green", f"{NOT_FOUND}\nall good", 0)
        self.assertTrue(run["matched"], _no_tail(run))

    def test_FIX_BATCH_FOUR_AC04_shell_phrase_without_summary_not_run(self) -> None:
        # FIX-BATCH-FOUR-AC04 (unchanged): a failing run with the phrase and no summary
        # line could not run, so it is not red.
        run = self.record_run("red", NOT_FOUND, 1)
        self.assertFalse(run["matched"], _no_tail(run))

    def test_FIX_BATCH_FOUR_AC04_exit_126_127_always_not_run(self) -> None:
        # FIX-BATCH-FOUR-AC04: exit 126 and 127 are "could not run" even with a summary line.
        for exit_code in (126, 127):
            with self.subTest(exit_code=exit_code):
                run = self.record_run("red", SUMMARIES["unittest"], exit_code)
                self.assertFalse(run["matched"], _no_tail(run))

    def test_FIX_BATCH_FOUR_AC04_classifier_rules(self) -> None:
        # FIX-BATCH-FOUR-AC04: the classifier itself, including exit 9009 (Windows cmd),
        # which a POSIX process cannot return.
        try:
            from specone.workflow import collection_error, not_started
        except ImportError:
            self.fail("specone.workflow classifiers are missing")
        for exit_code in (126, 127, 9009):
            self.assertTrue(not_started(exit_code, SUMMARIES["pytest"]), exit_code)
        self.assertFalse(not_started(0, NOT_FOUND))
        for runner, summary in SUMMARIES.items():
            with self.subTest(runner=runner):
                self.assertFalse(not_started(1, f"{NOT_FOUND}\n{summary}"))
        self.assertTrue(not_started(1, NOT_FOUND))
        for output in ("NO TESTS RAN", "No tests found", "No test files found"):
            with self.subTest(output=output):
                self.assertTrue(collection_error("npm test", 1, output))

    def test_FIX_BATCH_FOUR_AC04_summary_lines_with_crlf(self) -> None:
        # FIX-BATCH-FOUR-AC04 (reopened, Windows CI): output with CRLF line ends
        # still has a runner summary line, so the run did start.
        from specone.workflow import not_started

        for runner, summary in SUMMARIES.items():
            with self.subTest(runner=runner):
                output = f"{NOT_FOUND}\n{summary}\n".replace("\n", "\r\n")
                self.assertFalse(not_started(1, output))


# --- FIX-BATCH-FOUR-AC05: approve --pr works below the git root ---------------


class SubFolderAC05Test(RefusalCase):
    """FIX-BATCH-FOUR-AC05: the project is the folder `project/` inside a git repository."""

    def setUp(self) -> None:
        super().setUp()
        self.prefix = self.root.name + "/"
        git(self.root.parent, "init", "-q", "-b", "main")
        self.route_head_spec(self.prefix + spec_rel(SPEC))

    def route_head_spec(self, path: str) -> None:
        """Routes the head commit's `spec.md` at its path from the git root."""
        import base64

        from tests.flow_support import spec_md
        from tests.test_spec_pr_sync import HEAD_SHA

        text = spec_md(SPEC)
        self.gh.route(
            f"api {REPO_PREFIX}contents/{path}?ref={HEAD_SHA}",
            {
                "type": "file",
                "encoding": "base64",
                "path": path,
                "content": base64.encodebytes(text.encode("utf-8")).decode("ascii"),
            },
        )

    def test_FIX_BATCH_FOUR_AC05_pr_changing_sub_spec_is_approved(self) -> None:
        self.set_files([self.prefix + spec_rel(SPEC)])
        self.assert_imported(REVIEWER, 101)
        calls = [" ".join(call) for call in self.gh.calls()]
        self.assertTrue(any(f"contents/{self.prefix}{spec_rel(SPEC)}" in c for c in calls), calls)

    def test_FIX_BATCH_FOUR_AC05_root_or_other_folder_refused(self) -> None:
        for files in ([spec_rel(SPEC)], [f"other/{spec_rel(SPEC)}"]):
            with self.subTest(files=files):
                self.reset_state()
                self.set_files(files)
                self.assert_refused("pr_not_for_spec")


# --- FIX-BATCH-FOUR-AC06: branch never resets a spec's branch mid-build -------

MID_BUILD: list[dict[str, Any]] = [
    {"from": None, "to": "draft", "by": "a", "at": "1", "note": ""},
    {"from": "approved", "to": "planned", "by": "a", "at": "2", "note": ""},
]
SPEC_BRANCH = f"feat/{BRANCH_SPEC.lower()}"


class MidBuildAC06Test(_BranchProject):
    """FIX-BATCH-FOUR-AC06: an unmerged spec branch mid-build is switched to, never recreated."""

    def built(self) -> tuple[Path, str, str]:
        """A project whose spec branch has one commit main lacks.

        Returns:
            The root (on the spec branch), the stored branch_base and the branch tip.
        """
        root = self.project(MID_BUILD)
        code, out = self.branch(root)
        self.assertEqual((code, out.get("action")), (0, "create"), out)
        (root / "src.py").write_text("x = 1\n", encoding="utf-8")
        commit_all(root, "work")
        base = read_state(root, BRANCH_SPEC)["branch_base"]
        return root, base, git(root, "rev-parse", SPEC_BRANCH)

    def assert_switched(self, root: Path, base: str, tip: str) -> None:
        code, out = self.branch(root)
        self.assertEqual(code, 0, out)
        self.assertEqual(out["action"], "switch", out)
        self.assertEqual(self.current(root), SPEC_BRANCH)
        self.assertEqual(git(root, "rev-parse", SPEC_BRANCH), tip)
        self.assertEqual(read_state(root, BRANCH_SPEC)["branch_base"], base)

    def test_FIX_BATCH_FOUR_AC06_detached_head_switches(self) -> None:
        root, base, tip = self.built()
        git(root, "checkout", "-q", "--detach")
        code, dry = self.branch(root, "--dry-run")
        self.assertEqual((code, dry["action"]), (0, "switch"), dry)
        self.assertEqual(git(root, "rev-parse", "HEAD"), tip)
        self.assert_switched(root, base, tip)

    def test_FIX_BATCH_FOUR_AC06_other_branch_after_tip_switches(self) -> None:
        root, base, tip = self.built()
        git(root, "switch", "-q", "-c", "side")
        (root / "side.py").write_text("y = 1\n", encoding="utf-8")
        commit_all(root, "side")
        code, dry = self.branch(root, "--dry-run")
        self.assertEqual((code, dry["action"]), (0, "switch"), dry)
        self.assert_switched(root, base, tip)

    def test_SECRETS_HARDEN_TWO_AC05_branch_names_the_turned_off_filter(self) -> None:
        root, _base, tip = self.built()
        git(root, "switch", "-q", "main")
        git(root, "config", "filter.own.smudge", "cat")
        code, out = self.branch(root)
        self.assertEqual(code, 1, out)
        self.assertIn("own git config sets or changes a filter command", out["error"])
        self.assertIn(f"run `git switch {SPEC_BRANCH}` yourself", out["error"])
        self.assertEqual(self.current(root), "main")
        self.assertFalse((root / "src.py").exists())
        self.assertEqual(git(root, "rev-parse", SPEC_BRANCH), tip)

    def test_FIX_BATCH_FOUR_AC06_merged_branch_is_recreated(self) -> None:
        # FIX-BATCH-FOUR-AC06: once merged into main, the branch is recreated from the
        # current commit and branch_base is recorded (CLI-WORKFLOW-AC09).
        root, _base, _tip = self.built()
        git(root, "switch", "-q", "main")
        git(root, "merge", "-q", "--ff-only", SPEC_BRANCH)
        (root / "later.py").write_text("z = 1\n", encoding="utf-8")
        head = commit_all(root, "later")
        code, out = self.branch(root)
        self.assertEqual(code, 0, out)
        self.assertEqual(out["action"], "reset", out)
        self.assertEqual(git(root, "rev-parse", SPEC_BRANCH), head)
        self.assertEqual(read_state(root, BRANCH_SPEC)["branch_base"], head)


# --- FIX-BATCH-FOUR-AC07: the --force guard checks only the specone command ---

FORCE_ALLOWED = [
    "git -C ../specone push --force",
    "rm -rf build/specone --force",
]
FORCE_REFUSED = [
    "specone state set A done --force",
    "env X=1 specone state set A done --force",
    "uv run specone state set A done --force",
    ".specone/bin/specone state set A done --force",
    "X=1 Y=2 specone state set A done --force",
    "env -u HOME specone state set A done --force",
    "command specone state set A done --force",
    "exec specone state set A done --force",
    "sudo -u bob specone state set A done --force",
    "nohup specone state set A done --force",
    "time specone state set A done --force",
    "timeout 10 specone state set A done --force",
    "timeout -s KILL 10 specone state set A done --force",
    "nice -n 5 specone state set A done --force",
    "xargs specone state set A done --force",
    "xargs -n 1 specone state set A done --force",
    "uvx specone state set A done --force",
    "pipx run specone state set A done --force",
    "poetry run specone state set A done --force",
    "python -m specone state set A done --force",
    "python3 -m specone state set A done --force",
    "cd x && specone state set A done --force=1",
    "/home/u/.claude/plugins/specone/0.30.0/cli/bin/specone state set A done --force",
]


class ForceGuardAC07Test(unittest.TestCase):
    """FIX-BATCH-FOUR-AC07: `--force` is refused only for the specone command."""

    def test_FIX_BATCH_FOUR_AC07_force_of_other_commands_allowed(self) -> None:
        for command in FORCE_ALLOWED:
            with self.subTest(command=command):
                self.assertTrue(silent(bash(command)), command)

    def test_FIX_BATCH_FOUR_AC07_force_of_specone_refused(self) -> None:
        for command in FORCE_REFUSED:
            with self.subTest(command=command):
                refused, reason = denied(bash(command))
                self.assertTrue(refused, command)
                self.assertIn("`--force`", reason)

    def test_FIX_BATCH_FOUR_AC07_python_joined_m_flag_refused(self) -> None:
        # FIX-BATCH-FOUR-AC07 (review F1): `-m` joined with other short flags is still
        # `python -m specone`.
        for command in (
            "python3 -Im specone state set A done --force",
            "python3 -Imspecone state set A done --force",
            "python -E -sm specone state set A done --force",
            "python3 -X utf8 -Im specone state set A done --force",
        ):
            with self.subTest(command=command):
                self.assertTrue(denied(bash(command))[0], command)
        for command in ("python3 -Im other --force", "python3 -c 'print(1)' specone --force"):
            with self.subTest(command=command):
                self.assertFalse(denied(bash(command))[0], command)

    def test_FIX_BATCH_FOUR_AC07_unsplittable_command_checked_raw(self) -> None:
        # FIX-BATCH-FOUR-AC07: a command with a broken quote is checked on its raw text.
        for command in (
            "specone state set A done --force --note 'x",
            "specone state set A done --note 'x --force",
        ):
            with self.subTest(command=command):
                self.assertTrue(denied(bash(command))[0], command)

    def test_FIX_BATCH_FOUR_AC07_approve_and_findings_match_unchanged(self) -> None:
        # FIX-BATCH-FOUR-AC07: the wider match for approve, findings waive and findings
        # accept is unchanged.
        for command in (
            "specone approve A --by me",
            "cd x && specone approve A --by me",
            "env -u specone specone approve A --by me",
            "echo ok | specone findings waive A F1 --by me --reason -",
            "python3 -X utf8 -m specone findings accept A F1 --by me",
            "uv run specone approve A --by me",
        ):
            with self.subTest(command=command):
                self.assertTrue(denied(bash(command))[0], command)

    def test_FIX_BATCH_FOUR_AC07_long_command_checked_fast(self) -> None:
        # FIX-BATCH-FOUR-AC07: many wrapper and specone words are decided in linear time,
        # and a forced specone command after them is still refused.
        short = short_command_seconds()
        for command in (
            "echo " + "specone " * 6000 + "; specone state set A done --force",
            "env " * 6000 + "specone state set A done --force",
            "git -C " + "../specone " * 5000 + "push --force; specone state set A done --force",
        ):
            with self.subTest(size=len(command)):
                self.assertLess(len(command), 64_000)
                started = time.perf_counter()
                refused = denied(bash(command))[0]
                elapsed = time.perf_counter() - started
                self.assertLess(elapsed, MAX_SECONDS)
                self.assertLessEqual(elapsed, MAX_RATIO * short, f"short: {short:.3f} s")
                self.assertTrue(refused)


# --- FIX-BATCH-FOUR-AC08: skill texts match the CLI ---------------------------


def done_texts() -> dict[str, str]:
    """The done skill and its portable copy, with their parts, white space collapsed."""
    return {
        "plugin": flat(with_parts(SKILLS / "done" / "SKILL.md")),
        "portable": flat(with_parts(PORTABLE / "specone-done" / "SKILL.md")),
        "rendered": flat(portable_skill_text("done")),
    }


def verify_texts() -> dict[str, str]:
    """The verify skill and its portable copy, with their parts, white space collapsed."""
    return {
        "plugin": flat(with_parts(SKILLS / "verify" / "SKILL.md")),
        "portable": flat(with_parts(PORTABLE / "specone-verify" / "SKILL.md")),
    }


class SkillTextAC08Test(WorkflowCase):
    """FIX-BATCH-FOUR-AC08: the done and verify skills and the `[models]` comment."""

    def test_FIX_BATCH_FOUR_AC08_done_dry_run_before_move_to_done(self) -> None:
        for name, text in done_texts().items():
            with self.subTest(copy=name):
                dry = text.find("specone branch <ID> --dry-run --json")
                move = text.find("specone state set <ID> done")
                self.assertNotEqual(move, -1, "no move to done")
                self.assertNotEqual(dry, -1, "no `specone branch <ID> --dry-run --json`")
                self.assertLess(dry, move)

    def test_FIX_BATCH_FOUR_AC08_done_commit_compares_with_dry_run_branch(self) -> None:
        for name, text in done_texts().items():
            with self.subTest(copy=name):
                start = text.find("**Commit.**")
                self.assertNotEqual(start, -1, "no commit step")
                commit = text[start : start + 800]
                self.assertIn("git branch --show-current", commit)
                # The commit step reads the branch the dry run named; it never runs
                # `specone branch` without `--dry-run`, which would switch.
                for found in re.finditer(r"specone branch <ID>[^`]*", commit):
                    self.assertIn("--dry-run", found.group(0), commit)

    def test_FIX_BATCH_FOUR_AC08_verify_names_spec_acs(self) -> None:
        for name, text in verify_texts().items():
            with self.subTest(copy=name):
                self.assertRegex(text, r"`spec\.acs`[^.]{0,80}specone context <ID> --json")

    def test_FIX_BATCH_FOUR_AC08_models_comment(self) -> None:
        tmp = self.tmp()
        code, out, err = run_cli(["--root", str(tmp), "init", "--json"])
        self.assertEqual(code, 0, out + err)
        config = (tmp / ".specone" / "config.toml").read_text(encoding="utf-8")
        section = config.split("[models]", 1)[1].split("\n[", 1)[0]
        comment = flat(
            " ".join(
                line.lstrip("#").strip()
                for line in section.splitlines()
                if line.strip().startswith("#")
            )
        )
        light = re.search(r"`?light`?(.*?)(?:\.\s|\.$|$)", comment)
        self.assertIsNotNone(light, comment)
        assert light is not None
        self.assertRegex(light.group(1), r"knowledge", comment)
        self.assertRegex(light.group(1), r"\bdone\b", comment)
        self.assertRegex(light.group(1), r"\binit\b", comment)
        default = re.search(r"`?default`?(.*?)(?:\.\s|\.$|$)", comment)
        self.assertIsNotNone(default, comment)
        assert default is not None
        self.assertRegex(
            default.group(1), r"(?i)not (?:yet )?read|no step reads|not used|unused", comment
        )
        self.assertRegex(comment, r"(?i)main model")
