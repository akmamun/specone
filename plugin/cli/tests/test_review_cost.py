"""Tests for REVIEW-COST: a cheaper review-fix loop with the same proof.

Tests run through `specone.cli.main`, so a missing `--fixes` option or field is
an assertion failure, not a load error.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import tempfile
import tomllib
import unittest
from collections.abc import Mapping
from pathlib import Path
from typing import Any
from unittest import mock

from specone import codex_agents
from tests.flow_support import json_out, spec_md, spec_rel, state_file, write_state
from tests.git_support import git, git_env
from tests.schema_check import check, load_schema
from tests.support import rmtree_force, run_cli
from tests.test_approve import path_to
from tests.test_findings import AC1, SPEC, FindingsCase

REPO = Path(__file__).resolve().parents[3]


def failing_git(marker: str) -> Any:
    """Patches `specone.secrets.git` so a call with `marker` in its args fails (None)."""
    from specone import secrets

    real = secrets.git

    def fake(root: Any, *args: str, **kwargs: Any) -> Any:
        if marker in args:
            return None
        return real(root, *args, **kwargs)

    return mock.patch.object(secrets, "git", fake)


class FixScopeCase(FindingsCase):
    """A git project with task commits and a stored task review."""

    def setUp(self) -> None:
        super().setUp()
        self.enterContext(mock.patch.dict(os.environ, git_env(), clear=True))
        self.inputs_dir = Path(self.enterContext(tempfile.TemporaryDirectory()))
        git(self.root, "init", "-q", "-b", "main")

    def commit(self, message: str, files: dict[str, str]) -> str:
        """Writes and commits only the given files; returns the new commit."""
        for rel, text in files.items():
            (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.root / rel).write_text(text, encoding="utf-8")
        git(self.root, "add", "--", *files)
        git(self.root, "commit", "-q", "-m", message)
        return git(self.root, "rev-parse", "HEAD").strip()

    def review_task(self, task: str) -> None:
        """Records an empty task review at HEAD (stores `task_reviews.<task>`)."""
        self.inputs += 1
        path = self.inputs_dir / f"input{self.inputs}.json"
        path.write_text("[]", encoding="utf-8")
        argv = ["findings", "add", SPEC, "--lens", "task", "--task", task, "--input", str(path)]
        code, payload = json_out([*argv, "--root", str(self.root)])
        self.assertEqual(code, 0, payload)

    def set_task_review(self, task: str, commit: str) -> None:
        """Overwrites the stored `task_reviews.<task>` in review.sarif."""
        data = json.loads(self.sarif.read_text(encoding="utf-8"))
        last = data["runs"][0]["properties"]["last_review"]
        last["task_reviews"][task] = commit
        self.sarif.write_text(json.dumps(data), encoding="utf-8")

    def scope(self, *args: str) -> tuple[int, dict[str, Any]]:
        """Runs `specone findings scope DEMO ... --json`."""
        return json_out(["findings", "scope", SPEC, *args, "--root", str(self.root)])

    def first_build(self) -> str:
        """Base, two task 1.1 commits, then a task 1.1 review; returns the base."""
        base = self.commit("base", {"README.md": "x\n"})
        self.commit(
            f"test({SPEC}): failing tests for {AC1}\n\nTask: 1.1",
            {"tests/test_a.py": "def test_a(): ...\n"},
        )
        self.commit(f"feat({SPEC}): add a\n\nTask: 1.1", {"src/a.py": "a = 1\n"})
        self.review_task("1.1")
        return base

    def diff_text(self, payload: dict[str, Any]) -> str:
        """Reads the payload's diff file."""
        return (self.root / str(payload["diff_file"])).read_text(encoding="utf-8")


class FixCommitsAC01Test(FixScopeCase):
    """REVIEW-COST-AC01: `--task N --fixes` reads only task N's fix commits."""

    def test_REVIEW_COST_AC01_fix_commits_only(self) -> None:
        # REVIEW-COST-AC01: base, end, base_from, diff and changed_files.
        self.first_build()
        reviewed = git(self.root, "rev-parse", "HEAD").strip()
        self.commit(
            f"feat({SPEC}): add b\n\nTask: 1.2",
            {"src/b.py": "b_other_task = 1\n"},
        )
        self.commit(f"fix({SPEC}): fix a\n\nTask: 1.1", {"src/a.py": "a = 2\n"})
        newest = self.commit(
            f"fix({SPEC}): add c\n\nTask: 1.1",
            {"src/c.py": "c_fix = 1\n", "AGENTS.md": "init file\n"},
        )
        code, payload = self.scope("--task", "1.1", "--fixes")
        self.assertEqual(code, 0, payload)
        self.assertEqual(payload["task"], "1.1")
        self.assertEqual(payload["base"], reviewed)
        self.assertEqual(payload["end"], newest)
        self.assertEqual(payload["base_from"], "task:1.1:fixes")
        self.assertNotIn("fix_scope_fallback", payload)
        # AGENTS.md is left out as in CLI-FINDINGS-AC05.
        self.assertEqual(payload["changed_files"], ["src/a.py", "src/c.py"])
        self.assertEqual(payload["diff_file"], f".specone/state/{SPEC}.task-1.1.review.diff")
        diff = self.diff_text(payload)
        self.assertIn("+a = 2", diff)
        self.assertIn("+c_fix = 1", diff)
        self.assertNotIn("b_other_task", diff)
        self.assertNotIn("tests/test_a.py", diff)
        self.assertNotIn("init file", diff)
        # Each commit against its own parent, oldest first.
        self.assertLess(diff.index("+a = 2"), diff.index("+c_fix = 1"))

    def test_REVIEW_COST_AC01_moved_file_shows_both_paths(self) -> None:
        # REVIEW-COST-AC01: a fix commit that moves a file lists both paths and
        # shows a line dropped on the way, whatever `diff.renames` is.
        self.commit("base", {"README.md": "x\n"})
        body = "".join(f"line_{n} = {n}\n" for n in range(30))
        self.commit(f"feat({SPEC}): a\n\nTask: 1.1", {"src/old.py": body + "check_admin()\n"})
        self.review_task("1.1")
        git(self.root, "mv", "src/old.py", "src/new.py")
        self.commit(f"fix({SPEC}): move\n\nTask: 1.1", {"src/new.py": body})
        for value in ("unset", "false", "true", "copies"):
            if value != "unset":
                git(self.root, "config", "diff.renames", value)
            with self.subTest(renames=value):
                code, payload = self.scope("--task", "1.1", "--fixes")
                self.assertEqual(code, 0, payload)
                self.assertEqual(payload["base_from"], "task:1.1:fixes")
                self.assertEqual(payload["changed_files"], ["src/new.py", "src/old.py"])
                self.assertIn("-check_admin()", self.diff_text(payload))


