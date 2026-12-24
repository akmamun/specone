"""CI-WINDOWS-PR: a pull request runs both Windows shards for real.

Reads `.github/workflows/ci.yml` and `CONTRIBUTING.md` as text (no YAML
library), like the other CI tests. The `runs-on` expression, the step
conditions and the test command are evaluated per matrix entry and event with
the small expression model of test_ci_docs_fast.py (through the helpers of
test_ci_queue_linux.py and test_ci_speed.py), so the tests check behavior, not
the exact text. Comments and docs are compared with whitespace, line breaks,
backticks and case normalized.
"""

from __future__ import annotations

import re
import unittest

from tests.test_ci_cache import sub_block
from tests.test_ci_docs_fast import evaluate
from tests.test_ci_fast import ci_text, on_block, run_lines, suite_step
from tests.test_ci_hygiene import job_keys, step_if
from tests.test_ci_queue_linux import (
    CONTRIBUTING,
    EVENTS,
    MACOS,
    WINDOWS,
    after_checkout,
    contributing_item,
    norm,
    os_block,
    runner,
    steps_run,
)
from tests.test_ci_speed import OS_ENTRIES, comments, context, field, render
from tests.test_ci_tool_check import job_block, steps

# What a pull request skips (CI-WINDOWS-PR-AC02).
SKIPPED = ("macos", "fixture matrix", "tool check", "benchmark")
# What a pull request runs (CI-WINDOWS-PR-AC02).
RUNS = ("lint", "types", "linux tests")


def clauses(text: str) -> list[str]:
    """The sentences and `;` parts of a normalized text."""
    return [part.strip() for part in re.split(r"[.;]\s", text) if part.strip()]


def expected(entry: dict[str, str], event: str) -> tuple[str, bool]:
    """CI-WINDOWS-PR-AC01: the runner and step result of one entry and event."""
    if entry["os"] == "macos-latest" and event in ("pull_request", "merge_group"):
        return "ubuntu-latest", False
    return entry["os"], True


class PullRequestRunsWindowsTest(unittest.TestCase):
    """CI-WINDOWS-PR-AC01: a pull request runs both Windows shards."""

    def test_CI_WINDOWS_PR_AC01_windows_entries_on_windows_every_step_runs(self) -> None:
        for entry in WINDOWS:
            with self.subTest(entry=entry):
                self.assertEqual(
                    runner(entry, "pull_request"),
                    "windows-latest",
                    "a pull request does not run Windows on windows-latest",
                )
                self.assertTrue(
                    all(steps_run(entry, "pull_request")),
                    "a Windows step is skipped on a pull request",
                )

    def test_CI_WINDOWS_PR_AC01_windows_test_command_per_shard(self) -> None:
        # CI-SPEED-AC03: --jobs 8 --shard K/2, and the step runs on a pull request.
        step = suite_step(os_block())
        self.assertTrue(step, "os-tests has no test step")
        cond = step_if(step)
        command = " ".join(run_lines(step))
        for entry in WINDOWS:
            with self.subTest(entry=entry):
                ctx = context("pull_request", entry)
                self.assertTrue(
                    cond is None or evaluate(cond, ctx),
                    "the Windows test step is skipped on a pull request",
                )
                self.assertEqual(
                    render(command, ctx),
                    f"python scripts/par_tests.py --jobs 8 --shard {entry['shard']}/2"
                    " plugin/cli review",
                )

    def test_CI_WINDOWS_PR_AC01_macos_on_ubuntu_steps_skipped(self) -> None:
        self.assertEqual(runner(MACOS, "pull_request"), "ubuntu-latest", "macOS runner on a PR")
        self.assertFalse(
            any(steps_run(MACOS, "pull_request")), "a macOS step runs on a pull request"
        )

    def test_CI_WINDOWS_PR_AC01_steps_run_exactly_when_runner_is_matrix_os(self) -> None:
        count = len(after_checkout())
        for entry in OS_ENTRIES:
            for event in EVENTS:
                with self.subTest(entry=entry, event=event):
                    on_matrix_os = runner(entry, event) == entry["os"]
                    self.assertEqual(steps_run(entry, event), [on_matrix_os] * count)

    def test_CI_WINDOWS_PR_AC01_one_shared_if_after_checkout(self) -> None:
        self.assertIsNone(step_if(steps(os_block())[0]), "checkout must always run")
        conditions = {" ".join((step_if(step) or "").split()) for step in after_checkout()}
        self.assertNotIn("", conditions, "a step after checkout has no if:")
        self.assertEqual(len(conditions), 1, f"steps carry different conditions: {conditions}")

    def test_CI_WINDOWS_PR_AC01_every_pull_request_reports_all_checks(self) -> None:
        # pull_request: branches [main], no path filter; os-tests: no needs, no job if:.
        pull = [
            line.strip()
            for line in sub_block(on_block(ci_text()), "pull_request")
            if line.strip() and not line.strip().startswith("#")
        ]
        keys = [line.split(":", 1)[0] for line in pull if not line.startswith("-")]
        self.assertEqual(keys, ["branches"], "pull_request may only filter on branches")
        branches = re.findall(r"[\w./*-]+", " ".join(pull).split(":", 1)[1])
        self.assertEqual(branches, ["main"], "pull_request must run for main")
        job = job_keys(os_block())
        for key in ("needs:", "if:"):
            self.assertFalse(any(k.startswith(key) for k in job), f"os-tests got a job {key}")

    def test_CI_WINDOWS_PR_AC01_mass_on_ubuntu_skipped_on_pull_request(self) -> None:
        block = job_block(ci_text(), "mass")
        self.assertTrue(block, "ci.yml has no mass job")
        ctx = context("pull_request")
        self.assertEqual(render(field(block, "runs-on"), ctx), "ubuntu-latest")
        items = steps(block)
        self.assertTrue(items[0][0].startswith("uses: actions/checkout@"), "mass checkout first")
        conditions = [step_if(step) for step in items[1:]]
        self.assertTrue(conditions and all(conditions), "a mass step after checkout has no if:")
        self.assertFalse(
            any(evaluate(str(cond), ctx) for cond in conditions),
            "a mass step runs on a pull request",
        )

    def test_CI_WINDOWS_PR_AC01_other_events_as_ci_queue_linux(self) -> None:
        # CI-QUEUE-LINUX-AC02: macOS on Linux, steps skipped, on merge_group only;
        # every other event runs every entry on matrix.os with every step (fail closed).
        count = len(after_checkout())
        for entry in OS_ENTRIES:
            for event in ("merge_group", "push", "workflow_dispatch", "schedule"):
                with self.subTest(entry=entry, event=event):
                    want_runner, want_run = expected(entry, event)
                    self.assertEqual(runner(entry, event), want_runner)
                    self.assertEqual(steps_run(entry, event), [want_run] * count)


