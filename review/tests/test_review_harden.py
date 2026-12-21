"""Tests for a safe install, GitHub retries and cheaper prompts (spec: REVIEW-HARDEN).

Every test names the AC it covers. Outside effects go through fakes only:
`HttpGitHub` runs against a replaced `urllib.request.urlopen` (as in
`test_clients`), `FakeGitHub` stands in for GitHub in whole runs, `StubLlm`
for the LLM and `FakeGit` for git; every wait goes through an injected or
patched `sleep` that records the seconds. Two tests run real programs: the
Python `-P` check (AC01) and one `git` repository (AC07).

Contract these tests fix beyond the design:

- `GitHubError(..., no_response=False)` with `is_server_error` (a 5xx or no
  response); `github.SERVER_RETRY_WAITS_S == (2.0, 4.0, 8.0)`.
- `publish.send(..., bot_id=..., sleep=...)`; its `Sent.stop` is a
  `github_error` `Partial` when a server error stays.
- `llm.LlmRequest(..., cache=True)`.
- `store.MAX_PR_STATES`, `store.prune(store, keep)` and
  `StoreRepo.save(..., pr=...)`.
- `gitcmd.BLOB_BATCH_BYTES`.
"""

from __future__ import annotations

import contextlib
import dataclasses
import http.client
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
from collections.abc import Callable, Iterator, Mapping, Sequence
from decimal import Decimal
from pathlib import Path
from typing import Any, ClassVar
from unittest import mock

from specone_review import budget, checks, gitcmd, noise, prompts, publish, run, specdoc, store
from specone_review.diff import FileDiff, Hunk
from specone_review.errors import ReviewError
from specone_review.event import Event
from specone_review.findings import Finding
from specone_review.gitcmd import Git
from specone_review.github import GitHubError, HttpGitHub
from specone_review.github_fake import FakeGitHub
from specone_review.inputs import parse_inputs
from specone_review.llm import (
    AnthropicClient,
    LlmClient,
    LlmError,
    LlmReply,
    LlmRequest,
    OpenAICompatibleClient,
)
from specone_review.mapping import AcRef, ReviewMap
from specone_review.specone_cli import SpeconeCli
from specone_review.store import Entry, PrState, Store, StoreRepo, Thread
from specone_review.workspace import materialize
from tests.support.ac import ac_id
from tests.support.fake_git import FakeGit
from tests.support.fake_specone import FakeSpeconeRunner
from tests.support.fork_case import Answer
from tests.support.git_repo import GIT_EXE, make_repo
from tests.support.replies import ac_reply, bug, bugs_reply, hunk_label
from tests.support.spec_project import BASE_SHA, HEAD_SHA, FixtureSpec, commits, payloads
from tests.support.stub_llm import StubLlm
from tests.support.workflow_text import run_blocks
from tests.test_action_io import input_env, no_network_no_subprocess, read_outputs
from tests.test_clients import API, REPO, HttpCase, http_error
from tests.test_fork_publish import HttpCase as DownloadCase
from tests.test_partial_runs import PartialRunCase, RunResult

ROOT = Path(__file__).resolve().parents[1]
REF = "refs/specone-review/state"
OLD_SHA = "1" * 40
OLD_KEY = "k" * 64
SHA = "c" * 40
OUTPUTS = (
    "findings-count",
    "blockers-count",
    "acs-touched",
    "acs-untested",
    "cost-usd",
    "reused",
    "sarif-file",
    "review-url",
)


# --- AC01: install never imports from the checkout ------------------------


def install_step() -> str:
    text = (ROOT / "action.yml").read_text(encoding="utf-8")
    blocks = [b for b in run_blocks(text) if "pip install" in b]
    assert len(blocks) == 1, "one install step"
    return blocks[0]


