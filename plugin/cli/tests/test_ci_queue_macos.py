"""Tests for the merge queue's os-tests matrix (spec: CI-QUEUE-MACOS).

Reads `.github/workflows/ci.yml` as text; no workflow runs. Failure
messages stay short.
"""

from __future__ import annotations

import re
from unittest import TestCase

from tests.test_ci_fast import ci_text
from tests.test_ci_tool_check import job_block


def os_tests() -> str:
    """The os-tests job of ci.yml, as one text block with even spacing."""
    return "\n".join(job_block(ci_text(), "os-tests"))


class QueueMacosAC01Test(TestCase):
    """CI-QUEUE-MACOS-AC01: the merge queue runs no macOS os-tests job."""

    def test_CI_QUEUE_MACOS_AC01_matrix_keeps_both_systems(self) -> None:
        text = os_tests()
        self.assertRegex(text, r"os:\s*\[macos-latest,\s*windows-latest\]", "matrix changed")

    def test_CI_QUEUE_MACOS_AC01_merge_group_excludes_macos(self) -> None:
        text = os_tests()
        flat = " ".join(text.split())
        self.assertTrue("exclude:" in flat, "no exclude in os-tests")
        expr = re.search(r"-\s*os:\s*\$\{\{(.*?)\}\}", flat)
        self.assertIsNotNone(expr, "exclude has no expression")
        body = expr.group(1) if expr else ""
        self.assertTrue("github.event_name == 'merge_group'" in body, "not keyed on merge_group")
        self.assertTrue("'macos-latest'" in body, "macOS not excluded")
        # A pull_request run must get a value that matches no matrix entry.
        other = re.search(r"\|\|\s*'([^']*)'", body)
        self.assertTrue(
            other and other.group(1) not in ("macos-latest", "windows-latest"),
            "PR run loses a system",
        )

    def test_CI_QUEUE_MACOS_AC01_comment_says_why(self) -> None:
        text = os_tests().lower()
        self.assertTrue("merge queue" in text, "no comment on the merge queue")
        self.assertTrue("runner" in text, "comment does not name the runner wait")