class FallbackAC02Test(FixScopeCase):
    """REVIEW-COST-AC02: the narrow scope falls back to the whole task."""

    def assert_fallback(self) -> str:
        """Checks `--fixes` equals `--task` plus a fallback code; returns the code."""
        code, plain = self.scope("--task", "1.1")
        self.assertEqual(code, 0, plain)
        self.assertNotIn("fix_scope_fallback", plain)
        plain_diff = self.diff_text(plain)
        code, payload = self.scope("--task", "1.1", "--fixes")
        self.assertEqual(code, 0, payload)
        fallback = payload.pop("fix_scope_fallback", None)
        self.assertIsInstance(fallback, dict, payload)
        reason = fallback.get("code") if isinstance(fallback, dict) else None
        self.assertIsInstance(reason, str)
        self.assertTrue(reason)
        self.assertEqual(payload["base_from"], "task:1.1")
        self.assertEqual(payload, plain)
        self.assertEqual(self.diff_text(payload), plain_diff)
        return str(reason)

    def test_REVIEW_COST_AC02_each_case_falls_back_with_its_own_code(self) -> None:
        # REVIEW-COST-AC02: no review, not a commit, not an ancestor, no later
        # task commit, a merge commit; each gives the whole task and a code.
        codes: dict[str, str] = {}
        base = self.commit("base", {"README.md": "x\n"})
        self.commit(f"feat({SPEC}): add a\n\nTask: 1.1", {"src/a.py": "a = 1\n"})
        codes["missing"] = self.assert_fallback()
        self.review_task("1.1")
        self.commit(f"feat({SPEC}): add b\n\nTask: 1.2", {"src/b.py": "b = 1\n"})
        codes["no_commits"] = self.assert_fallback()
        self.set_task_review("1.1", "0" * 40)
        codes["not_commit"] = self.assert_fallback()
        git(self.root, "checkout", "-q", "-b", "side", base)
        side = self.commit("side work", {"side.txt": "s\n"})
        git(self.root, "checkout", "-q", "main")
        self.set_task_review("1.1", side)
        codes["not_ancestor"] = self.assert_fallback()
        reviewed = git(self.root, "rev-parse", "HEAD").strip()
        self.set_task_review("1.1", reviewed)
        git(self.root, "checkout", "-q", "-b", "fixbranch")
        self.commit(f"fix({SPEC}): fix a\n\nTask: 1.1", {"src/a.py": "a = 2\n"})
        git(self.root, "checkout", "-q", "main")
        self.commit("main work", {"main.txt": "m\n"})
        git(
            self.root,
            "merge",
            "-q",
            "--no-ff",
            "-m",
            f"fix({SPEC}): merge fix\n\nTask: 1.1",
            "fixbranch",
        )
        codes["merge"] = self.assert_fallback()
        self.assertEqual(len(set(codes.values())), len(codes), codes)

    def test_REVIEW_COST_AC02_text_output_names_whole_task(self) -> None:
        # REVIEW-COST-AC02: the text output says the whole task was reviewed and why.
        self.commit("base", {"README.md": "x\n"})
        self.commit(f"feat({SPEC}): add a\n\nTask: 1.1", {"src/a.py": "a = 1\n"})
        code, _payload = self.scope("--task", "1.1", "--fixes")
        self.assertEqual(code, 0)
        code, out, err = run_cli(
            ["findings", "scope", SPEC, "--task", "1.1", "--fixes", "--root", str(self.root)]
        )
        self.assertEqual(code, 0, err)
        text = " ".join((out + err).lower().split())
        self.assertIn("whole task", text)
        _code, plain_out, plain_err = run_cli(
            ["findings", "scope", SPEC, "--task", "1.1", "--root", str(self.root)]
        )
        self.assertNotIn("whole task", " ".join((plain_out + plain_err).lower().split()))

    def test_REVIEW_COST_AC02_fixes_usage_errors(self) -> None:
        # REVIEW-COST-AC02: --fixes needs --task and refuses --base and --full.
        base = self.first_build()
        code, payload = self.scope("--task", "1.1", "--fixes")
        self.assertEqual(code, 0, payload)
        bad = (
            ("--fixes",),
            ("--task", "1.1", "--fixes", "--base", base),
            ("--task", "1.1", "--fixes", "--full"),
        )
        for args in bad:
            with self.subTest(args=args):
                code, _out, _err = run_cli(
                    ["findings", "scope", SPEC, *args, "--root", str(self.root)]
                )
                self.assertEqual(code, 2)

    def test_REVIEW_COST_AC02_failed_git_call_falls_back(self) -> None:
        # REVIEW-COST-AC02: a git call on the narrow path fails -> exactly the
        # `--task` output plus fix_scope_fallback code git_failed.
        self.first_build()
        self.commit(f"fix({SPEC}): fix a\n\nTask: 1.1", {"src/a.py": "a = 2\n"})
        code, plain = self.scope("--task", "1.1")
        self.assertEqual(code, 0, plain)
        plain_diff = self.diff_text(plain)
        with failing_git("--no-walk"):
            code, payload = self.scope("--task", "1.1", "--fixes")
        self.assertEqual(code, 0, payload)
        self.assertEqual(payload.pop("fix_scope_fallback", None), {"code": "git_failed"})
        self.assertEqual(payload, plain)
        self.assertEqual(self.diff_text(payload), plain_diff)

    def test_REVIEW_COST_AC02_docs_and_schema_describe_fixes(self) -> None:
        # REVIEW-COST-AC02: cli-json.md and the scope schema.
        schema = json.loads(
            (REPO / "docs/schemas/findings-scope-1.schema.json").read_text(encoding="utf-8")
        )
        self.assertIn("fix_scope_fallback", schema.get("properties", {}))
        self.assertNotIn("fix_scope_fallback", schema.get("required", []))
        self.assertIn("task:N:fixes", json.dumps(schema))
        docs = (REPO / "docs/cli-json.md").read_text(encoding="utf-8")
        rows = [line for line in docs.splitlines() if "`specone.findings-scope/1`" in line]
        self.assertTrue(rows)
        section = re.sub(r"\s+", " ", " ".join(rows))
        self.assertIn("fix_scope_fallback", section)
        self.assertIn("task:N:fixes", section)


TEST_CMD = "python3 -m unittest"
FIX_CONFIG = f'[[apps]]\nname = "app"\npath = "."\ntest = "{TEST_CMD}"\n'
METRICS_REL = spec_rel(SPEC, "metrics.json")


def fix_red_run(commit: str, **extra: Any) -> dict[str, Any]:
    """A red run of the app's test command at `commit` that failed on an assertion."""
    record: dict[str, Any] = {
        "phase": "red",
        "command": TEST_CMD,
        "command_sha256": hashlib.sha256(TEST_CMD.encode("utf-8")).hexdigest(),
        "cwd": ".",
        "exit_code": 1,
        "timed_out": False,
        "matched": True,
        "commit": commit,
        "dirty": False,
        "duration_s": 0.1,
        "started_at": "2026-12-28T00:00:00Z",
        "output_tail": "",
        "move_index": len(path_to("implementing")),
    }
    record.update(extra)
    return record