class InstallTest(unittest.TestCase):
    def test_REVIEW_HARDEN_AC01_every_python_call_in_install_has_P(self) -> None:
        lines = [ln for ln in install_step().splitlines() if re.search(r"\bpython3?\b", ln)]
        self.assertEqual(len(lines), 3)
        for line in lines:
            with self.subTest(line=line):
                self.assertRegex(line, r"(?:^|\s)python3?\s+-P\s+-m\s+pip\s")
                calls = re.findall(r"\bpython3?\b\s+(\S+)", line)
                self.assertTrue(all(arg == "-P" for arg in calls))

    def test_REVIEW_HARDEN_AC01_P_runs_neither_pip_py_nor_pip_package(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            plant = "import pathlib, sys\npathlib.Path({!r}).write_text('ran')\nsys.exit(3)\n"
            (folder / "pip.py").write_text(plant.format(str(folder / "ran-pip-py")))
            (folder / "pip").mkdir()
            (folder / "pip" / "__init__.py").write_text(plant.format(str(folder / "ran-init")))
            (folder / "pip" / "__main__.py").write_text(plant.format(str(folder / "ran-main")))
            env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONSAFEPATH")}
            done = subprocess.run(
                [sys.executable, "-P", "-m", "pip", "--version"],
                cwd=folder,
                env=env,
                capture_output=True,
                check=False,
                timeout=120,
            )
            self.assertEqual(done.returncode, 0, "python -P -m pip --version failed")
            self.assertEqual(sorted(p.name for p in folder.iterdir()), ["pip", "pip.py"])


# --- AC02: HTTP retries of server errors and dropped connections -----------


class RawResponse:
    """A 200 reply whose body is not JSON."""

    def __init__(self, data: bytes) -> None:
        self._data = data

    def __enter__(self) -> RawResponse:  # noqa: D105
        return self

    def __exit__(self, *exc: object) -> None:  # noqa: D105
        return None

    def read(self) -> bytes:
        return self._data


class JsonResponse(RawResponse):
    def __init__(self, body: Any) -> None:
        super().__init__(json.dumps(body).encode())


class Api:
    """A `urlopen` replacement answering from a script; records (method, path)."""

    def __init__(self, script: Sequence[Any]) -> None:
        self.script = list(script)
        self.requests: list[tuple[str, str]] = []

    def __call__(self, request: urllib.request.Request, timeout: float) -> RawResponse:
        self.requests.append((request.get_method(), request.full_url.removeprefix(API)))
        if not self.script:
            raise AssertionError("Api: unexpected request")
        item = self.script.pop(0)
        if isinstance(item, BaseException):
            raise item
        if isinstance(item, RawResponse):
            return item
        return JsonResponse(item)


THREADS_PAGE = {
    "repository": {
        "pullRequest": {
            "reviewThreads": {"pageInfo": {"hasNextPage": False, "endCursor": None}, "nodes": []}
        }
    }
}


class HttpServerErrorTest(HttpCase):
    def script(self, *items: Any) -> Api:
        api = Api(items)
        self.enterContext(mock.patch("urllib.request.urlopen", api))
        return api

    def test_REVIEW_HARDEN_AC02_get_server_errors_retried_with_2_4_8_waits(self) -> None:
        api = self.script(
            http_error(502), http_error(500), http_error(503), {"object": {"sha": SHA}}
        )
        self.assertEqual(self.client().get_ref("refs/x"), SHA)
        self.assertEqual(len(api.requests), 4)
        self.assertEqual(self.sleeps, [2.0, 4.0, 8.0])

    def test_REVIEW_HARDEN_AC02_no_response_and_timeout_retried(self) -> None:
        errors: list[BaseException] = [
            urllib.error.URLError("connection refused"),
            TimeoutError("timed out after 30 s"),
            ConnectionResetError("reset"),
            http.client.IncompleteRead(b"{"),
        ]
        for error in errors:
            with self.subTest(error=type(error).__name__):
                self.sleeps.clear()
                api = self.script(error, {"object": {"sha": SHA}})
                self.assertEqual(self.client().get_ref("refs/x"), SHA)
                self.assertEqual(len(api.requests), 2)
                self.assertEqual(self.sleeps, [2.0])

    def test_REVIEW_HARDEN_AC02_fourth_server_error_raises(self) -> None:
        api = self.script(*(http_error(502) for _ in range(4)))
        with self.assertRaises(GitHubError) as caught:
            self.client().get_ref("refs/x")
        self.assertEqual(caught.exception.status, 502)
        self.assertTrue(caught.exception.is_server_error)
        self.assertFalse(caught.exception.rate_limited)
        self.assertEqual(len(api.requests), 4)

    def test_REVIEW_HARDEN_AC02_fourth_no_response_raises_as_server_error(self) -> None:
        self.script(*(TimeoutError("timed out") for _ in range(4)))
        with self.assertRaises(GitHubError) as caught:
            self.client().get_ref("refs/x")
        self.assertTrue(caught.exception.no_response)
        self.assertTrue(caught.exception.is_server_error)

    def test_REVIEW_HARDEN_AC02_put_and_patch_retried(self) -> None:
        api = self.script(http_error(502), {})
        self.client().update_review_body(7, 11, "body")
        self.assertEqual([m for m, _p in api.requests], ["PUT", "PUT"])
        api = self.script(http_error(504), {})
        self.assertTrue(self.client().set_ref(REF, SHA, create=False))
        self.assertEqual([m for m, _p in api.requests], ["PATCH", "PATCH"])

    def test_REVIEW_HARDEN_AC02_graphql_query_and_resolve_retried(self) -> None:
        api = self.script(http_error(502), {"data": THREADS_PAGE})
        self.assertEqual(self.client().review_threads(7), [])
        self.assertEqual(len(api.requests), 2)
        resolved = {"resolveReviewThread": {"thread": {"id": "T", "isResolved": True}}}
        api = self.script(TimeoutError("timed out"), {"data": resolved})
        self.client().resolve_thread("T")
        self.assertEqual(len(api.requests), 2)

    def test_REVIEW_HARDEN_AC02_git_blob_tree_commit_posts_retried(self) -> None:
        api = self.script(
            http_error(502),
            {"sha": "b" * 40},
            http_error(500),
            {"sha": "t" * 40},
            urllib.error.URLError("down"),
            {"sha": "n" * 40},
        )
        self.assertEqual(self.client().create_commit(None, "store.json", b"{}", "m"), "n" * 40)
        paths = [p for _m, p in api.requests]
        self.assertEqual(
            paths,
            [f"/repos/{REPO}/git/{kind}" for kind in ("blobs", "blobs", "trees", "trees")]
            + [f"/repos/{REPO}/git/commits"] * 2,
        )

    def test_REVIEW_HARDEN_AC02_review_reply_and_sarif_not_retried_by_the_client(self) -> None:
        calls: list[Callable[[HttpGitHub], object]] = [
            lambda c: c.create_review(7, SHA, "body", []),
            lambda c: c.reply(7, 5, "Fixed in abc1234"),
            lambda c: c.upload_sarif(SHA, "refs/pull/7/head", "eJw="),
        ]
        for call in calls:
            with self.subTest(call=call):
                self.sleeps.clear()
                api = self.script(http_error(502))
                with self.assertRaises(GitHubError) as caught:
                    call(self.client())
                self.assertTrue(caught.exception.is_server_error)
                self.assertEqual(len(api.requests), 1)
                self.assertEqual(self.sleeps, [])

    def test_REVIEW_HARDEN_AC02_200_that_is_not_json_is_not_retried(self) -> None:
        api = self.script(RawResponse(b"<html>gateway</html>"))
        with self.assertRaises(GitHubError) as caught:
            self.client().get_ref("refs/x")
        self.assertFalse(caught.exception.is_server_error)
        self.assertEqual(len(api.requests), 1)
        self.assertEqual(self.sleeps, [])

    def test_REVIEW_HARDEN_AC02_a_call_is_sent_at_most_7_times(self) -> None:
        limited = [http_error(429, retry_after="1") for _ in range(3)]
        servers = [http_error(502) for _ in range(4)]
        mixed = [x for pair in zip(limited, servers, strict=False) for x in pair] + servers[3:]
        api = self.script(*mixed)
        with self.assertRaises(GitHubError) as caught:
            self.client().get_ref("refs/x")
        self.assertEqual(len(api.requests), 7)
        self.assertTrue(caught.exception.is_server_error)
        api = self.script(*(http_error(502) for _ in range(3)), *limited, {"object": {"sha": SHA}})
        self.assertEqual(self.client().get_ref("refs/x"), SHA)
        self.assertEqual(len(api.requests), 7)
        api = self.script(
            *(http_error(502) for _ in range(3)),
            *(http_error(429, retry_after="1") for _ in range(4)),
        )
        with self.assertRaises(GitHubError) as caught:
            self.client().get_ref("refs/x")
        self.assertTrue(caught.exception.rate_limited)
        self.assertEqual(len(api.requests), 7)


class DownloadRetryTest(DownloadCase):
    def test_REVIEW_HARDEN_AC02_artifact_download_server_error_retried(self) -> None:
        location = "https://blob.example.test/artifact.zip"
        fake = self.serve(
            Answer(502, b"{}"), Answer(302, b"", {"Location": location}), Answer(200, b"zip")
        )
        self.assertEqual(self.client().download_artifact(900, 1000), b"zip")
        self.assertEqual(len(fake.seen), 3)
        self.assertEqual(self.sleeps, [2.0])


# --- AC02: publishing re-reads before it resends --------------------------


class StoredThenFailsGitHub(FakeGitHub):
    """GitHub that stores the first review (or reply) and still answers 502."""

    def __init__(self, method: str) -> None:
        super().__init__()
        self.method = method
        self.failed = False

    def _then_fail(self) -> None:
        if not self.failed:
            self.failed = True
            raise GitHubError(502, "bad gateway", rate_limited=False, call=f"POST {self.method}")

    def create_review(
        self, number: int, commit_id: str, body: str, comments: Sequence[dict[str, Any]]
    ) -> dict[str, Any]:
        review = super().create_review(number, commit_id, body, comments)
        if self.method == "create_review":
            self._then_fail()
        return review

    def reply(self, number: int, comment_id: int, body: str) -> None:
        super().reply(number, comment_id, body)
        if self.method == "reply":
            self._then_fail()


def create_plan(close: tuple[Thread, ...] = ()) -> publish.Plan:
    return publish.Plan(
        comments=(),
        comment_fps=(),
        summary_only=frozenset(),
        update=None,
        create=True,
        close=close,
        replied=frozenset(),
    )


def with_thread(gh: FakeGitHub) -> Thread:
    """Adds one open finding thread to pull request 7 and returns it."""
    first = {"id": 5, "user": {"id": gh.account[0], "login": gh.account[1]}, "body": "x"}
    gh.inline_comments[7] = [first]
    gh.threads[7] = [{"id": "PRRT_5", "resolved_by": None, "comments": [first]}]
    return Thread("f" * 64, None, (), "PRRT_5", 5)


def server_error(call: str, status: int = 502) -> GitHubError:
    return GitHubError(status, f"{call}: {status}", rate_limited=False, call=call)


class SendRetryTest(unittest.TestCase):
    def setUp(self) -> None:
        self.sleeps: list[float] = []

    def send(self, gh: FakeGitHub, plan: publish.Plan) -> publish.Sent:
        return publish.send(
            gh,
            pr=7,
            head_sha=HEAD_SHA,
            plan=plan,
            markdown="## specone-review\n\nOne finding.",
            summary_marker=None,
            bot_id=gh.account[0],
            sleep=self.sleeps.append,
        )

    def test_REVIEW_HARDEN_AC02_review_stored_before_502_is_posted_once(self) -> None:
        gh = StoredThenFailsGitHub("create_review")
        sent = self.send(gh, create_plan())
        self.assertEqual(len(gh.pr_reviews[7]), 1)
        self.assertTrue(sent.review_url)
        self.assertIsNone(sent.stop)
        self.assertEqual(self.sleeps, [2.0])

    def test_REVIEW_HARDEN_AC02_review_not_stored_is_sent_again(self) -> None:
        gh = FakeGitHub()
        gh.fail("create_review", 502, times=2)
        sent = self.send(gh, create_plan())
        self.assertEqual(len(gh.pr_reviews[7]), 1)
        self.assertTrue(sent.review_url)
        self.assertEqual(self.sleeps, [2.0, 4.0])

    def test_REVIEW_HARDEN_AC02_reply_stored_before_502_is_posted_once(self) -> None:
        gh = StoredThenFailsGitHub("reply")
        thread = with_thread(gh)
        sent = self.send(gh, create_plan((thread,)))
        replies = [c for c in gh.inline_comments[7] if c.get("in_reply_to_id") == 5]
        self.assertEqual(len(replies), 1)
        self.assertIn(("resolve_thread", ("PRRT_5",)), gh.writes)
        self.assertIsNone(sent.stop)

    def test_REVIEW_HARDEN_AC02_review_still_failing_stops_every_later_write(self) -> None:
        gh = FakeGitHub()
        thread = with_thread(gh)
        gh.fail("create_review", 502, times=4)
        sent = self.send(gh, create_plan((thread,)))
        self.assertEqual(gh.writes, [])
        self.assertEqual(sent.review_url, "")
        assert sent.stop is not None
        self.assertEqual(sent.stop.reason, "github_error")
        self.assertTrue(any("502" in w for w in sent.stop.writes))
        self.assertEqual(self.sleeps, [2.0, 4.0, 8.0])

    def test_REVIEW_HARDEN_AC02_no_response_named_in_the_stop(self) -> None:
        gh = FakeGitHub()
        error = GitHubError(0, "no response", rate_limited=False, call="POST /x", no_response=True)
        gh.failures["create_review"] = [error] * 4
        sent = self.send(gh, create_plan())
        assert sent.stop is not None
        self.assertEqual(sent.stop.reason, "github_error")
        self.assertTrue(any("no response" in w for w in sent.stop.writes))


# --- AC02: whole runs -----------------------------------------------------


class ServerErrorReadGitHub(FakeGitHub):
    """GitHub whose review threads read still fails with a server error."""

    CALL = "POST /graphql"

    def review_threads(self, number: int) -> list[dict[str, Any]]:
        raise server_error(self.CALL, 503)


class RunCase(PartialRunCase):
    # The second SHOP AC has no test: one major finding, so a review is posted.
    shop: ClassVar[list[FixtureSpec]] = [FixtureSpec("SHOP", 2, untested=frozenset({2}))]

    def setUp(self) -> None:
        super().setUp()
        self.waits: list[float] = []
        self.enterContext(mock.patch("time.sleep", self.waits.append))

    def names(self, result: RunResult) -> list[str]:
        return [name for name, _args in result.github.writes]


class ServerErrorRunTest(RunCase):
    def test_REVIEW_HARDEN_AC02_stored_review_after_502_is_the_only_review(self) -> None:
        gh = self.seeded(StoredThenFailsGitHub("create_review"))
        result = self.run_action(self.shop, input_env(), github=gh)
        self.assertEqual(len(gh.pr_reviews[7]), 1)
        self.assertEqual(result.code, 0)
        self.assertTrue(result.outputs["review-url"])
        self.assertIn("set_ref", self.names(result))

    def test_REVIEW_HARDEN_AC02_exhausted_publish_ends_with_summary_and_outputs(self) -> None:
        gh = self.seeded()
        gh.fail("create_review", 502, times=4)
        result = self.run_action(self.shop, input_env(), github=gh)
        self.assertEqual(result.github.writes, [])
        self.assert_partial_heads(result.summary)
        self.assertIn("create_review 502", result.summary)
        self.assertIn(ac_id("SHOP", 2), result.summary)
        self.assertEqual(sorted(result.outputs), sorted(OUTPUTS))
        self.assertEqual(result.outputs["review-url"], "")
        self.assertEqual(result.outputs["findings-count"], "1")
        self.assertEqual(self.pr_state(gh), PrState(OLD_SHA, OLD_KEY))
        self.assertEqual(result.code, 1)

    def test_REVIEW_HARDEN_AC02_exhausted_publish_passes_with_fail_on_never(self) -> None:
        gh = self.seeded()
        gh.fail("create_review", 502, times=4)
        result = self.run_action(self.shop, input_env(fail_on="never"), github=gh)
        self.assertEqual(result.code, 0)
        self.assert_partial_heads(result.summary)

    def test_REVIEW_HARDEN_AC02_sarif_upload_retried_after_a_re_read(self) -> None:
        gh = self.seeded()
        gh.fail("upload_sarif", 502, times=1)
        result = self.run_action(self.shop, input_env(), github=gh)
        self.assertEqual(len(gh.sarif_uploads), 1)
        self.assertEqual(result.code, 0)
        self.assertNotIn("partial", result.summary.lower())

    def test_REVIEW_HARDEN_AC02_sarif_upload_still_failing_is_partial(self) -> None:
        gh = self.seeded()
        gh.fail("upload_sarif", 503, times=4)
        result = self.run_action(self.shop, input_env(), github=gh)
        self.assertEqual(gh.sarif_uploads, [])
        self.assertNotIn("set_ref", self.names(result))
        self.assertTrue(result.outputs["review-url"])
        self.assertIn("upload_sarif 503", result.summary)
        self.assertEqual(self.pr_state(gh), PrState(OLD_SHA, OLD_KEY))
        self.assertEqual(result.code, 1)

    def test_REVIEW_HARDEN_AC02_failure_before_the_llm_step_is_like_a_rate_limit(self) -> None:
        gh = self.seeded(ServerErrorReadGitHub())
        result = self.run_action(self.shop, input_env(), github=gh)
        self.assertEqual(result.github.writes, [])
        self.assert_partial_heads(result.summary)
        self.assertIn(ServerErrorReadGitHub.CALL, result.summary)
        self.assertEqual(sorted(result.outputs), sorted(OUTPUTS))
        self.assertEqual(result.code, 1)

    def test_REVIEW_HARDEN_AC02_store_save_failure_keeps_the_store_path(self) -> None:
        gh = self.seeded()
        gh.fail("create_commit", 502, times=1)
        result = self.run_action(self.shop, input_env(), github=gh)
        self.assertIn(run.NOT_UPDATED_NOTE, result.summary)
        self.assertEqual(len(gh.pr_reviews[7]), 1)
        self.assertEqual(result.code, 0)


# --- AC03: a GraphQL permission refusal ------------------------------------


class GraphqlRefusalHttpTest(HttpCase):
    def script(self, *items: Any) -> Api:
        api = Api(items)
        self.enterContext(mock.patch("urllib.request.urlopen", api))
        return api

    def test_REVIEW_HARDEN_AC03_forbidden_type_raised_as_403(self) -> None:
        refusals = [
            {"data": None, "errors": [{"type": "FORBIDDEN", "message": "no"}]},
            {"data": None, "errors": [{"message": "Resource not accessible by integration"}]},
        ]
        for reply in refusals:
            with self.subTest(reply=reply):
                self.script(reply)
                with self.assertRaises(GitHubError) as caught:
                    self.client().review_threads(7)
                self.assertEqual(caught.exception.status, 403)
                self.assertTrue(caught.exception.is_forbidden)
                self.assertEqual(caught.exception.call, "POST /graphql")

    def test_REVIEW_HARDEN_AC03_resolve_refused_raised_as_403(self) -> None:
        self.script({"data": None, "errors": [{"type": "FORBIDDEN", "message": "no"}]})
        with self.assertRaises(GitHubError) as caught:
            self.client().resolve_thread("T")
        self.assertTrue(caught.exception.is_forbidden)

    def test_REVIEW_HARDEN_AC03_rate_limited_wins_over_forbidden(self) -> None:
        both = {"errors": [{"type": "FORBIDDEN"}, {"type": "RATE_LIMITED", "message": "slow"}]}
        api = self.script(both, {"data": THREADS_PAGE})
        self.assertEqual(self.client().review_threads(7), [])
        self.assertEqual(len(api.requests), 2)
        self.assertEqual(self.sleeps, [60.0])

    def test_REVIEW_HARDEN_AC03_other_graphql_errors_raised_as_today(self) -> None:
        self.script({"data": None, "errors": [{"type": "NOT_FOUND", "message": "gone"}]})
        with self.assertRaises(GitHubError) as caught:
            self.client().review_threads(7)
        self.assertEqual(caught.exception.status, 200)
        self.assertFalse(caught.exception.is_forbidden)


class RefusedThreadsGitHub(FakeGitHub):
    """GitHub whose GraphQL thread read is refused (what `HttpGitHub` raises)."""

    def review_threads(self, number: int) -> list[dict[str, Any]]:
        raise GitHubError(
            403, "GitHub GraphQL: FORBIDDEN", rate_limited=False, call="POST /graphql"
        )


class GraphqlRefusalRunTest(RunCase):
    def check_read_only(self, result: RunResult) -> None:
        self.assertEqual(result.summary.count(run.READ_ONLY_NOTE), 1)
        self.assertEqual(result.github.writes, [])
        self.assertEqual(sorted(result.outputs), sorted(OUTPUTS))
        self.assertEqual(result.code, 0)

    def test_REVIEW_HARDEN_AC03_trusted_run_takes_the_read_only_path(self) -> None:
        result = self.run_action(self.shop, input_env(), github=self.seeded(RefusedThreadsGitHub()))
        self.check_read_only(result)
        self.assertEqual(result.outputs["findings-count"], "1")

    def test_REVIEW_HARDEN_AC03_untrusted_run_takes_the_read_only_path(self) -> None:
        gh = self.seeded(RefusedThreadsGitHub())
        result = self.run_action(self.shop, input_env(mode="analyze"), github=gh)
        self.check_read_only(result)

    def test_REVIEW_HARDEN_AC03_refused_resolve_keeps_the_review_url(self) -> None:
        gh = FakeGitHub()
        thread = with_thread(gh)
        gh.fail("resolve_thread", 403)
        sent = publish.send(
            gh,
            pr=7,
            head_sha=HEAD_SHA,
            plan=create_plan((thread,)),
            markdown="## specone-review\n\nx",
            summary_marker=None,
            bot_id=gh.account[0],
            sleep=self.waits.append,
        )
        self.assertTrue(sent.read_only)
        self.assertTrue(sent.review_url)
        self.assertIsNone(sent.stop)


# --- AC04: the diff in the cached prompt prefix ----------------------------


def three_ac_spec() -> str:
    acs = "".join(
        f"### {ac_id('CART', n)}: Rule {n}\n\n- **Given** a cart\n- **When** step {n}\n"
        f"- **Then** OUTCOME-{n}\n\n"
        for n in (1, 2, 3)
    )
    return (
        "---\nid: CART\ntitle: Cart\nstatus: draft\n---\n\n# Cart\n\n"
        "## Purpose\n\nShoppers keep items in a cart.\n\n"
        f"## Acceptance criteria\n\n{acs}## Constraints and non-goals\n\n- No coupons.\n"
    )


CART_SPEC = "specs/features/cart/spec.md"
CART_TEST = "tests/test_cart.py"
CART_HUNKS = (
    Hunk("src/cart.py", 1, 1, 1, 2, (" def add():", "+    return ITEM_ADDED")),
    Hunk("src/cart.py", 30, 1, 31, 2, (" def remove():", "+    return ITEM_GONE")),
)
STACK: dict[str, Any] = {
    "schema": "specone.stack/1",
    "ok": True,
    "apps": [{"name": "shop", "path": ".", "language": "python"}],
}


def cart_map() -> ReviewMap:
    text = three_ac_spec()
    refs = tuple(
        AcRef(ac.ac_id, ac.title, ac.text, None, ac.hash) for ac in specdoc.parse_acs(text)
    )
    return ReviewMap(
        touched={"CART": refs},
        hunks={"CART": CART_HUNKS},
        spec_files={"CART": CART_SPEC},
        spec_changes=(),
        test_links=(),
        tested_at_head={ref.ac_id: (CART_TEST,) for ref in refs},
        not_covered=(),
        validate_errors={},
    )


def router(by_ac: Mapping[str, str], bugs: str = bugs_reply()) -> Callable[[LlmRequest], str]:
    """An `ask` that answers by the one AC ID in the user text; no AC ID is correctness."""
    pattern = re.compile(r"[A-Z][A-Z0-9]*(?:-[A-Z][A-Z0-9]*)*-AC\d{2,3}")

    def ask(request: LlmRequest) -> str:
        found = set(pattern.findall(request.user))
        if not found:
            return bugs
        return by_ac.get(found.pop(), ac_reply("implemented"))

    return ask


class CachedPrefixTest(unittest.TestCase):
    def requests(self, *, passes: int = 2) -> list[LlmRequest]:
        rmap = cart_map()
        diff = [FileDiff("src/cart.py", None, "M", CART_HUNKS)]
        sent: list[LlmRequest] = []
        answer = router({})

        def ask(request: LlmRequest) -> str:
            sent.append(request)
            return answer(request)

        reviewer = checks.AcReviewer(
            rmap,
            diff,
            ask=ask,
            correctness=True,
            stack=STACK,
            texts={CART_SPEC: three_ac_spec(), CART_TEST: "def test_cart():\n    TEST_MARK\n"},
        )
        noise.run_passes(reviewer.order, reviewer, passes)
        return sent

    def test_REVIEW_HARDEN_AC04_prefix_identical_over_acs_passes_and_correctness(self) -> None:
        sent = self.requests()
        self.assertEqual(len(sent), 3 * 2 + 2)
        self.assertEqual(len({r.prefix for r in sent}), 1)
        self.assertEqual(len({r.system for r in sent}), 1)
        prefix = sent[0].prefix
        self.assertIn(prompts.AC_INSTRUCTIONS, prefix)
        self.assertIn(prompts.CORRECTNESS_INSTRUCTIONS, prefix)
        self.assertIn(specdoc.without_acs(three_ac_spec()), prefix)
        for hunk_id, marker in (("H1", "ITEM_ADDED"), ("H2", "ITEM_GONE")):
            self.assertIn(f"Hunk {hunk_id}, file", prefix)
            self.assertIn(marker, prefix)
        for n in (1, 2, 3):
            self.assertNotIn(f"OUTCOME-{n}", prefix)

    def test_REVIEW_HARDEN_AC04_user_holds_ac_tests_and_stack(self) -> None:
        sent = self.requests(passes=1)
        ac_requests = [r for r in sent if "OUTCOME-" in r.user]
        self.assertEqual(len(ac_requests), 3)
        for n, request in enumerate(ac_requests, start=1):
            self.assertIn(ac_id("CART", n), request.user)
            self.assertIn(f"OUTCOME-{n}", request.user)
            others = {f"OUTCOME-{m}" for m in (1, 2, 3)} - {f"OUTCOME-{n}"}
            self.assertFalse(any(o in request.user for o in others))
            self.assertIn("TEST_MARK", request.user)
            self.assertIn(prompts.stack_summary(STACK), request.user)
            self.assertNotIn("ITEM_ADDED", request.user)

    def test_REVIEW_HARDEN_AC04_prompt_version_changed(self) -> None:
        self.assertNotEqual(prompts.PROMPT_VERSION, "specone-review-prompt/3")
        self.assertIn(prompts.PROMPT_VERSION, self.requests(passes=1)[0].system)

    def test_REVIEW_HARDEN_AC04_recorded_replies_give_the_same_findings(self) -> None:
        from tests.test_review_checks import AC1, AC2, DIFF, review_map

        replies = {
            AC1: ac_reply(
                "partly",
                evidence_hunk="H1",
                hunks=[
                    hunk_label("H1", "implements"),
                    hunk_label("H2", "unrequested"),
                    hunk_label("H3", "contradicts"),
                ],
            ),
            AC2: ac_reply("not implemented", hunks=[hunk_label("H2", "unrequested")]),
        }
        ask = router(replies, bugs_reply([bug("H1", 11, "user None crashes", "user=None")]))
        reviewer = checks.AcReviewer(
            review_map(), DIFF, ask=ask, correctness=True, stack={}, texts={}
        )
        found: list[Finding] = []
        verdicts: dict[str, str] = {}
        for ac in reviewer.order:
            review = reviewer(ac)
            found += review.findings
            verdicts[ac] = review.verdict or ""
        recorded = [
            ("ac-implemented", "not-implemented", "92770800529eaf34138b4b33968fc00b175ea4a1"),
            ("ac-implemented", "partly-implemented", "4f2f2408d598d70299ec496d359496b92bb73c0f"),
            ("correctness", "likely-bug", "b46724661554419797d824284988dcb20464a82a"),
            ("spec-drift", "contradicts", "4e822419a642db0322f1d089cbf8f6fcb4aae1f3"),
            ("unrequested-change", "unrequested", "87a1727dee029caba05b48e8a8c1fc3805bc7ea5"),
        ]
        self.assertEqual(sorted((f.lens, f.rule, f.fingerprint[:40]) for f in found), recorded)
        self.assertEqual(verdicts, {AC1: "partly", AC2: "not implemented"})

    def test_REVIEW_HARDEN_AC04_openai_sends_the_prefix_first(self) -> None:
        request = self.requests(passes=1)[0]
        body = OpenAICompatibleClient("k", "https://llm.test", "m").body(request)
        user = body["messages"][1]["content"]
        self.assertTrue(user.startswith(request.prefix))
        self.assertTrue(user.endswith(request.user))

    def test_REVIEW_HARDEN_AC04_cache_false_sends_no_marker(self) -> None:
        request = LlmRequest(system="s", prefix="p", user="u", max_tokens=10, cache=False)
        body = AnthropicClient("k", "https://llm.test", "m").body(request)
        self.assertNotIn("cache_control", json.dumps(body))
        self.assertEqual([b["text"] for b in body["messages"][0]["content"]], ["p", "u"])
        cached = AnthropicClient("k", "https://llm.test", "m").body(
            dataclasses.replace(request, cache=True)
        )
        self.assertIn("cache_control", json.dumps(cached))


class OneCallRunTest(PartialRunCase):
    """Runs with the production reviewer (`checks.AcReviewer`) and a stub model."""

    def run_real(
        self, specs: Sequence[FixtureSpec], stub: StubLlm, **inputs: str
    ) -> tuple[RunResult, StubLlm]:
        output_file = self.tmp / "out"
        summary_file = self.tmp / "summary"
        output_file.write_text("")
        summary_file.write_text("")
        env = {
            **input_env(**inputs),
            "GITHUB_OUTPUT": str(output_file),
            "GITHUB_STEP_SUMMARY": str(summary_file),
            "RUNNER_TEMP": str(self.tmp),
        }
        workdir = self.tmp / "work"
        workdir.mkdir()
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
        gh = FakeGitHub()
        with (
            no_network_no_subprocess(),
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            code = run.run(
                parse_inputs(env, "specs/features"),
                event,
                env,
                git=FakeGit(commits(specs), merge_base=BASE_SHA),
                specone=SpeconeCli(["specone"], runner=FakeSpeconeRunner(payloads(specs))),
                github=gh,
                llm=stub,
                workdir=workdir,
                prices={"model-x": price},
            )
        summary = summary_file.read_text(encoding="utf-8")
        return RunResult(code, read_outputs(output_file), summary, gh, stub), stub

    def test_REVIEW_HARDEN_AC04_one_call_spec_sends_no_cache_marker(self) -> None:
        reply = LlmReply("{}", input_tokens=1000, output_tokens=100, cached_input_tokens=0)
        result, stub = self.run_real(
            [FixtureSpec("SOLO", 1)], StubLlm([reply]), reproduce="1", fail_on="never"
        )
        self.assertEqual(len(stub.requests), 1)
        self.assertFalse(stub.requests[0].cache)
        # No cache read or write reported: the cost comes from the reported counts.
        self.assertEqual(result.outputs["cost-usd"], "0.0045")
        self.assertEqual(result.code, 0)

    def test_REVIEW_HARDEN_AC04_spec_with_more_calls_keeps_the_marker(self) -> None:
        reply = LlmReply("{}", input_tokens=10, output_tokens=1, cached_input_tokens=0)
        _result, stub = self.run_real(
            [FixtureSpec("DUO", 1)], StubLlm([reply, reply]), reproduce="2", fail_on="never"
        )
        self.assertEqual(len(stub.requests), 2)
        self.assertTrue(all(r.cache for r in stub.requests))


# --- AC05: the OpenAI input count ------------------------------------------


class OpenAiCountTest(unittest.TestCase):
    def count(self, system: str, prefix: str, user: str) -> int:
        client = OpenAICompatibleClient("k", "https://llm.test", "m")
        return client.count_input_tokens(LlmRequest(system, prefix, user, 10))

    def test_REVIEW_HARDEN_AC05_bytes_divided_by_3_rounded_up(self) -> None:
        self.assertEqual(self.count("a" * 1000, "b" * 1000, "c" * 1001), 1001)
        self.assertEqual(self.count("", "", ""), 0)
        self.assertEqual(self.count("é", "", ""), 1)  # 2 UTF-8 bytes
        self.assertEqual(self.count("", "abc", ""), 1)

    def test_REVIEW_HARDEN_AC05_readme_rows_say_the_estimate(self) -> None:
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        for name in ("max-input-tokens", "budget-usd"):
            with self.subTest(input=name):
                rows = [ln for ln in text.splitlines() if ln.startswith(f"| `{name}` |")]
                self.assertEqual(len(rows), 1)
                row = " ".join(rows[0].split()).lower()
                self.assertIn("openai", row)
                self.assertIn("bytes divided by 3", row)
                self.assertIn("one call", row)


# --- AC06: the store keeps at most 100 pull requests ------------------------


def entry(fp: str, status: Any) -> Entry:
    return Entry(fp, status, "tool", "", SHA, "2026-12-20")


def many_prs(numbers: Sequence[int]) -> Store:
    entries = {
        fp: entry(fp, status)
        for fp, status in zip("abcd", ("open", "fixed", "accepted", "waived"), strict=True)
    }
    return Store(entries, {n: PrState(f"{n:040d}", "") for n in numbers})


def expected_prs(numbers: Sequence[int], keep: int) -> set[int]:
    others = sorted((n for n in numbers if n != keep), reverse=True)[:99]
    return {keep, *others}


class PruneTest(unittest.TestCase):
    def test_REVIEW_HARDEN_AC06_keeps_n_and_99_highest_and_every_entry(self) -> None:
        self.assertEqual(store.MAX_PR_STATES, 100)
        numbers = list(range(1, 106))
        pruned = store.prune(many_prs(numbers), 3)
        self.assertEqual(set(pruned.prs), expected_prs(numbers, 3))
        self.assertEqual(len(pruned.prs), 100)
        self.assertEqual(pruned.entries, many_prs(numbers).entries)

    def test_REVIEW_HARDEN_AC06_saved_store_meets_the_limit(self) -> None:
        gh = FakeGitHub()
        numbers = list(range(1, 106))
        self.assertTrue(StoreRepo(gh, REF).save(many_prs(numbers), None, pr=3))
        saved, _ = StoreRepo(gh, REF).load()
        self.assertEqual(set(saved.prs), expected_prs(numbers, 3))
        self.assertEqual(set(saved.entries), {"a", "b", "c", "d"})

    def test_REVIEW_HARDEN_AC06_merge_retry_also_meets_the_limit(self) -> None:
        gh = FakeGitHub()
        base = many_prs(range(1, 51))
        repo = StoreRepo(gh, REF)
        self.assertTrue(repo.save(base, None))
        parent = gh.refs[REF]
        theirs = many_prs(range(1, 111))
        self.assertTrue(repo.save(theirs, parent, base=base))
        ours = Store(base.entries, {**base.prs, 5: PrState("5" * 40, "key")})
        self.assertTrue(repo.save(ours, parent, base=base, pr=5))
        saved, _ = repo.load()
        self.assertEqual(set(saved.prs), expected_prs(range(1, 111), 5))
        self.assertEqual(saved.prs[5], PrState("5" * 40, "key"))

    def test_REVIEW_HARDEN_AC06_100_or_fewer_states_all_kept(self) -> None:
        for count in (1, 100):
            with self.subTest(count=count):
                gh = FakeGitHub()
                numbers = list(range(1, count + 1))
                StoreRepo(gh, REF).save(many_prs(numbers), None, pr=1)
                saved, _ = StoreRepo(gh, REF).load()
                self.assertEqual(set(saved.prs), set(numbers))


class PruneRunTest(RunCase):
    def seed_store(self, gh: FakeGitHub, seeded: Store) -> FakeGitHub:
        commit = FakeGitHub.create_commit(gh, None, "store.json", seeded.to_json().encode(), "s")
        FakeGitHub.set_ref(gh, REF, commit, create=True)
        gh.writes.clear()
        return gh

    def test_REVIEW_HARDEN_AC06_partial_run_keeps_old_state_and_prunes(self) -> None:
        numbers = list(range(1, 106))
        seeded = many_prs(numbers)
        seeded.prs[7] = PrState(OLD_SHA, OLD_KEY)
        gh = self.seed_store(FakeGitHub(), seeded)

        def failing(_client: LlmClient) -> noise.Ask:
            def ask(_ac: str) -> noise.Review:
                raise LlmError(500, None)

            return ask

        result = self.run_action(self.shop, input_env(), github=gh, reviewer=failing)
        self.assert_partial_heads(result.summary)
        saved, _ = StoreRepo(gh, REF).load()
        self.assertEqual(set(saved.prs), expected_prs(numbers, 7))
        self.assertEqual(saved.prs[7], PrState(OLD_SHA, OLD_KEY))

    def test_REVIEW_HARDEN_AC06_pruned_pr_reviewed_in_full_and_settled_stays(self) -> None:
        first = self.run_action(
            self.shop, input_env(), github=self.seed_store(FakeGitHub(), Store({}, {}))
        )
        found, _ = StoreRepo(first.github, REF).load()
        (fp,) = found.entries
        waived = dataclasses.replace(found.entries[fp], status="waived", reason="ok")
        pruned = Store({fp: waived}, {n: PrState(f"{n:040d}", "") for n in range(200, 300)})
        gh = self.seed_store(FakeGitHub(), pruned)
        calls: list[str] = []

        def review_one(ac: str) -> list[Finding]:
            calls.append(ac)
            return []

        result = self.run_action(self.shop, input_env(), github=gh, review_one=review_one)
        self.assertEqual(sorted(calls), [ac_id("SHOP", 1), ac_id("SHOP", 2)])
        self.assertEqual(result.outputs["findings-count"], "0")
        saved, _ = StoreRepo(gh, REF).load()
        self.assertEqual(saved.entries[fp].status, "waived")
        self.assertIn(7, saved.prs)
        self.assertEqual(len(saved.prs), 100)


# --- AC07: blobs in batches; a missing one is an error ---------------------


class BlobRunner:
    """A bytes runner for `git cat-file --batch-check` and `--batch`."""

    def __init__(self, blobs: Mapping[str, bytes], *, sizes: Mapping[str, int] | None = None):
        self.blobs = dict(blobs)
        self.sizes = dict(sizes or {})
        self.calls: list[tuple[list[str], list[str]]] = []

    def __call__(
        self, argv: Sequence[str], *, cwd: Path, timeout: float, stdin: bytes
    ) -> tuple[int, bytes]:
        shas = stdin.decode().split()
        self.calls.append((list(argv), shas))
        out = b""
        for sha in shas:
            if sha not in self.blobs:
                out += f"{sha} missing\n".encode()
                continue
            data = self.blobs[sha]
            size = self.sizes.get(sha, len(data))
            out += f"{sha} blob {size}\n".encode()
            if argv[-1] == "--batch":
                out += data + b"\n"
        return 0, out

    def batches(self) -> list[list[str]]:
        return [shas for argv, shas in self.calls if argv[-1] == "--batch"]


def sha_of(n: int) -> str:
    return f"{n:040x}"


class BlobBatchTest(unittest.TestCase):
    def git(self, runner: BlobRunner) -> Git:
        def refuse(*_a: Any, **_k: Any) -> Any:
            raise AssertionError("no text git call expected")

        return Git(Path("/repo"), runner=refuse, bytes_runner=runner)

    def test_REVIEW_HARDEN_AC07_batch_limit_is_64_mb(self) -> None:
        self.assertEqual(gitcmd.BLOB_BATCH_BYTES, 64 * 1024 * 1024)

    def test_REVIEW_HARDEN_AC07_batches_never_pass_the_limit(self) -> None:
        sizes = [40, 30, 30, 10, 100, 250, 5, 60]
        blobs = {sha_of(i): bytes([65 + i]) * size for i, size in enumerate(sizes)}
        runner = BlobRunner(blobs)
        with mock.patch.object(gitcmd, "BLOB_BATCH_BYTES", 100):
            got = list(self.git(runner).blobs(list(blobs)))
        self.assertEqual(got, list(blobs.values()))
        batches = runner.batches()
        self.assertGreater(len(batches), 1)
        self.assertEqual([sha for batch in batches for sha in batch], list(blobs))
        for batch in batches:
            total = sum(len(blobs[sha]) for sha in batch)
            self.assertTrue(total <= 100 or len(batch) == 1, batch)

    def test_REVIEW_HARDEN_AC07_empty_tree_makes_no_call(self) -> None:
        runner = BlobRunner({})
        self.assertEqual(list(self.git(runner).blobs([])), [])
        self.assertEqual(runner.calls, [])

    def test_REVIEW_HARDEN_AC07_missing_blob_is_a_review_error(self) -> None:
        missing = sha_of(99)
        runner = BlobRunner({sha_of(1): b"one"})
        with self.assertRaises(ReviewError) as caught:
            list(self.git(runner).blobs([sha_of(1), missing]))
        self.assertIn(missing, str(caught.exception))

    def test_REVIEW_HARDEN_AC07_bad_batch_header_is_a_review_error(self) -> None:
        class Liar(BlobRunner):
            def __call__(self, argv: Sequence[str], **kw: Any) -> tuple[int, bytes]:
                code, out = super().__call__(argv, **kw)
                if argv[-1] == "--batch":
                    return code, out.replace(b" blob ", b" tree ", 1)
                return code, out

        runner = Liar({sha_of(1): b"one"})
        with self.assertRaises(ReviewError) as caught:
            list(self.git(runner).blobs([sha_of(1)]))
        self.assertIn(sha_of(1), str(caught.exception))

    def test_REVIEW_HARDEN_AC07_materialize_names_the_missing_object(self) -> None:
        class Tree(Git):
            def tree(self, sha: str) -> Iterator[tuple[str, str, str]]:
                yield "100644", sha_of(5), "src/gone.py"

        def refuse(*_a: Any, **_k: Any) -> Any:
            raise AssertionError("no text git call expected")

        git = Tree(Path("/repo"), runner=refuse, bytes_runner=BlobRunner({}))
        with tempfile.TemporaryDirectory() as tmp, self.assertRaises(ReviewError) as caught:
            materialize(git, SHA, Path(tmp) / "head")
        self.assertIn(sha_of(5), str(caught.exception))

    @unittest.skipIf(GIT_EXE is None, "git is not installed")
    def test_REVIEW_HARDEN_AC07_real_git_writes_equal_files(self) -> None:
        files = {f"src/f{i}.txt": bytes([97 + i]) * (30 + i) for i in range(6)}
        files["empty.txt"] = b""
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_repo(Path(tmp), {"README.md": b"base\n"}, files)
            dest = Path(tmp) / "out"
            with mock.patch.object(gitcmd, "BLOB_BATCH_BYTES", 64):
                materialize(Git(repo.work), repo.head_sha, dest)
            written = {
                p.relative_to(dest).as_posix(): p.read_bytes()
                for p in dest.rglob("*")
                if p.is_file()
            }
            self.assertEqual(written, files)


if __name__ == "__main__":
    unittest.main()
