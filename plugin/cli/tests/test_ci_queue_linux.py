"""CI-QUEUE-LINUX: the merge queue runs the macOS check on Linux; real macOS runs on main.

Reads `.github/workflows/ci.yml` and `CONTRIBUTING.md` as text (no YAML
library), like the other CI tests. The `runs-on` expression and the step
conditions are evaluated with the small expression model of
test_ci_docs_fast.py, so the tests check which runner and steps each entry
gets per event, not only the text. Comments and docs are compared with their
whitespace, line breaks and backticks normalized.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

from tests.test_ci_cache import matrix_entries, sub_block
from tests.test_ci_docs_fast import evaluate
from tests.test_ci_fast import ci_text, on_block, on_events, top_block
from tests.test_ci_hygiene import job_keys, step_if
from tests.test_ci_queue_macos import os_tests
from tests.test_ci_speed import OS_ENTRIES, REQUIRED, comments, context, field, render
from tests.test_ci_tool_check import steps

REPO = Path(__file__).resolve().parents[3]
CONTRIBUTING = REPO / "CONTRIBUTING.md"
MACOS = OS_ENTRIES[0]
WINDOWS = OS_ENTRIES[1:]
ENTRIES = OS_ENTRIES
EVENTS = ("pull_request", "merge_group", "push", "workflow_dispatch", "schedule")
# CI-SPEED-AC04: the workflow-level concurrency this spec keeps unchanged.
GROUP = (
    "${{ github.workflow }}-${{ github.event_name == 'pull_request' && "
    "github.event.pull_request.number || github.run_id }}"
)
CANCEL = "${{ github.event_name == 'pull_request' }}"


def norm(text: str) -> str:
    """Lower-cased text with backticks dropped and whitespace collapsed."""
    return " ".join(text.replace("`", "").split()).lower()


def os_block() -> list[str]:
    block = os_tests()
    if not block:
        raise AssertionError("no os-tests job in ci.yml")
    return block


def runner(entry: dict[str, str], event: str) -> str | bool:
    return render(field(os_block(), "runs-on"), context(event, entry))


def after_checkout() -> list[list[str]]:
    items = steps(os_block())
    if not items or not items[0][0].startswith("uses: actions/checkout@"):
        raise AssertionError("os-tests does not start with checkout")
    if len(items) < 2:
        raise AssertionError("os-tests has no steps after checkout")
    return items[1:]


def steps_run(entry: dict[str, str], event: str) -> list[bool]:
    ctx = context(event, entry)
    conditions = [step_if(step) for step in after_checkout()]
    if not all(conditions):
        raise AssertionError("a step after checkout has no if:")
    return [bool(evaluate(str(condition), ctx)) for condition in conditions]


def all_comments() -> str:
    """Every comment line of ci.yml, joined and normalized."""
    lines = [line for line in ci_text().splitlines() if line.strip().startswith("#")]
    return norm(" ".join(line.strip().lstrip("#") for line in lines))


def contributing_item() -> str:
    """The "Where CI runs each check" bullet of CONTRIBUTING.md, normalized."""
    found = re.search(
        r"^- Where CI runs each check.*?(?=^\S|^\s*$)",
        CONTRIBUTING.read_text(encoding="utf-8"),
        re.MULTILINE | re.DOTALL,
    )
    if not found:
        raise AssertionError('no "Where CI runs each check" item in CONTRIBUTING.md')
    return norm(found.group(0))


class TriggersTest(unittest.TestCase):
    """CI-QUEUE-LINUX-AC01: CI runs on a push to main."""

    def test_CI_QUEUE_LINUX_AC01_triggers_are_exactly_the_four(self) -> None:
        text = ci_text()
        self.assertEqual(
            sorted(on_events(text)),
            ["merge_group", "pull_request", "push", "workflow_dispatch"],
            "ci.yml triggers are not pull_request, merge_group, push and workflow_dispatch",
        )
        self.assertRegex("\n".join(on_block(text)), r"pull_request:\s*\n\s+branches:\s*\[main\]")

    def test_CI_QUEUE_LINUX_AC01_push_has_only_branches_main(self) -> None:
        push = [
            line.strip()
            for line in sub_block(on_block(ci_text()), "push")
            if line.strip() and not line.strip().startswith("#")
        ]
        self.assertTrue(push, "the push trigger has no branches filter")
        keys = [line.split(":", 1)[0] for line in push if not line.startswith("-")]
        self.assertEqual(keys, ["branches"], "push may only filter on branches (no tags or paths)")
        branches = re.findall(r"[\w./*-]+", " ".join(push).split(":", 1)[1])
        self.assertEqual(branches, ["main"], "push must run only for main")

    def test_CI_QUEUE_LINUX_AC01_concurrency_unchanged_push_never_cancelled(self) -> None:
        block = top_block(ci_text(), "concurrency")
        values = {
            line.strip().split(":", 1)[0]: " ".join(line.strip().split(":", 1)[1].split())
            for line in block
            if line.strip() and not line.strip().startswith("#")
        }
        self.assertEqual(values, {"group": GROUP, "cancel-in-progress": CANCEL})
        one = render(values["group"], context("push", run_id="111"))
        two = render(values["group"], context("push", run_id="222"))
        self.assertNotEqual(one, two, "push runs share a concurrency group")
        self.assertTrue(str(one).endswith("111"), one)
        self.assertEqual(render(values["cancel-in-progress"], context("push")), "false")


class RunnerTest(unittest.TestCase):
    """CI-QUEUE-LINUX-AC02: the macOS entry runs on Linux in the merge queue only."""

    def test_CI_QUEUE_LINUX_AC02_macos_on_ubuntu_in_merge_queue_steps_skipped(self) -> None:
        self.assertEqual(runner(MACOS, "merge_group"), "ubuntu-latest", "macOS waits for a runner")
        self.assertFalse(any(steps_run(MACOS, "merge_group")), "macOS steps run in the merge queue")

    def test_CI_QUEUE_LINUX_AC02_macos_on_macos_for_other_events(self) -> None:
        for event in ("push", "workflow_dispatch", "schedule"):
            with self.subTest(event=event):
                self.assertEqual(runner(MACOS, event), "macos-latest")
                self.assertTrue(all(steps_run(MACOS, event)), "a macOS step is skipped")

    def test_CI_QUEUE_LINUX_AC02_windows_on_windows_with_every_step(self) -> None:
        for entry in WINDOWS:
            for event in ("merge_group", "push", "workflow_dispatch"):
                with self.subTest(entry=entry, event=event):
                    self.assertEqual(runner(entry, event), "windows-latest")
                    self.assertTrue(all(steps_run(entry, event)), "a Windows step is skipped")

    def test_CI_QUEUE_LINUX_AC02_steps_run_iff_runner_is_matrix_os(self) -> None:
        # CI-WINDOWS-PR-AC01: also covers the pull request (EVENTS has it).
        for entry in ENTRIES:
            for event in EVENTS:
                with self.subTest(entry=entry, event=event):
                    expected = runner(entry, event) == entry["os"]
                    self.assertEqual(steps_run(entry, event), [expected] * len(after_checkout()))

    def test_CI_QUEUE_LINUX_AC02_one_shared_if_after_checkout(self) -> None:
        # CI-WINDOWS-PR-AC01
        self.assertIsNone(step_if(steps(os_block())[0]), "checkout must always run")
        conditions = {" ".join((step_if(step) or "").split()) for step in after_checkout()}
        self.assertEqual(len(conditions), 1, f"steps carry different conditions: {conditions}")
        self.assertNotIn("", conditions, "a step after checkout has no if:")

    def test_CI_QUEUE_LINUX_AC02_matrix_and_job_keys_kept(self) -> None:
        block = os_block()
        self.assertEqual(matrix_entries(block), ENTRIES)
        self.assertNotIn("exclude:", "\n".join(block), "the matrix drops a job")
        keys = job_keys(block)
        self.assertIn("timeout-minutes: 30", keys)
        for key in ("name:", "needs:", "if:"):
            self.assertFalse(any(k.startswith(key) for k in keys), f"os-tests got a job {key}")


class DocsTest(unittest.TestCase):
    """CI-QUEUE-LINUX-AC03: the docs say where macOS runs."""

    def sources(self) -> dict[str, str]:
        return {"os-tests": norm(comments(os_block())), "CONTRIBUTING.md": contributing_item()}

    def test_CI_QUEUE_LINUX_AC03_say_linux_in_queue_macos_on_main(self) -> None:
        for name, body in self.sources().items():
            with self.subTest(source=name):
                self.assertIn("os-tests (macos-latest)", body)
                self.assertRegex(body, r"merge queue[^.]*linux runner", "Linux runner not named")
                self.assertIn("skipped", body)
                self.assertRegex(body, r"never waits? for a macos runner")
                self.assertRegex(body, r"every push to main")
                self.assertIn("manual run", body)
                self.assertIn("ci-queue-linux", body)

    def test_CI_QUEUE_LINUX_AC03_say_the_residual_risk(self) -> None:
        for name, body in self.sources().items():
            with self.subTest(source=name):
                self.assertRegex(
                    body,
                    r"macos-only (failure|bug)[^.]*first seen on main[^.]*after the merge",
                    "the residual risk is not stated",
                )

    def test_CI_QUEUE_LINUX_AC03_no_comment_says_queue_runs_macos(self) -> None:
        text = all_comments()
        for sentence in re.split(r"[.;]", text):
            with self.subTest(sentence=sentence.strip()[:80]):
                if "merge queue" not in sentence or "linux" in sentence:
                    continue
                self.assertNotRegex(sentence, r"\bruns? macos\b", "says the queue runs macOS")
                self.assertNotRegex(sentence, r"wait for a (free )?macos runner")
        self.assertNotIn("as in the merge queue", text, "manual-run comment still compares")

    def test_CI_QUEUE_LINUX_AC03_release_waits_for_macos_on_main(self) -> None:
        body = norm(CONTRIBUTING.read_text(encoding="utf-8"))
        found = [
            s
            for s in re.split(r"(?<=[.;])\s", body)
            if "wait" in s and "push run" in s and "os-tests (macos-latest)" in s and "tag" in s
        ]
        self.assertTrue(found, "the release steps do not say to wait for macOS on main")
        self.assertRegex(found[0], r"on main")

    def test_CI_QUEUE_LINUX_AC03_same_six_required_checks(self) -> None:
        body = contributing_item()
        for name in sorted(REQUIRED):
            with self.subTest(check=name):
                self.assertIn(name, body)


if __name__ == "__main__":
    unittest.main()