class DocsSayWindowsTest(unittest.TestCase):
    """CI-WINDOWS-PR-AC02: the docs say a pull request runs Windows."""

    def assert_says_windows_on_pull_request(self, text: str, where: str) -> None:
        self.assertIn("ci-windows-pr", text, f"{where} does not name CI-WINDOWS-PR")
        self.assertTrue(
            any(
                "pull request" in part and "windows" in part and "2 shards" in part
                for part in clauses(text)
            ),
            f"{where} does not say a pull request runs Windows (2 shards)",
        )
        for word in RUNS:
            self.assertIn(word, text, f"{where} does not say a pull request runs {word}")
        self.assertIn("skip", text, f"{where} does not say what a pull request skips")
        for word in SKIPPED:
            self.assertIn(word, text, f"{where} does not name {word}")

    def test_CI_WINDOWS_PR_AC02_os_tests_comment(self) -> None:
        text = norm(comments(os_block()))
        self.assert_says_windows_on_pull_request(text, "the os-tests comment")

    def test_CI_WINDOWS_PR_AC02_contributing_item(self) -> None:
        self.assert_says_windows_on_pull_request(contributing_item(), "CONTRIBUTING item")

    def test_CI_WINDOWS_PR_AC02_manual_run_note_says_macos(self) -> None:
        text = norm(CONTRIBUTING.read_text(encoding="utf-8"))
        notes = [
            part
            for part in re.split(r"\s-\s", text)
            if "gh workflow run ci --ref" in part and "release pull request" in part
        ]
        self.assertEqual(len(notes), 1, "no single manual-run batch note in CONTRIBUTING.md")
        note = notes[0]
        self.assertIn("guard-windows-ac03", note, "the note no longer names GUARD-WINDOWS-AC03")
        self.assertRegex(note, r"macos[^.]*which a pull request skips", "note must say macOS")
        self.assertNotRegex(
            note,
            r"windows[^.]*which a pull request skips",
            "the note still says a pull request skips Windows",
        )


if __name__ == "__main__":
    unittest.main()
