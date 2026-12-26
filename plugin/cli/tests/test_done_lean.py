"""Tests for running the spec's test only when needed at verify (spec: DONE-LEAN).

DONE-LEAN-AC02 (amends VERIFY-CHECK-AC02 and AC03): when the app sets
`check`, the done guard accepts a passing `green` or `verify` run of the
spec's front matter `test`, recorded with a clean tree at the current HEAD
commit, as the `test` proof. `specone testrun --phase verify --skip-proven`
records nothing and returns `skipped: "proven"` with the `proof` when such a
run exists, and runs the test as usual otherwise. The verify skill passes the
flag in every copy.

DONE-LEAN-AC03: done-step edits do not make the verify run stale. After the
runs passed at commit C, a commit of only the spec's own `spec.md` (same AC
and test-field hashes, `code` entries kept), `pr.md` or `changes/*.md` keeps
each run at C counting as at HEAD, for the done guard and `--skip-proven`.
"""

from __future__ import annotations

import hashlib
import os
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from tests.flow_support import json_out, portable_skill_text, read_state, spec_md, write_state
from tests.git_support import git, git_env
from tests.schema_check import check, load_schema
from tests.support import PY
from tests.test_plugin_files import normalize
from tests.test_skill_verify import PORTABLE, SKILL, steps
from tests.test_workflow import (
    AC1,
    AC2,
    CHECK_CONFIG,
    SPEC,
    GuardHelpers,
    path_to,
    run,
    verify_run,
    with_test,
)

SPEC_TEST = "pytest -q"
PASS = f'{PY} -c "raise SystemExit(0)"'
# The round of runs that began when DEMO last entered implementing.
GREEN_INDEX = len(path_to("implementing"))
# The first move_index at which verify runs count: after DEMO entered verifying.
VERIFY_INDEX = len(path_to("verifying"))
PROVEN_NEEDLES = (
    "`--skip-proven`",
    "the spec's front matter `test` with `--phase verify --skip-proven`",
    '`"skipped": "proven"`',
    "counts as a pass",
)


def sha(text: str) -> str:
    """Returns a command's `command_sha256`: SHA-256 of the stripped text.

    Args:
        text: The raw command.

    Returns:
        The hex digest.
    """
    return hashlib.sha256(text.strip(" \t\n").encode("utf-8", "surrogateescape")).hexdigest()


def proof_run(phase: str, command: str, commit: str, *, dirty: bool = False) -> dict[str, Any]:
    """Builds one passing run of a command at a commit.

    Args:
        phase: `green` or `verify`.
        command: The raw command.
        commit: The recorded commit.
        dirty: Whether a feature file was uncommitted.

    Returns:
        A run dict as in the state file contract.
    """
    index = GREEN_INDEX if phase == "green" else len(path_to("verifying"))
    return {
        **run(phase, matched=True, move_index=index),
        "command": command,
        "command_sha256": sha(command),
        "commit": commit,
        "dirty": dirty,
    }


class GitProject(GuardHelpers):
    """Helpers: DEMO with its own `test`, in an app that sets `check`, in git."""

    def setUp(self) -> None:
        """Runs every test with a clean git environment."""
        self.enterContext(mock.patch.dict(os.environ, git_env(), clear=True))

    def committed(self, command: str) -> tuple[Path, str]:
        """Writes DEMO with every AC tested and the spec `test`, then commits it all.

        Args:
            command: The spec's front matter `test`.

        Returns:
            The project root and the HEAD commit.
        """
        root = self.project(
            spec=with_test(spec_md(SPEC), command),
            config=CHECK_CONFIG,
            extra={"tests/test_demo.py": f"# covers {AC1} and {AC2}\n", "src.py": "x = 1\n"},
        )
        git(root, "init", "-q", "-b", "main")
        git(root, "add", "-A")
        git(root, "commit", "-q", "-m", "base")
        return root, git(root, "rev-parse", "HEAD").strip()

    def code_commit(self, root: Path) -> str:
        """Commits a code change.

        Args:
            root: The project root.

        Returns:
            The new HEAD commit.
        """
        (root / "src.py").write_text("x = 2\n", encoding="utf-8")
        git(root, "add", "src.py")
        git(root, "commit", "-q", "-m", "code")
        return git(root, "rev-parse", "HEAD").strip()

    def set_runs(self, root: Path, runs: list[dict[str, Any]]) -> None:
        """Replaces DEMO's recorded runs, keeping the rest of its state.

        Args:
            root: The project root.
            runs: The new runs.
        """
        state = read_state(root, SPEC)
        write_state(root, SPEC, **{**state, "runs": runs})