class FixcheckCase(FixScopeCase):
    """A git project in implementing, an app test command and a `<since>` commit."""

    def setUp(self) -> None:
        super().setUp()
        (self.root / ".specone/config.toml").write_text(FIX_CONFIG, encoding="utf-8")
        (self.root / spec_rel(SPEC)).write_text(spec_md(SPEC, app="app"), encoding="utf-8")
        write_state(self.root, SPEC, state="implementing", history=path_to("implementing"))
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "base")
        self.since = git(self.root, "rev-parse", "HEAD").strip()

    def reset(self) -> None:
        """Goes back to `<since>` with a clean tree."""
        git(self.root, "reset", "-q", "--hard", self.since)
        git(self.root, "clean", "-q", "-fd")

    def put_run(self, run: dict[str, Any], state: str = "implementing") -> None:
        """Writes the state file (uncommitted) with one red run."""
        write_state(self.root, SPEC, state=state, history=path_to(state), runs=[run])

    def make_test_commit(
        self, files: dict[str, str] | None = None, subject: str | None = None
    ) -> str:
        """Commits the small-fix test; returns the commit."""
        message = subject or f"test({SPEC}): failing test for F1"
        return self.commit(message, files or {"tests/test_fix.py": f"# {AC1}\n"})

    def fix(self, files: Mapping[str, str | bytes]) -> None:
        """Writes the uncommitted fix."""
        for rel, text in files.items():
            path = self.root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            if isinstance(text, bytes):
                path.write_bytes(text)
            else:
                path.write_text(text, encoding="utf-8")

    def good_proof(self) -> str:
        """A valid test commit and red run; returns the test commit."""
        commit = self.make_test_commit()
        self.put_run(fix_red_run(commit))
        return commit

    def fixcheck(self, since: str | None = None) -> tuple[int, dict[str, Any]]:
        """Runs `specone findings fixcheck DEMO --since <since> --json`."""
        argv = ["findings", "fixcheck", SPEC, "--since", since or self.since]
        code, out, err = run_cli([*argv, "--root", str(self.root), "--json"])
        try:
            payload = json.loads(out)
        except json.JSONDecodeError:
            self.fail(f"findings fixcheck gave no JSON (exit {code}): {err[-300:]!r}")
        self.assertIsInstance(payload, dict)
        return code, payload

    def assert_failed(self, payload: dict[str, Any], code: int) -> list[str]:
        """Checks exit 0, both flags false and a non-empty `reasons`; returns it."""
        self.assertEqual(code, 0, payload)
        self.assertIs(payload.get("proof_ok"), False, payload)
        self.assertIs(payload.get("fix_ok"), False, payload)
        reasons = payload.get("reasons")
        self.assertIsInstance(reasons, list, payload)
        self.assertTrue(reasons, payload)
        return list(reasons or [])

    def snapshot(self) -> tuple[str, dict[str, bytes]]:
        """Returns git status plus every file's bytes outside .git."""
        files = {
            str(p.relative_to(self.root)): p.read_bytes()
            for p in self.root.rglob("*")
            if p.is_file() and ".git" not in p.relative_to(self.root).parts
        }
        return git(self.root, "status", "--porcelain", "--untracked-files=all"), files


