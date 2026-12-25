"""REVIEW-SMOKE-MAC: the review smoke job runs on Linux only.

Reads `.github/workflows/ci.yml` and `review/README.md` as text (no YAML
library), like the other CI tests. Comments and docs are compared with
whitespace, line breaks, backticks and quotes normalized.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

from tests.test_ci_fast import ci_text
from tests.test_ci_hygiene import job_keys
from tests.test_ci_queue_linux import norm as queue_norm
from tests.test_ci_speed import field
from tests.test_ci_tool_check import job_block, steps

REPO = Path(__file__).resolve().parents[3]
README = REPO / "review" / "README.md"
JOB = "review-smoke"
IF = "${{ vars.SPECONE_REVIEW_SMOKE == 'true' && github.event_name == 'pull_request' }}"
BANNED = ("linux and macos", "both oses", "both matrix systems")


def norm(text: str) -> str:
    """CI-QUEUE-LINUX `norm` (backticks, case, whitespace) with quotes dropped too."""
    return queue_norm(re.sub(r"[\"']", "", text))


def smoke_block() -> list[str]:
    block = job_block(ci_text(), JOB)
    if not block:
        raise AssertionError("no review-smoke job in ci.yml")
    return block


def job_comment(text: str, job: str) -> str:
    """The comment lines right above a job's `job:` line, joined and normalized."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if re.match(rf"^\s+{re.escape(job)}:\s*(#.*)?$", line):
            found: list[str] = []
            for above in reversed(lines[:i]):
                if not above.strip().startswith("#"):
                    break
                found.insert(0, above.strip().lstrip("#"))
            return norm(" ".join(found))
    return ""


def readme_paragraph() -> str:
    """The paragraph of review/README.md that names `review-smoke`, normalized."""
    paragraphs = re.split(r"\n\s*\n", README.read_text(encoding="utf-8"))
    found = [p for p in paragraphs if "review-smoke" in p]
    if not found:
        raise AssertionError("review/README.md has no review-smoke paragraph")
    return norm(" ".join(found))


def where_it_runs(test: unittest.TestCase, text: str, what: str) -> None:
    """REVIEW-SMOKE-MAC-AC02: Linux on pull requests; macOS in os-tests on main."""
    for word in (
        "linux",
        "pull request",
        "specone_review_smoke",
        "true",
        "macos",
        "os-tests",
        "push",
        "main",
        "manual",
    ):
        test.assertIn(word, text, f"the {what} does not say {word!r}")


class LinuxOnlyJobTest(unittest.TestCase):
    """REVIEW-SMOKE-MAC-AC01: review-smoke runs on Linux only."""

    def test_REVIEW_SMOKE_MAC_AC01_runs_on_ubuntu_without_matrix(self) -> None:
        # REVIEW-SMOKE-MAC-AC01: runs-on ubuntu-latest, no strategy, no matrix.
        block = smoke_block()
        self.assertEqual(field(block, "runs-on"), "ubuntu-latest")
        keys = [key.split(":", 1)[0] for key in job_keys(block)]
        self.assertNotIn("strategy", keys)
        code = [line for line in block if not line.strip().startswith("#")]
        self.assertFalse(
            any(re.match(r"\s*matrix\s*:", line) for line in code), "review-smoke has a matrix"
        )
        self.assertNotIn("matrix.", " ".join(code))

    def test_REVIEW_SMOKE_MAC_AC01_no_macos_outside_comments(self) -> None:
        # REVIEW-SMOKE-MAC-AC01: no line of the job outside comments names macos (any case).
        code = [line.split(" #", 1)[0] for line in smoke_block()]
        code = [line for line in code if not line.strip().startswith("#")]
        hits = [line.strip() for line in code if "macos" in line.lower()]
        self.assertEqual(hits, [], "review-smoke still names macOS")

    def test_REVIEW_SMOKE_MAC_AC01_if_unchanged(self) -> None:
        # REVIEW-SMOKE-MAC-AC01: the job-level `if:` is unchanged.
        self.assertEqual(" ".join(field(smoke_block(), "if").split()), IF)

    def test_REVIEW_SMOKE_MAC_AC01_steps_and_timeout_unchanged(self) -> None:
        # REVIEW-SMOKE-MAC-AC01: checkout with fetch-depth 0, ./review in analyze
        # mode with fail-on never, the SMOKE-DOCS-AC01 output check, timeout 15.
        block = smoke_block()
        self.assertEqual(field(block, "timeout-minutes"), "15")
        items = steps(block)
        self.assertTrue(items and items[0][0].startswith("uses: actions/checkout@"))
        self.assertIn("fetch-depth: 0", items[0])
        review = [s for s in items if any(line.startswith("uses: ./review") for line in s)]
        self.assertEqual(len(review), 1, "needs one ./review step")
        self.assertIn("mode: analyze", review[0])
        self.assertIn("fail-on: never", review[0])
        after = items[items.index(review[0]) + 1 :]
        names = ("FINDINGS_COUNT:", "BLOCKERS_COUNT:", "SARIF_FILE:")
        self.assertTrue(
            any(all(any(line.startswith(n) for line in s) for n in names) for s in after),
            "no output-check step after the ./review step",
        )


class SmokeDocsTest(unittest.TestCase):
    """REVIEW-SMOKE-MAC-AC02: the docs say where the smoke job runs."""

    def comment(self) -> str:
        text = job_comment(ci_text(), JOB)
        self.assertTrue(text, "no comment right above the review-smoke job")
        return text

    def test_REVIEW_SMOKE_MAC_AC02_ci_comment_says_where_it_runs(self) -> None:
        # REVIEW-SMOKE-MAC-AC02: the ci.yml comment says Linux on pull requests,
        # and macOS in os-tests on push to main and the manual run.
        where_it_runs(self, self.comment(), "ci.yml comment")

    def test_REVIEW_SMOKE_MAC_AC02_readme_says_where_it_runs(self) -> None:
        # REVIEW-SMOKE-MAC-AC02: the README paragraph says the same.
        where_it_runs(self, readme_paragraph(), "review/README.md paragraph")

    def test_REVIEW_SMOKE_MAC_AC02_comment_says_why_no_macos_leg(self) -> None:
        # REVIEW-SMOKE-MAC-AC02: the Action needs a pull request event; a macOS
        # job on pull requests waited for a runner and was cancelled.
        text = self.comment()
        self.assertIn("review-smoke-mac", text)
        self.assertRegex(text, r"pull request event|pull_request event")
        self.assertIn("wait", text)
        self.assertIn("runner", text)
        self.assertIn("cancel", text)

    def test_REVIEW_SMOKE_MAC_AC02_comment_keeps_action_io_and_switch(self) -> None:
        # REVIEW-SMOKE-MAC-AC02: still names ACTION-IO-AC01 and says to set
        # SPECONE_REVIEW_SMOKE to true to turn the job on.
        text = self.comment()
        self.assertIn("action-io-ac01", text)
        self.assertRegex(text, r"set .*specone_review_smoke to true")

    def test_REVIEW_SMOKE_MAC_AC02_no_banned_phrases(self) -> None:
        # REVIEW-SMOKE-MAC-AC02: neither text says Linux and macOS, both OSes or
        # both matrix systems.
        for what, text in (("ci.yml comment", self.comment()), ("README", readme_paragraph())):
            for phrase in BANNED:
                self.assertNotIn(phrase, text, f"the {what} still says {phrase!r}")


if __name__ == "__main__":
    unittest.main()