class DoneGuardProofTest(GitProject):
    """DONE-LEAN-AC02: done accepts an earlier passing run of the spec's test at HEAD."""

    def check_ok(self, head: str) -> dict[str, Any]:
        """Builds a passing verify run of `check` at HEAD."""
        return {**verify_run("make check"), "commit": head, "dirty": False}

    def test_DONE_LEAN_AC02_done_accepts_clean_green_run_at_head(self) -> None:
        # DONE-LEAN-AC02: a passing green run of the spec's `test` with a clean
        # tree at HEAD is the test proof; no verify run of that test is needed.
        root, head = self.committed(SPEC_TEST)
        self.ready_for_done(root)
        self.set_runs(root, [self.check_ok(head), proof_run("green", SPEC_TEST, head)])
        code, payload = self.move(root, SPEC, "done")
        self.assertEqual(code, 0, payload)
        self.assertEqual(read_state(root, SPEC)["state"], "done")

    def test_DONE_LEAN_AC02_done_refuses_dirty_green_run(self) -> None:
        # DONE-LEAN-AC02: a green run recorded with an uncommitted feature file
        # is no proof; done is refused with `done_verify_missing` naming the test.
        root, head = self.committed(SPEC_TEST)
        self.ready_for_done(root)
        self.set_runs(root, [self.check_ok(head), proof_run("green", SPEC_TEST, head, dirty=True)])
        code, payload = self.move(root, SPEC, "done")
        self.assertEqual(code, 1, payload)
        self.assertIn(f"`{SPEC_TEST}`", self.refusal(payload, "done_verify_missing")["message"])
        self.assertNotEqual(read_state(root, SPEC)["state"], "done")

    def test_DONE_LEAN_AC02_done_refuses_green_run_at_old_commit(self) -> None:
        # DONE-LEAN-AC02: a green run before a later code commit is no proof.
        root, first = self.committed(SPEC_TEST)
        head = self.code_commit(root)
        self.ready_for_done(root)
        self.set_runs(root, [self.check_ok(head), proof_run("green", SPEC_TEST, first)])
        code, payload = self.move(root, SPEC, "done")
        self.assertEqual(code, 1, payload)
        self.assertIn(f"`{SPEC_TEST}`", self.refusal(payload, "done_verify_missing")["message"])
        self.assertNotEqual(read_state(root, SPEC)["state"], "done")

    def test_DONE_LEAN_AC02_done_refuses_failed_green_run(self) -> None:
        # DONE-LEAN-AC02: only a passing run is a proof.
        root, head = self.committed(SPEC_TEST)
        self.ready_for_done(root)
        failed = {**proof_run("green", SPEC_TEST, head), "matched": False, "exit_code": 1}
        self.set_runs(root, [self.check_ok(head), failed])
        code, payload = self.move(root, SPEC, "done")
        self.assertEqual(code, 1, payload)
        self.refusal(payload, "done_verify_missing")

    def test_DONE_LEAN_AC02_done_refuses_green_run_after_later_failed_verify(self) -> None:
        # DONE-LEAN-AC02: a passing green run at HEAD is no proof once a later
        # verify run of the same test failed; done is refused.
        root, head = self.committed(SPEC_TEST)
        self.ready_for_done(root)
        failed = {**proof_run("verify", SPEC_TEST, head), "matched": False, "exit_code": 1}
        self.set_runs(root, [self.check_ok(head), proof_run("green", SPEC_TEST, head), failed])
        code, payload = self.move(root, SPEC, "done")
        self.assertEqual(code, 1, payload)
        self.refusal(payload, "done_verify_missing")
        self.assertNotEqual(read_state(root, SPEC)["state"], "done")

    def test_DONE_LEAN_AC02_done_refuses_green_run_after_later_dirty_failed_green(self) -> None:
        # DONE-LEAN-AC02: a later failed green run of the same test counts as a
        # later failure even when it was recorded with `dirty` true; the earlier
        # clean passing green run at HEAD is no proof and done is refused.
        root, head = self.committed(SPEC_TEST)
        self.ready_for_done(root)
        failed = {
            **proof_run("green", SPEC_TEST, head, dirty=True),
            "matched": False,
            "exit_code": 1,
        }
        self.set_runs(root, [self.check_ok(head), proof_run("green", SPEC_TEST, head), failed])
        code, payload = self.move(root, SPEC, "done")
        self.assertEqual(code, 1, payload)
        self.refusal(payload, "done_verify_missing")
        self.assertNotEqual(read_state(root, SPEC)["state"], "done")

    def test_DONE_LEAN_AC02_done_refuses_runs_before_the_window(self) -> None:
        # DONE-LEAN-AC02: only green runs since the spec last entered
        # `implementing` and verify runs since it last entered `verifying`
        # count; a clean passing run at HEAD from before either is no proof.
        for phase, index in (("green", GREEN_INDEX - 1), ("verify", VERIFY_INDEX - 1)):
            with self.subTest(phase=phase):
                root, head = self.committed(SPEC_TEST)
                self.ready_for_done(root)
                early = {**proof_run(phase, SPEC_TEST, head), "move_index": index}
                self.set_runs(root, [self.check_ok(head), early])
                code, payload = self.move(root, SPEC, "done")
                self.assertEqual(code, 1, payload)
                self.assertIn(
                    f"`{SPEC_TEST}`", self.refusal(payload, "done_verify_missing")["message"]
                )
                self.assertNotEqual(read_state(root, SPEC)["state"], "done")