class FixcheckAC04Test(FixcheckCase):
    """REVIEW-COST-AC04: `findings fixcheck` checks a small fix's proof order and size."""

    def test_REVIEW_COST_AC04_valid_proof_and_small_fix_pass_and_change_nothing(self) -> None:
        # REVIEW-COST-AC04: every rule holds -> proof_ok and fix_ok true, no
        # reasons, the schema matches, and the command changes no file.
        self.good_proof()
        self.fix({"src/app.py": "x = 2\n" + "x = 1\n" * 59})  # 1 added + 1 deleted
        before = self.snapshot()
        code, payload = self.fixcheck()
        self.assertEqual(code, 0, payload)
        self.assertIs(payload.get("proof_ok"), True, payload)
        self.assertIs(payload.get("fix_ok"), True, payload)
        self.assertEqual(payload.get("reasons"), [], payload)
        self.assertEqual(payload.get("schema"), "specone.findings-fixcheck/1")
        try:
            schema = load_schema("findings-fixcheck-1")
        except FileNotFoundError:
            self.fail("docs/schemas/findings-fixcheck-1.schema.json missing")
        self.assertEqual(check(payload, schema), [], payload)
        self.assertEqual(self.snapshot(), before)

    def test_REVIEW_COST_AC04_fix_at_the_limits_passes(self) -> None:
        # REVIEW-COST-AC04: 2 other files and 40 changed lines in all (one file
        # untracked) is still small; state.json and metrics.json do not count.
        self.good_proof()
        self.fix(
            {
                "src/db.py": "x = 1\n" * 41 + "y = 2\n" * 19,  # 19 added + 19 deleted
                "src/new_fix.py": "z = 1\nz = 2\n",  # untracked: 2 added
                METRICS_REL: json.dumps({"tokens": 1}) + "\n",
            }
        )
        code, payload = self.fixcheck()
        self.assertEqual(code, 0, payload)
        self.assertIs(payload.get("proof_ok"), True, payload)
        self.assertIs(payload.get("fix_ok"), True, payload)

    def test_REVIEW_COST_AC04_each_broken_proof_rule_fails(self) -> None:
        # REVIEW-COST-AC04: each failed proof rule gives exit 0, proof_ok and
        # fix_ok false, and its own reason code; the fix itself is small.
        def two_commits() -> None:
            commit = self.make_test_commit()
            self.commit(f"test({SPEC}): more\n", {"tests/test_more.py": "# more\n"})
            self.put_run(fix_red_run(commit))

        def merge() -> str:
            # One merge commit after <since>: its first parent is not <since>.
            git(self.root, "checkout", "-q", "-b", "side")
            side = self.make_test_commit()
            git(self.root, "checkout", "-q", "main")
            git(self.root, "merge", "-q", "--no-ff", "-m", f"test({SPEC}): merge", "side")
            git(self.root, "branch", "-q", "-D", "side")
            self.put_run(fix_red_run(git(self.root, "rev-parse", "HEAD").strip()))
            return side

        def red(**extra: Any) -> Any:
            return lambda: self.put_run(fix_red_run(self.make_test_commit(), **extra))

        def commit_with(files: dict[str, str], subject: str | None = None) -> Any:
            return lambda: self.put_run(fix_red_run(self.make_test_commit(files, subject)))

        def other_commit_run() -> None:
            self.make_test_commit()
            self.put_run(fix_red_run(self.since))

        other_cmd = "pytest -x"
        cases: dict[str, tuple[Any, tuple[str, ...]]] = {
            "no_commit": (lambda: None, ("commit_count",)),
            "two_commits": (two_commits, ("commit_count",)),
            "merge": (merge, ("merge_commit", "parent_not_since")),
            "subject": (
                commit_with({"tests/test_fix.py": "# t\n"}, f"feat({SPEC}): add test"),
                ("subject",),
            ),
            "two_test_files": (
                commit_with({"tests/test_fix.py": "# t\n", "tests/test_b.py": "# b\n"}),
                ("test_files",),
            ),
            "no_test_file": (commit_with({"src/app.py": "x = 3\n"}), ("test_files",)),
            "src_in_commit": (
                commit_with({"tests/test_fix.py": "# t\n", "src/app.py": "x = 3\n"}),
                ("other_files_in_commit",),
            ),
            "run_other_commit": (other_commit_run, ("run_commit",)),
            "run_dirty": (red(dirty=True), ("run_dirty",)),
            "other_cmd": (
                red(
                    command=other_cmd,
                    command_sha256=hashlib.sha256(other_cmd.encode("utf-8")).hexdigest(),
                ),
                ("run_command",),
            ),
            "exit_127": (red(exit_code=127), ("run_exit_code",)),
            "exit_0": (red(exit_code=0, matched=False), ("run_exit_code",)),
            "collection_error": (red(collection_error=True), ("run_collection_error",)),
            "timed_out": (red(timed_out=True), ("run_timed_out",)),
            "no_red_run": (red(phase="green", exit_code=0), ("no_red_run",)),
        }
        for name, (build, expected) in cases.items():
            with self.subTest(case=name):
                self.reset()
                since = build()
                self.fix({"src/new_fix.py": "x = 2\n"})  # small: fix size is not the cause
                code, payload = self.fixcheck(since)
                reasons = self.assert_failed(payload, code)
                for reason in expected:
                    self.assertIn(reason, reasons, payload)

    def test_REVIEW_COST_AC04_not_implementing_and_unreadable_state_fail_closed(self) -> None:
        # REVIEW-COST-AC04: a spec not in implementing is `not_implementing`;
        # an unreadable state file also exits 0 with both flags false.
        commit = self.make_test_commit()
        self.put_run(fix_red_run(commit), state="reviewing")
        self.fix({"src/app.py": "x = 2\n" * 60})
        code, payload = self.fixcheck()
        self.assertIn("not_implementing", self.assert_failed(payload, code))
        state_file(self.root, SPEC).write_text("{not json", encoding="utf-8")
        code, payload = self.fixcheck()
        self.assert_failed(payload, code)

    def test_REVIEW_COST_AC04_fix_too_big_or_touching_tests_fails_fix_only(self) -> None:
        # REVIEW-COST-AC04: proof_ok true, fix_ok false for a test file, 3 other
        # files (one untracked), more than 40 lines, or a binary file.
        cases: dict[str, tuple[dict[str, str | bytes], str]] = {
            "test_file": (
                {"src/app.py": "x = 2\n", "tests/test_fix.py": "# changed\n"},
                "fix_test_file",
            ),
            "untracked_test": (
                {"src/app.py": "x = 1\n" * 59, "tests/test_new.py": "# new\n"},
                "fix_test_file",
            ),
            "three_files": (
                {
                    "src/app.py": "x = 1\n" * 59,
                    "src/db.py": "x = 1\n" * 59,
                    "src/third.py": "t = 1\n",
                },
                "fix_files",
            ),
            "too_many_lines": ({"src/app.py": "y = 2\n" * 21 + "x = 1\n" * 39}, "fix_lines"),
            "binary": ({"src/blob.bin": b"\x00\x01\x02\xff"}, "fix_binary"),
        }
        for name, (files, expected) in cases.items():
            with self.subTest(case=name):
                self.reset()
                self.good_proof()
                self.fix(files)
                code, payload = self.fixcheck()
                self.assertEqual(code, 0, payload)
                self.assertIs(payload.get("proof_ok"), True, payload)
                self.assertIs(payload.get("fix_ok"), False, payload)
                self.assertIn(expected, payload.get("reasons") or [], payload)

    def test_REVIEW_COST_AC04_failed_git_call_fails_closed(self) -> None:
        # REVIEW-COST-AC04: a failed git call (the fix's diff or untracked list)
        # exits 0 with proof_ok and fix_ok false and git_failed in reasons.
        for marker in ("--numstat", "--others"):
            with self.subTest(git=marker):
                self.reset()
                self.good_proof()
                self.fix({"src/new_fix.py": "x = 2\n"})
                with failing_git(marker):
                    code, payload = self.fixcheck()
                self.assertIn("git_failed", self.assert_failed(payload, code))

    def test_REVIEW_COST_AC04_red_run_of_spec_test_command_fails(self) -> None:
        # REVIEW-COST-AC04: the red run must use the app's configured test
        # command; the spec's own front-matter `test` does not count.
        spec_cmd = "pytest -q"
        text = spec_md(SPEC, app="app").replace(
            "owner: tester\n", f"owner: tester\ntest: {spec_cmd}\n"
        )
        (self.root / spec_rel(SPEC)).write_text(text, encoding="utf-8")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "--amend", "--no-edit")
        self.since = git(self.root, "rev-parse", "HEAD").strip()
        commit = self.make_test_commit()
        sha = hashlib.sha256(spec_cmd.encode("utf-8")).hexdigest()
        self.put_run(fix_red_run(commit, command=spec_cmd, command_sha256=sha))
        self.fix({"src/new_fix.py": "x = 2\n"})
        code, payload = self.fixcheck()
        self.assertIn("run_command", self.assert_failed(payload, code))

    def test_REVIEW_COST_AC04_newest_red_run_overall_is_checked(self) -> None:
        # REVIEW-COST-AC04: the spec's newest red run must match the commit; an
        # older matching red run does not save it.
        commit = self.make_test_commit()
        newer = fix_red_run(self.since, started_at="2026-12-28T01:00:00Z")
        newer.pop("move_index")
        write_state(
            self.root,
            SPEC,
            state="implementing",
            history=path_to("implementing"),
            runs=[fix_red_run(commit), newer],
        )
        self.fix({"src/new_fix.py": "x = 2\n"})
        code, payload = self.fixcheck()
        self.assertIn("run_commit", self.assert_failed(payload, code))

    def project_in_subfolder(self) -> Path:
        """Moves the project to `proj/` of a new repo with `outside/lib.py`; returns the repo."""
        repo = self.root
        rmtree_force(repo / ".git")
        proj = repo / "proj"
        proj.mkdir()
        for child in list(repo.iterdir()):
            if child != proj:
                shutil.move(str(child), str(proj / child.name))
        (repo / "outside").mkdir()
        (repo / "outside/lib.py").write_text("x = 1\n" * 60, encoding="utf-8")
        git(repo, "init", "-q", "-b", "main")
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "base")
        self.root = proj
        self.since = git(repo, "rev-parse", "HEAD").strip()
        return repo

    def test_REVIEW_COST_AC04_fix_outside_project_folder_counts(self) -> None:
        # REVIEW-COST-AC04: with the project in a subfolder of its git repo, a
        # change outside the project folder counts toward files and lines; the
        # spec folder's state.json and metrics.json still do not count.
        repo = self.project_in_subfolder()
        small = {"src/app.py": "x = 2\n" + "x = 1\n" * 59}  # 1 added + 1 deleted
        cases: dict[str, tuple[dict[str, str], str | None]] = {
            "counted_but_small": (
                {**small, "../outside/new1.py": "n = 1\n", METRICS_REL: '{"tokens": 1}\n'},
                None,
            ),
            "outside_lines": (
                {**small, "../outside/lib.py": "y = 2\n" * 21 + "x = 1\n" * 39},
                "fix_lines",
            ),
            "outside_files": (
                {**small, "../outside/new1.py": "n = 1\n", "../outside/new2.py": "n = 2\n"},
                "fix_files",
            ),
        }
        for name, (files, expected) in cases.items():
            with self.subTest(case=name):
                git(repo, "reset", "-q", "--hard", self.since)
                git(repo, "clean", "-q", "-fd")
                self.good_proof()
                self.fix(files)
                code, payload = self.fixcheck()
                self.assertEqual(code, 0, payload)
                self.assertIs(payload.get("proof_ok"), True, payload)
                if expected is None:
                    self.assertIs(payload.get("fix_ok"), True, payload)
                else:
                    self.assertIs(payload.get("fix_ok"), False, payload)
                    self.assertIn(expected, payload.get("reasons") or [], payload)

    def test_REVIEW_COST_AC04_test_commit_outside_project_folder_fails_proof(self) -> None:
        # REVIEW-COST-AC04 (F15): with the project in a subfolder of its git
        # repo, a test commit that also changes a file outside the project
        # folder breaks "exactly one test file, otherwise only state.json or
        # metrics.json": proof_ok false with `other_files_in_commit`.
        self.project_in_subfolder()
        commit = self.make_test_commit(
            {"tests/test_fix.py": f"# {AC1}\n", "../outside/x.py": "x = 2\n"}
        )
        self.put_run(fix_red_run(commit))
        self.fix({"src/new_fix.py": "x = 2\n"})  # small: fix size is not the cause
        code, payload = self.fixcheck()
        self.assertIn("other_files_in_commit", self.assert_failed(payload, code))

    def test_REVIEW_COST_AC04_unknown_spec_or_bad_since_exits_1(self) -> None:
        # REVIEW-COST-AC04: an unknown spec ID or a since git does not accept
        # as a commit exits 1 with an error and no check.
        self.good_proof()
        runs = (
            ["findings", "fixcheck", "NOPE", "--since", self.since],
            ["findings", "fixcheck", SPEC, "--since", "not-a-commit"],
            ["findings", "fixcheck", SPEC, "--since", "0" * 40],
        )
        for argv in runs:
            with self.subTest(argv=argv):
                code, out, _err = run_cli([*argv, "--root", str(self.root), "--json"])
                self.assertEqual(code, 1, out)
                self.assertNotIn("proof_ok", out)

    def test_REVIEW_COST_AC04_docs_describe_fixcheck(self) -> None:
        # REVIEW-COST-AC04: cli-json.md and the new schema describe the output.
        path = REPO / "docs/schemas/findings-fixcheck-1.schema.json"
        self.assertTrue(path.is_file(), "findings-fixcheck-1 schema missing")
        schema = json.loads(path.read_text(encoding="utf-8"))
        for key in ("proof_ok", "fix_ok", "reasons"):
            self.assertIn(key, schema.get("properties", {}))
        docs = re.sub(r"\s+", " ", (REPO / "docs/cli-json.md").read_text(encoding="utf-8"))
        self.assertIn("specone.findings-fixcheck/1", docs)
        self.assertIn("findings fixcheck", docs)


