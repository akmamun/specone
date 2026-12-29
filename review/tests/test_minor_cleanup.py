"""Tests for the review summary note on an open private key line (spec: MINOR-CLEANUP).

Every test names the AC it covers (MINOR-CLEANUP-AC04). `run.run` runs with
the production reviewer and fakes only (`FakeGit`, `FakeSpeconeRunner`,
`FakeGitHub`, `StubLlm`); the key text is made up and lives in memory.
"""

from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from typing import Any

from specone_review import budget, run
from specone_review.event import Event
from specone_review.github_fake import FakeGitHub
from specone_review.inputs import parse_inputs
from specone_review.llm import LlmError, LlmReply
from specone_review.specone_cli import SpeconeCli
from tests.support.fake_git import FakeGit
from tests.support.fake_specone import FakeSpeconeRunner
from tests.support.spec_project import BASE_SHA, HEAD_SHA, FixtureSpec, commits, payloads
from tests.support.stub_llm import StubLlm
from tests.test_action_io import input_env, no_network_no_subprocess

APP = FixtureSpec("APP", 1)
AFTER = "after-the-open-key-7731"
OPEN_KEY = f"KEY = '''\n-----BEGIN RSA PRIVATE KEY-----\nMIIEfake\n{AFTER}\n"
FULL_KEY = "KEY = '''\n-----BEGIN RSA PRIVATE KEY-----\nMIIEfake\n-----END RSA PRIVATE KEY-----\n"
NOTE = "Partly reviewed: `{path}`: text after a private key line with no end line was masked."


class OpenKeyNoteAC04Test(unittest.TestCase):
    """MINOR-CLEANUP-AC04: one summary note per file cut by an open key line."""

    def setUp(self) -> None:
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def review(
        self, code: str, test: str = "def test_app():\n    pass\n", **inputs: str
    ) -> tuple[str, StubLlm]:
        """Runs the Action on APP with `code` and `test` at head; returns summary and stub."""
        trees = commits([APP])
        head = {**trees[BASE_SHA], APP.code_path: code.encode(), APP.test_path: test.encode()}
        trees = {BASE_SHA: trees[BASE_SHA], HEAD_SHA: head}
        summary = self.tmp / "summary"
        output = self.tmp / "out"
        summary.write_text("")
        output.write_text("")
        env = {
            **input_env(reproduce="1", fail_on="never", **inputs),
            "GITHUB_OUTPUT": str(output),
            "GITHUB_STEP_SUMMARY": str(summary),
            "RUNNER_TEMP": str(self.tmp),
        }
        workdir = self.tmp / "work"
        workdir.mkdir(exist_ok=True)
        event = Event(
            name="pull_request",
            repo="owner/repo",
            pr_number=7,
            base_sha=BASE_SHA,
            head_sha=HEAD_SHA,
            head_repo="owner/repo",
            is_fork=False,
            workflow_run=None,
        )
        price = budget.Price(Decimal(3), Decimal(15), Decimal("3.75"), Decimal("0.30"))
        replies: list[Any] = (
            getattr(self, "replies", None)
            or [LlmReply("{}", input_tokens=10, output_tokens=1, cached_input_tokens=0)] * 10
        )
        stub = StubLlm(replies)
        with (
            no_network_no_subprocess(),
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            run.run(
                parse_inputs(env, "specs/features"),
                event,
                env,
                git=FakeGit(trees, merge_base=BASE_SHA),
                specone=SpeconeCli(["specone"], runner=FakeSpeconeRunner(payloads([APP]))),
                github=FakeGitHub(),
                llm=stub,
                workdir=workdir,
                prices={"model-x": price},
            )
        return summary.read_text(encoding="utf-8"), stub

    def sent(self, stub: StubLlm) -> str:
        return "\n".join(f"{r.system}\n{r.prefix}\n{r.user}" for r in stub.requests)

    def test_MINOR_CLEANUP_AC04_open_key_masked_and_noted_once_per_file(self) -> None:
        text, stub = self.review(OPEN_KEY, test=f"def test_app():\n    pass\n{OPEN_KEY}")
        self.assertTrue(stub.requests)
        self.assertNotIn(AFTER, self.sent(stub))
        for path in (APP.code_path, APP.test_path):
            self.assertEqual(text.count(NOTE.format(path=path)), 1, text)

    def test_MINOR_CLEANUP_AC04_note_kept_when_the_request_fails(self) -> None:
        self.replies = [LlmError(None, None)] * 10
        text, stub = self.review(OPEN_KEY)
        self.assertTrue(stub.requests)
        self.assertIn(NOTE.format(path=APP.code_path), text)
        self.assertIn("llm", text.lower())

    def test_MINOR_CLEANUP_AC04_no_note_for_full_block_no_key_or_no_request(self) -> None:
        for code in (FULL_KEY, "v0 = 1\n"):
            with self.subTest(code=code[:12]):
                text, stub = self.review(code)
                self.assertTrue(stub.requests)
                self.assertNotIn("Partly reviewed:", text)
        text, stub = self.review(OPEN_KEY, api_key="")
        self.assertEqual(stub.requests, [])
        self.assertNotIn("Partly reviewed:", text)


if __name__ == "__main__":
    unittest.main()