class SkipProvenTest(GitProject):
    """DONE-LEAN-AC02: `testrun --phase verify --skip-proven` runs the test only when needed."""

    def verifying(self, root: Path, runs: list[dict[str, Any]]) -> None:
        """Writes DEMO in verifying with some runs.

        Args:
            root: The project root.
            runs: The recorded runs.
        """
        write_state(root, SPEC, state="verifying", history=path_to("verifying"), runs=runs)

    def skip_proven(self, root: Path) -> tuple[int, dict[str, Any]]:
        """Runs `specone testrun DEMO --phase verify --skip-proven` with JSON output."""
        argv = ["testrun", SPEC, "--phase", "verify", "--skip-proven", "--root", str(root)]
        return json_out(argv)

    def test_DONE_LEAN_AC02_skip_proven_records_nothing_when_proven(self) -> None:
        # DONE-LEAN-AC02: a clean passing green or verify run of the spec's test
        # at HEAD: nothing runs or is recorded; `skipped: "proven"` and `proof`.
        for phase in ("green", "verify"):
            with self.subTest(phase=phase):
                root, head = self.committed(PASS)
                runs = [proof_run(phase, PASS, head)]
                self.verifying(root, runs)
                code, payload = self.skip_proven(root)
                self.assertEqual(code, 0, payload)
                self.assertEqual(payload.get("skipped"), "proven", payload)
                proof = payload.get("proof")
                self.assertIsInstance(proof, dict, payload)
                assert isinstance(proof, dict)
                self.assertEqual(proof.get("phase"), phase, proof)
                self.assertEqual(proof.get("commit"), head, proof)
                self.assertEqual(read_state(root, SPEC)["runs"], runs)
                # DONE-LEAN-AC02: the skip payload still matches specone.testrun/1.
                self.assertEqual(check(payload, load_schema("testrun-1")), [], payload)

    def test_DONE_LEAN_AC02_skip_proven_runs_when_not_proven(self) -> None:
        # DONE-LEAN-AC02: no run, a dirty run, an old-commit run or a failed run
        # is no proof: the test runs and a verify run is recorded as usual.
        cases = ("none", "dirty", "old", "failed")
        for case in cases:
            with self.subTest(case=case):
                root, first = self.committed(PASS)
                head = self.code_commit(root) if case == "old" else first
                runs = {
                    "none": [],
                    "dirty": [proof_run("green", PASS, head, dirty=True)],
                    "old": [proof_run("green", PASS, first)],
                    "failed": [{**proof_run("green", PASS, head), "matched": False}],
                }[case]
                self.verifying(root, runs)
                code, payload = self.skip_proven(root)
                self.assertEqual(code, 0, payload)
                self.assertNotIn("skipped", payload)
                recorded = read_state(root, SPEC)["runs"]
                self.assertEqual(len(recorded), len(runs) + 1, recorded)
                self.assertEqual(recorded[-1]["phase"], "verify")
                self.assertEqual(recorded[-1]["command_sha256"], sha(PASS))
                # DONE-LEAN-AC02: a normal verify run payload still matches specone.testrun/1.
                self.assertEqual(check(payload, load_schema("testrun-1")), [], payload)

    def test_DONE_LEAN_AC02_skip_proven_runs_after_later_failed_verify(self) -> None:
        # DONE-LEAN-AC02: a passing green run at HEAD followed by a failed verify
        # run of the same test is no proof: the test runs and a verify run is
        # recorded; no `skipped`.
        root, head = self.committed(PASS)
        failed = {**proof_run("verify", PASS, head), "matched": False, "exit_code": 1}
        runs = [proof_run("green", PASS, head), failed]
        self.verifying(root, runs)
        code, payload = self.skip_proven(root)
        self.assertEqual(code, 0, payload)
        self.assertNotIn("skipped", payload)
        recorded = read_state(root, SPEC)["runs"]
        self.assertEqual(len(recorded), len(runs) + 1, recorded)
        self.assertEqual(recorded[-1]["phase"], "verify")
        self.assertEqual(recorded[-1]["command_sha256"], sha(PASS))

    def assert_ran(self, root: Path, runs: list[dict[str, Any]], payload: dict[str, Any]) -> None:
        """Asserts the test ran and one verify run of it was recorded after `runs`."""
        self.assertNotIn("skipped", payload)
        recorded = read_state(root, SPEC)["runs"]
        self.assertEqual(len(recorded), len(runs) + 1, recorded)
        self.assertEqual(recorded[-1]["phase"], "verify")
        self.assertEqual(recorded[-1]["command_sha256"], sha(PASS))

    def test_DONE_LEAN_AC02_skip_proven_runs_after_later_dirty_failed_green(self) -> None:
        # DONE-LEAN-AC02: a later failed green run of the same test recorded with
        # `dirty` true is still a later failure: the earlier clean passing green
        # run at HEAD is no proof, so the test runs; no `skipped`.
        root, head = self.committed(PASS)
        failed = {**proof_run("green", PASS, head, dirty=True), "matched": False, "exit_code": 1}
        runs = [proof_run("green", PASS, head), failed]
        self.verifying(root, runs)
        code, payload = self.skip_proven(root)
        self.assertEqual(code, 0, payload)
        self.assert_ran(root, runs, payload)

    def test_DONE_LEAN_AC02_skip_proven_runs_when_proof_is_before_the_window(self) -> None:
        # DONE-LEAN-AC02: a clean passing green run at HEAD from before the spec
        # last entered `implementing`, or a verify run from before it last
        # entered `verifying`, is no proof: the test runs; no `skipped`.
        for phase, index in (("green", GREEN_INDEX - 1), ("verify", VERIFY_INDEX - 1)):
            with self.subTest(phase=phase):
                root, head = self.committed(PASS)
                runs = [{**proof_run(phase, PASS, head), "move_index": index}]
                self.verifying(root, runs)
                code, payload = self.skip_proven(root)
                self.assertEqual(code, 0, payload)
                self.assert_ran(root, runs, payload)

    def test_DONE_LEAN_AC02_skip_proven_needs_phase_verify(self) -> None:
        # DONE-LEAN-AC02 (amended by GREEN-ONCE-AC01): --skip-proven with
        # `red` is a usage error (exit 2) and nothing is recorded.
        for phase in ("red",):
            with self.subTest(phase=phase):
                root, head = self.committed(PASS)
                runs = [proof_run("green", PASS, head)]
                self.verifying(root, runs)
                argv = ["testrun", SPEC, "--phase", phase, "--skip-proven", "--root", str(root)]
                code, payload = json_out(argv)
                self.assertEqual(code, 2, payload)
                self.assertIn("--skip-proven", str(payload))
                self.assertNotIn("skipped", payload)
                self.assertEqual(read_state(root, SPEC)["runs"], runs)