# REVIEW-COST-AC03, AC05, AC06: skill and agent text, checked by meaning in
# every copy (the plugin file and the portable copy `make skills` writes).

PORTABLE_SKILLS = REPO / "plugin/cli/src/specone/templates/skills"
FULL_LANE_COPIES = (
    REPO / "plugin/skills/implement/full-lane.md",
    PORTABLE_SKILLS / "specone-implement/full-lane.md",
)
WHEN_STUCK_COPIES = (
    REPO / "plugin/skills/implement/when-stuck.md",
    PORTABLE_SKILLS / "specone-implement/when-stuck.md",
)
IMPLEMENTER_COPIES = (
    REPO / "plugin/agents/implementer.md",
    PORTABLE_SKILLS / "specone-implement/references/implementer.md",
)
COMPLIANCE_COPIES = (
    REPO / "plugin/agents/reviewer-spec-compliance.md",
    PORTABLE_SKILLS / "specone-review/references/reviewer-spec-compliance.md",
    PORTABLE_SKILLS / "specone-verify/references/reviewer-spec-compliance.md",
)
TASK_N = r"--task (?:<n>|n|<task>)"


def flat_text(text: str) -> str:
    """Lowercases and drops backticks, bold marks and layout whitespace."""
    return " ".join(text.replace("`", "").replace("**", "").lower().split())


def read_flat(path: Path) -> str:
    """Reads one copy flattened; a missing copy fails the test."""
    if not path.is_file():
        raise AssertionError(f"{path} missing")
    return flat_text(path.read_text(encoding="utf-8"))


def heading_section(path: Path, heading: str) -> str:
    """Returns the flattened `## <heading>` section of a file, up to the next `## `."""
    if not path.is_file():
        raise AssertionError(f"{path} missing")
    raw = path.read_text(encoding="utf-8")
    match = re.search(rf"^## {re.escape(heading)}[^\n]*\n(.*?)(?=^## |\Z)", raw, re.M | re.S)
    if match is None:
        raise AssertionError(f"{path}: no '## {heading}' section")
    return flat_text(match.group(1))


class FixTextCase:
    """Assertion helpers for meaning checks on flattened text."""

    def assert_has(self: Any, text: str, pattern: str, path: Path, what: str) -> None:
        self.assertIsNotNone(re.search(pattern, text), f"{path}: {what}")


class TaskRereviewTextAC03Test(FixTextCase, unittest.TestCase):
    """REVIEW-COST-AC03: the task review loop re-reviews only the fix commits."""

    def test_REVIEW_COST_AC03_rereview_runs_fixes_scope_with_open_findings(self) -> None:
        # REVIEW-COST-AC03: the re-review after a fix runs `--task N --fixes`
        # and gives its diff_file plus task N's open findings (id, file, line,
        # summary from open_findings); the first review keeps `--task N`.
        for path in FULL_LANE_COPIES:
            with self.subTest(path=str(path)):
                text = read_flat(path)
                self.assert_has(
                    text, rf"findings scope <id> {TASK_N} --fixes --json", path, "no --fixes scope"
                )
                self.assert_has(
                    text, rf"findings scope <id> {TASK_N} --json", path, "first review lost --task"
                )
                start = text.find("--fixes")
                near = text[max(0, start - 600) : start + 900]
                self.assertIn("open_findings", near, f"{path}: re-review gets no open_findings")
                self.assertIn("diff_file", near, f"{path}: re-review gets no diff_file")
                for field in ("id", "file", "line", "summary"):
                    self.assert_has(near, rf"\b{field}\b", path, f"open finding field {field}")
                self.assert_has(
                    near, r"first (task )?review|again|re-review", path, "no first vs again split"
                )

    def test_REVIEW_COST_AC03_empty_rereview_is_recorded_and_closes_changed_files(self) -> None:
        # REVIEW-COST-AC03: a re-review with nothing is recorded as [] with
        # `findings add <ID> --lens task --task N`; that closes the open
        # findings whose file changed, keeps the others, and no other pass runs.
        for path in FULL_LANE_COPIES:
            with self.subTest(path=str(path)):
                text = read_flat(path)
                self.assertIn("[]", text, f"{path}: an empty re-review is not recorded as []")
                self.assert_has(
                    text, rf"findings add <id> --lens task {TASK_N}", path, "no findings add"
                )
                self.assert_has(
                    text,
                    r"clos\w*[^.]{0,120}file[^.]{0,40}changed|changed file",
                    path,
                    "[] does not close findings whose file changed",
                )
                self.assert_has(
                    text,
                    r"(others?|rest)[^.]{0,60}(stay|keep|remain)s?[^.]{0,20}open"
                    r"|(stay|keep|remain)s?[^.]{0,40}open",
                    path,
                    "other findings not kept open",
                )
                self.assert_has(
                    text,
                    r"(no|never)[^.]{0,80}(pass|review|agent)[^.]{0,60}confirm",
                    path,
                    "skill may start another pass to confirm",
                )

    def test_REVIEW_COST_AC03_task_mode_rechecks_given_findings_with_same_as(self) -> None:
        # REVIEW-COST-AC03: the reviewer's task mode checks each given open
        # finding at its file and line, reads that file, and reports it again
        # with same_as while the problem is still there.
        for path in COMPLIANCE_COPIES:
            with self.subTest(path=str(path)):
                text = heading_section(path, "Task mode")
                self.assertIn("open finding", text, f"{path}: task mode ignores open findings")
                self.assertIn("same_as", text, f"{path}: task mode does not ask for same_as")
                self.assert_has(text, r"\bfile\b[^.]{0,20}\bline\b", path, "no file and line check")
                self.assert_has(text, r"\bread", path, "task mode does not read the file")
                self.assert_has(
                    text, r"still (there|present)|still shows", path, "no 'while still there' rule"
                )


class OpenFindingTaskAC03Test(FixScopeCase):
    """REVIEW-COST-AC03: scope `open_findings` items carry the finding's plan task."""

    def add_task(self, task: str, data: object) -> None:
        """Runs `findings add DEMO --lens task --task <task>` with JSON input."""
        self.inputs += 1
        path = self.inputs_dir / f"input{self.inputs}.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        argv = ["findings", "add", SPEC, "--lens", "task", "--task", task, "--input", str(path)]
        code, payload = json_out([*argv, "--root", str(self.root)])
        self.assertEqual(code, 0, payload)

    def test_REVIEW_COST_AC03_open_findings_carry_task(self) -> None:
        # REVIEW-COST-AC03: a task-lens finding's `task` is the plan task it was
        # recorded with; a finding of another lens has `task` null.
        from tests.test_findings import finding

        self.commit("base", {"README.md": "x\n"})
        self.commit(f"feat({SPEC}): add a\n\nTask: 1.1", {"src/a.py": "a = 1\n"})
        self.commit(f"feat({SPEC}): add b\n\nTask: 1.2", {"src/b.py": "b = 1\n"})
        self.add_task("1.1", [finding(lens="task", severity="major", slug="one-bug")])
        self.add_task(
            "1.2", [finding(lens="task", severity="major", slug="two-bug", file="src/app.py")]
        )
        code, payload = self.add("security", [finding(slug="end-bug", line=7)])
        self.assertEqual(code, 0, payload)
        code, payload = self.scope()
        self.assertEqual(code, 0, payload)
        by_slug = {f["slug"]: f for f in payload["open_findings"]}
        self.assertEqual(set(by_slug), {"one-bug", "two-bug", "end-bug"})
        for slug, task in (("one-bug", "1.1"), ("two-bug", "1.2"), ("end-bug", None)):
            with self.subTest(slug=slug):
                self.assertIn("task", by_slug[slug], f"{slug}: open_findings item has no task")
                self.assertEqual(by_slug[slug]["task"], task)
        self.assertEqual(check(payload, load_schema("findings-scope-1")), [])

    def test_REVIEW_COST_AC03_schema_and_docs_describe_open_finding_task(self) -> None:
        # REVIEW-COST-AC03: the scope schema has `task` (string or null) on
        # open_findings items, and cli-json.md names it.
        schema = json.loads(
            (REPO / "docs/schemas/findings-scope-1.schema.json").read_text(encoding="utf-8")
        )
        items = schema["properties"]["open_findings"]["items"]
        task = items.get("properties", {}).get("task")
        self.assertIsNotNone(task, "open_findings items have no task property")
        assert task is not None
        types = task.get("type")
        types = [types] if isinstance(types, str) else (types or [])
        self.assertEqual(set(types), {"string", "null"}, task)
        docs = (REPO / "docs/cli-json.md").read_text(encoding="utf-8")
        rows = [line for line in docs.splitlines() if "`specone.findings-scope/1`" in line]
        self.assertTrue(rows)
        section = flat_text(" ".join(rows))
        start = section.find("open_findings")
        self.assertNotEqual(start, -1)
        near = section[start : start + 400]
        self.assertRegex(near, r"\btask\b", "cli-json.md: open_findings item task not described")


class TaskOpenFindingsTextAC03Test(FixTextCase, unittest.TestCase):
    """REVIEW-COST-AC03: the re-reviewer gets only task N's open findings."""

    def test_REVIEW_COST_AC03_rereview_gets_open_findings_whose_task_is_n(self) -> None:
        # REVIEW-COST-AC03: task N's open findings are the `open_findings`
        # items whose `task` is N, not every task-lens finding.
        for path in FULL_LANE_COPIES:
            with self.subTest(path=str(path)):
                text = read_flat(path)
                start = text.find("--fixes")
                near = text[max(0, start - 600) : start + 1200]
                self.assert_has(
                    near,
                    r"open_findings[^.]{0,120}whose task is (n|<n>)"
                    r"|open_findings[^.]{0,120}task (field )?(is|equals|of) (n|<n>)"
                    r"|task (is|equals|=) (n|<n>)[^.]{0,120}open_findings",
                    path,
                    "re-reviewer not limited to open_findings whose task is N",
                )


def fix_mode(path: Path) -> str:
    """The flattened `## Fix mode` section of a when-stuck copy."""
    return heading_section(path, "Fix mode")