class SkillTextProvenTest(unittest.TestCase):
    """DONE-LEAN-AC02: the verify skill runs the spec's test with `--skip-proven`."""

    def test_DONE_LEAN_AC02_skill_passes_skip_proven(self) -> None:
        # DONE-LEAN-AC02: step 1 runs the spec's `test` with --skip-proven and a
        # `skipped: "proven"` result counts as a pass; the old "once more" is gone.
        text = steps()
        for needle in PROVEN_NEEDLES:
            with self.subTest(needle=needle):
                self.assertIn(needle, text)
        self.assertNotIn("once more with `--phase verify`", text)

    def test_DONE_LEAN_AC02_every_copy_has_skip_proven(self) -> None:
        # DONE-LEAN-AC02: the plugin skill, the placed portable copy and the
        # generated portable text all carry the flag.
        copies = {
            "plugin": SKILL.read_text(encoding="utf-8"),
            "portable": (PORTABLE / "SKILL.md").read_text(encoding="utf-8"),
            "generated": portable_skill_text("verify"),
        }
        for name, text in copies.items():
            with self.subTest(copy=name):
                self.assertIn("--skip-proven", normalize(text))
        self.assertEqual(copies["portable"], copies["generated"])


CODE_LINE = "code: [src.py]\n"
HISTORY = "- Created.\n"