class SmallFixRouteTextAC05Test(FixTextCase, unittest.TestCase):
    """REVIEW-COST-AC05: fix mode's small-fix route and its fixcheck outcomes."""

    def test_REVIEW_COST_AC05_route_starts_one_small_fix_implementer_then_fixcheck(self) -> None:
        # REVIEW-COST-AC05: one blocker/major with file and ac, a behavior
        # change and no user's paths: record HEAD as <since>, start one fresh
        # implementer in small-fix mode with the spec ID, the finding (id, ac,
        # file, line, summary) and <since>, then run findings fixcheck.
        for path in WHEN_STUCK_COPIES:
            with self.subTest(path=str(path)):
                text = fix_mode(path)
                self.assert_has(text, r"small[- ]fix", path, "no small-fix route")
                self.assert_has(
                    text, r"head[^.]{0,40}<since>", path, "HEAD not recorded as <since>"
                )
                self.assert_has(
                    text, r"exactly one finding|one finding", path, "no one-finding rule"
                )
                self.assert_has(text, r"blocker or major|blocker/major", path, "no severity rule")
                self.assert_has(text, r"user'?s paths", path, "no user's paths rule")
                self.assert_has(text, r"fresh[^.]{0,40}implementer", path, "no fresh implementer")
                for field in ("id", "ac", "file", "line", "summary"):
                    self.assert_has(text, rf"\b{field}\b", path, f"finding field {field}")
                self.assert_has(
                    text, r"findings fixcheck <id> --since <since> --json", path, "no fixcheck run"
                )

    def test_REVIEW_COST_AC05_fixcheck_outcomes(self) -> None:
        # REVIEW-COST-AC05: fix_ok true commits `fix(<ID>): ...` then lint,
        # typecheck, green; proof_ok true and fix_ok false undoes the fix only,
        # keeps the test commit and red run, a fresh implementer fixes;
        # proof_ok false undoes the agent's commit and changes and runs
        # today's fix (fresh test-writer, red run, fresh implementer).
        for path in WHEN_STUCK_COPIES:
            with self.subTest(path=str(path)):
                text = fix_mode(path)
                self.assert_has(text, r"fix_ok true[^.]{0,120}fix\(<id>\):", path, "fix_ok commit")
                self.assert_has(
                    text, r"proof_ok true[^.]{0,20}(and )?fix_ok false", path, "no proof-only case"
                )
                self.assert_has(text, r"keep[^.]{0,40}test commit", path, "test commit not kept")
                self.assert_has(text, r"proof_ok false", path, "no proof_ok false case")
                self.assert_has(text, r"undo", path, "nothing is undone")
                self.assert_has(
                    text, r"never[^.]{0,30}user'?s paths", path, "may undo user's paths"
                )
                self.assert_has(text, r"test-writer", path, "fallback has no fresh test-writer")
                self.assert_has(text, r"red run", path, "fallback has no red run")

    def test_REVIEW_COST_AC05_blocked_still_runs_fixcheck_and_asks_nothing(self) -> None:
        # REVIEW-COST-AC05: a `blocked` small-fix implementer still gets
        # fixcheck and its result; no question is asked for it.
        for path in WHEN_STUCK_COPIES:
            with self.subTest(path=str(path)):
                text = fix_mode(path)
                start = text.find("blocked")
                self.assertGreaterEqual(start, 0, f"{path}: fix mode does not handle blocked")
                near = text[start : start + 500]
                self.assert_has(near, r"fixcheck", path, "blocked skips fixcheck")
                self.assert_has(
                    near,
                    r"(asks?|ask) no question|no question|never ask|without (a )?question",
                    path,
                    "blocked asks a question",
                )

    def test_REVIEW_COST_AC05_other_rounds_run_fix_mode_as_today(self) -> None:
        # REVIEW-COST-AC05: user's paths, more than one finding, a minor or nit,
        # no ac, no behavior change, a verify fix or a task review fix: fix
        # mode as today; the fresh re-reviewer runs after every fix.
        for path in WHEN_STUCK_COPIES:
            with self.subTest(path=str(path)):
                text = fix_mode(path)
                self.assert_has(text, r"more than one finding", path, "more than one finding")
                self.assert_has(text, r"\bminor\b[^.]{0,20}\bnit\b", path, "minor or nit")
                self.assert_has(text, r"no ac\b", path, "no ac")
                self.assert_has(text, r"verify fix", path, "verify fix")
                self.assert_has(text, r"task review fix|task-review fix", path, "task review fix")
                self.assert_has(text, r"as today", path, "other rounds not 'as today'")
                self.assert_has(
                    text,
                    r"re-?reviewer[^.]{0,40}after every fix|after every fix",
                    path,
                    "re-reviewer not after every fix",
                )


class SmallFixImplementerTextAC06Test(FixTextCase, unittest.TestCase):
    """REVIEW-COST-AC06: the implementer's small-fix mode writes the test first."""

    def test_REVIEW_COST_AC06_small_fix_writes_and_commits_test_then_red_then_fix(self) -> None:
        # REVIEW-COST-AC06: on "small fix": one failing test for the finding's
        # AC by test-writer steps 3 to 5; commit only it and state.json as
        # `test(<ID>): failing test for <finding id>`; run the red testrun;
        # only after an assertion failure write the fix, left uncommitted.
        for path in IMPLEMENTER_COPIES:
            with self.subTest(path=str(path)):
                text = read_flat(path)
                self.assert_has(text, r"small fix", path, "no small-fix mode")
                self.assert_has(text, r"one failing test", path, "no one failing test")
                self.assert_has(text, r"test-writer(\.md)?", path, "test rules not referenced")
                self.assert_has(text, r"steps? 3 to 5|steps? 3-5", path, "not steps 3 to 5")
                self.assert_has(
                    text, r"test\(<id>\): failing test for <finding id>", path, "commit subject"
                )
                self.assert_has(text, r"state\.json", path, "state.json not committed with it")
                self.assert_has(
                    text, r"specone testrun <id> --phase red --json", path, "no red testrun"
                )
                self.assert_has(text, r"assertion", path, "no assertion-failure condition")
                self.assert_has(text, r"uncommitted", path, "fix not left uncommitted")

    def test_REVIEW_COST_AC06_test_rules_file_has_a_path_that_resolves(self) -> None:
        # REVIEW-COST-AC06: an agent is not told where its own file is, so the
        # text names test-writer.md by its plugin path (filled in by Claude Code)
        # and by its path in the portable copies, which Codex roles use too.
        portable = "references/test-writer.md"
        codex = f".agents/skills/specone-implement/{portable}"
        texts = {str(path): read_flat(path) for path in IMPLEMENTER_COPIES}
        role = codex_agents._render("implementer", "implement")
        assert role is not None
        texts["codex role"] = flat_text(tomllib.loads(role)["developer_instructions"])
        for name, text in texts.items():
            with self.subTest(text=name):
                self.assertIn("${claude_plugin_root}/agents/test-writer.md", text)
                self.assertIn(codex, text)
                self.assertNotIn("next to this file", text)
        self.assertTrue((REPO / "plugin/agents/test-writer.md").is_file())
        self.assertTrue((PORTABLE_SKILLS / "specone-implement" / portable).is_file())

    def test_REVIEW_COST_AC06_no_test_change_after_red_and_normal_rule_kept(self) -> None:
        # REVIEW-COST-AC06: after the red run never change a test file; a test
        # that passes on red, or a red run that does not count, means return
        # blocked and write no fix; outside small-fix mode "never edit test
        # files" stays.
        for path in IMPLEMENTER_COPIES:
            with self.subTest(path=str(path)):
                text = read_flat(path)
                self.assert_has(
                    text,
                    r"after the red run[^.]{0,40}never (change|edit)[^.]{0,20}test file",
                    path,
                    "test files may change after red",
                )
                self.assert_has(text, r"passes on red", path, "no passes-on-red case")
                self.assert_has(
                    text, r"(does not|doesn't) count", path, "no red-run-does-not-count case"
                )
                self.assert_has(text, r"write no fix|no fix", path, "may write a fix when blocked")
                self.assertIn("never edit test files", text, f"{path}: normal rule removed")