def with_code(spec_text: str, line: str = CODE_LINE) -> str:
    """Adds a `code:` line after the owner line of a spec's front matter."""
    head, sep, rest = spec_text.partition("\nowner: ")
    owner, nl, tail = rest.partition("\n")
    return f"{head}{sep}{owner}{nl}{line}{tail}"


class DoneStepFilesTest(GitProject):
    """DONE-LEAN-AC03: done-step files do not make the verify run stale."""

    def at_c(self, command: str = SPEC_TEST) -> tuple[Path, str, str]:
        """Commits DEMO with `code: [src.py]` and returns root, C and the spec path."""
        root = self.project(
            spec=with_code(with_test(spec_md(SPEC), command)),
            config=CHECK_CONFIG,
            extra={"tests/test_demo.py": f"# covers {AC1} and {AC2}\n", "src.py": "x = 1\n"},
        )
        git(root, "init", "-q", "-b", "main")
        git(root, "add", "-A")
        git(root, "commit", "-q", "-m", "base")
        spec_path = next(root.glob("specs/features/*/spec.md"))
        return root, git(root, "rev-parse", "HEAD").strip(), str(spec_path)

    def done_commit(self, root: Path, spec_path: str, old: str, new: str, **files: str) -> str:
        """Edits `spec.md` (`old` to `new`), writes more files, commits; returns HEAD."""
        path = Path(spec_path)
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text)
        path.write_text(text.replace(old, new, 1), encoding="utf-8")
        for rel, body in files.items():
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text(body, encoding="utf-8")
        git(root, "add", "-A")
        git(root, "commit", "-q", "-m", "done step")
        return git(root, "rev-parse", "HEAD").strip()

    def proof(self, root: Path, phase: str, first: str, command: str = SPEC_TEST) -> None:
        """Records the passing `check` run and the spec `test` proof at commit C."""
        check_ok = {**verify_run("make check"), "commit": first, "dirty": False}
        self.set_runs(root, [check_ok, proof_run(phase, command, first)])

    def folder(self, spec_path: str) -> str:
        """The spec folder, project-relative."""
        return Path(spec_path).parent.name

    def test_DONE_LEAN_AC03_done_accepts_runs_at_c_after_done_step_commit(self) -> None:
        # DONE-LEAN-AC03: a History line, an added `code` entry (as map --fill),
        # pr.md and changes/*.md committed after C keep the runs at C current.
        for phase in ("green", "verify"):
            with self.subTest(phase=phase):
                root, first, spec_path = self.at_c()
                self.ready_for_done(root)
                self.proof(root, phase, first)
                rel = f"specs/features/{self.folder(spec_path)}"
                self.done_commit(
                    root,
                    spec_path,
                    HISTORY,
                    HISTORY + "- Done.\n",
                    **{f"{rel}/pr.md": "# PR\n", f"{rel}/changes/note.md": "note\n"},
                )
                self.done_commit(root, spec_path, CODE_LINE, "code: [src.py, other.py]\n")
                code, payload = self.move(root, SPEC, "done")
                self.assertEqual(code, 0, payload)
                self.assertEqual(read_state(root, SPEC)["state"], "done")

    def test_DONE_LEAN_AC03_skip_proven_uses_run_at_c(self) -> None:
        # DONE-LEAN-AC03: --skip-proven treats the run at C as at HEAD after a
        # done-step commit: skipped "proven", the run at C as proof, nothing recorded.
        root, first, spec_path = self.at_c(PASS)
        runs = [proof_run("verify", PASS, first)]
        write_state(root, SPEC, state="verifying", history=path_to("verifying"), runs=runs)
        self.done_commit(root, spec_path, HISTORY, HISTORY + "- Done.\n")
        argv = ["testrun", SPEC, "--phase", "verify", "--skip-proven", "--root", str(root)]
        code, payload = json_out(argv)
        self.assertEqual(code, 0, payload)
        self.assertEqual(payload.get("skipped"), "proven", payload)
        self.assertEqual(payload.get("proof", {}).get("commit"), first, payload)
        self.assertEqual(read_state(root, SPEC)["runs"], runs)

    def test_DONE_LEAN_AC03_other_changes_still_make_runs_stale(self) -> None:
        # DONE-LEAN-AC03: a removed, rewritten or bad (absolute, `..`) code
        # entry, a changed tests or test field, an AC change or another feature
        # file since C still raises done_verify_missing.
        cases = {
            "removed": (CODE_LINE, "code: []\n", {}),
            "rewritten": (CODE_LINE, "code: [./src.py]\n", {}),
            "absolute": (CODE_LINE, "code: [src.py, /etc/x.py]\n", {}),
            "dotdot": (CODE_LINE, "code: [src.py, ../x.py]\n", {}),
            "tests": (CODE_LINE, CODE_LINE + "tests: [tests/]\n", {}),
            "test": (f"test: '{SPEC_TEST}'", "test: 'pytest -x'", {}),
            "ac": ("### DEMO-AC01: Behaviour 1\n", "### DEMO-AC01: Behaviour 1\n\nMore.\n", {}),
            "other": (HISTORY, HISTORY + "- Done.\n", {"src.py": "x = 3\n"}),
        }
        for case, (old, new, files) in cases.items():
            with self.subTest(case=case):
                root, first, spec_path = self.at_c()
                self.ready_for_done(root)
                self.proof(root, "verify", first)
                self.done_commit(root, spec_path, old, new, **files)
                code, payload = self.move(root, SPEC, "done")
                self.assertEqual(code, 1, payload)
                self.refusal(payload, "done_verify_missing")
                self.assertNotEqual(read_state(root, SPEC)["state"], "done")

    def test_DONE_LEAN_AC03_later_failed_run_spoils_run_at_c(self) -> None:
        # DONE-LEAN-AC03: a later failed run of the same command still spoils
        # the run at C after a done-step commit (DONE-LEAN-AC02).
        root, first, spec_path = self.at_c()
        self.ready_for_done(root)
        head = self.done_commit(root, spec_path, HISTORY, HISTORY + "- Done.\n")
        check_ok = {**verify_run("make check"), "commit": first, "dirty": False}
        failed = {**proof_run("verify", SPEC_TEST, head), "matched": False, "exit_code": 1}
        self.set_runs(root, [check_ok, proof_run("green", SPEC_TEST, first), failed])
        code, payload = self.move(root, SPEC, "done")
        self.assertEqual(code, 1, payload)
        self.refusal(payload, "done_verify_missing")

    def test_DONE_LEAN_AC03_answer_depends_only_on_git_and_files(self) -> None:
        # DONE-LEAN-AC03: the answer reads only git, spec.md and state.json: no
        # agent claim; the same tree gives the same answer each time.
        root, first, spec_path = self.at_c()
        write_state(root, SPEC, state="verifying", history=path_to("verifying"))
        self.proof(root, "verify", first)
        self.done_commit(root, spec_path, HISTORY, HISTORY + "- Done.\n")
        self.assertEqual([self.problems(root) for _ in range(2)], [[], []])

    def problems(self, root: Path) -> list[str]:
        """The done guard's verify problems for DEMO, read from disk."""
        from specone.project import load_project
        from specone.state import find_spec, load_state
        from specone.workflow import verify_problems

        project = load_project(str(root))
        spec = find_spec(project, SPEC)
        return verify_problems(project, spec, load_state(project, SPEC, spec=spec))


if __name__ == "__main__":
    unittest.main()