LIST_START = "`.env`, `.env.*`, "
LIST_END = "the `[secrets] files` entries in `.specone/config.toml`"
LIST_SIZE = 837
TRIM_ROUTE = ("spec", "implement", "review", "verify", "done")


def secret_list(size: int) -> str:
    """A made-up secret-file list of exactly `size` bytes (ASCII)."""
    middle = size - len(LIST_START) - len(LIST_END)
    return LIST_START + ("`x.y`, " * size)[:middle] + LIST_END


def trim_counter(case: unittest.TestCase, name: str) -> Any:
    """Gets a size counter from tests.test_skill_trim, failing when it is missing."""
    from tests import test_skill_trim

    counter = getattr(test_skill_trim, name, None)
    if not callable(counter):
        case.fail(f"tests/test_skill_trim.py has no {name}()")
    return counter


class RouteCountCase(unittest.TestCase):
    """Synthetic skill files in a temp folder."""

    def setUp(self) -> None:
        self.dir = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def skill(self, text: str, name: str = "spec") -> Path:
        path = self.dir / name / "SKILL.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))
        return path

    def count(self, text: str) -> int:
        """Counts one synthetic SKILL.md with `skill_bytes(path)`."""
        counter = trim_counter(self, "skill_bytes")
        try:
            return int(counter(self.skill(text)))
        except TypeError:
            self.fail("skill_bytes(path) does not take a SKILL.md path")


class FixedListSizeAC07Test(RouteCountCase):
    def test_REVIEW_COST_AC07_list_counts_837_whatever_its_size(self) -> None:
        # REVIEW-COST-AC07: the list from `.env`, `.env.*`, to the first end
        # after it counts as 837 bytes; the rest counts byte for byte.
        head, tail = "# Skill\n\nNever read ", ";\nmore text é\n"
        rest = len((head + tail).encode("utf-8"))
        for size in (300, 2000):
            with self.subTest(size=size):
                self.assertEqual(self.count(head + secret_list(size) + tail), rest + LIST_SIZE)
        # The span ends at the first end text: a second one after it is counted.
        text = head + secret_list(1500) + " and again " + LIST_END + tail
        later = len((" and again " + LIST_END).encode("utf-8"))
        self.assertEqual(self.count(text), rest + LIST_SIZE + later)

    def test_REVIEW_COST_AC07_route_sums_the_five_counted_skills(self) -> None:
        # REVIEW-COST-AC07: route_bytes(skills_dir) sums the five route skills
        # with the list counted as 837.
        for name in TRIM_ROUTE:
            self.skill("intro " + secret_list(1200) + " outro\n", name)
        counter = trim_counter(self, "route_bytes")
        try:
            total = counter(self.dir)
        except TypeError:
            self.fail("route_bytes(skills_dir) does not take a skills folder")
        per_skill = len("intro  outro\n") + LIST_SIZE
        self.assertEqual(total, per_skill * len(TRIM_ROUTE))

    def test_REVIEW_COST_AC07_missing_repeated_or_open_list_counts_whole(self) -> None:
        # REVIEW-COST-AC07: no start, a start found twice, or no end after the
        # start means the file is counted whole (fail closed).
        cases = {
            "no start": "intro " + secret_list(1200).replace(LIST_START, "`.env` ") + " outro\n",
            "start twice": "a " + secret_list(1200) + " b " + secret_list(900) + " c\n",
            "no end": "intro " + LIST_END + " " + secret_list(1200).replace(LIST_END, "x") + "\n",
        }
        for label, text in cases.items():
            with self.subTest(case=label):
                self.assertEqual(self.count(text), len(text.encode("utf-8")))

    def test_REVIEW_COST_AC07_exact_837_counts_real_size_and_limits_kept(self) -> None:
        # REVIEW-COST-AC07: a list of exactly 837 bytes counts at its real size;
        # the SKILL-TRIM-AC01 limits do not change.
        text = "intro " + secret_list(LIST_SIZE) + " outro\n"
        self.assertEqual(self.count(text), len(text.encode("utf-8")))
        from tests import test_skill_trim

        self.assertEqual(test_skill_trim.V019_BYTES, 12693 + 16889 + 11721 + 12779 + 12832)
        self.assertEqual(test_skill_trim.TRIMMED_BYTES, 51741)

    def test_REVIEW_COST_AC07_failing_size_test_prints_sizes(self) -> None:
        # REVIEW-COST-AC07: a failing route size test prints the measured size,
        # the limit and each route skill's size.
        from tests import test_skill_trim

        sizes = {}
        for i, name in enumerate(TRIM_ROUTE):
            text = "x" * (20000 + i * 111) + "\n"
            self.skill(text, name)
            sizes[name] = len(text)
        measured = sum(sizes.values())
        limits = {
            "test_skill_trim_ac01_route_is_20_percent_smaller_than_v019": (
                test_skill_trim.V019_BYTES * 0.8
            ),
            "test_skill_trim_ac01_route_does_not_grow_more_than_10_percent": (
                test_skill_trim.TRIMMED_BYTES * 1.1
            ),
        }
        with mock.patch.object(test_skill_trim, "SKILLS", self.dir):
            for method, limit in limits.items():
                with self.subTest(test=method):
                    result = unittest.TestResult()
                    test_skill_trim.RouteSize(method).run(result)
                    self.assertEqual(len(result.failures), 1, "size test did not fail")
                    message = result.failures[0][1]
                    self.assertIn(str(measured), message, "measured size not printed")
                    self.assertIn(str(int(limit)), message, "limit not printed")
                    for name, size in sizes.items():
                        self.assertRegex(
                            message, rf"{name}\D{{1,5}}{size}\b", f"{name} size not printed"
                        )
