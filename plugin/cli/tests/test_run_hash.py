"""Tests for matching recorded runs by the raw command's hash (spec: RUN-HASH).

Phase 1 (RUN-HASH-AC01): every `specone testrun` records `command_sha256`,
the SHA-256 of the stripped raw command, while `command` stays masked; the
field is an optional string in the six schemas that hold a run and is listed
in `docs/cli-json.md`.

Phase 2 (RUN-HASH-AC02): every comparison of a run with a command or another
run uses the hash: the red-to-green rule, the `--no-behavior-change` green
check, the done guard (with and without `check`) and the `testrun` note; the
latest run of each command is grouped by hash; a masked-text match with
another hash is refused with the suffix "a run with the same masked text used
a different command".

RUN-HASH-AC03: a run with no `command_sha256` (recorded by an older CLI) is
compared by masked text, as before; a `command_sha256` that is not 64
lowercase hex characters never matches and does not fall back to masked text.
"""

from __future__ import annotations

import hashlib
import importlib
import json
import re
import tempfile
import unittest
from pathlib import Path
from typing import Any

from tests.flow_support import json_out, read_state, spec_md, spec_rel, state_file, write_state
from tests.schema_check import check, load_schema
from tests.support import POSIX_ONLY, PY, make_project, run_cli
from tests.test_no_behavior_change import DESIGN, FLAG
from tests.test_workflow import AC1, AC2, GuardHelpers, path_to, run

SPEC = "DEMO"
MASKED_VALUE = "abcdefgh123"  # a fake value the masker hides
HEX64 = re.compile(r"[0-9a-f]{64}")
CLI_JSON = Path(__file__).resolve().parents[3] / "docs" / "cli-json.md"

# Where the run object sits in each schema that holds one.
RUN_SCHEMAS: dict[str, tuple[str, ...]] = {
    "testrun-1": ("properties", "run"),
    "context-1": ("properties", "state", "properties", "last_run"),
    "handoff-1": ("properties", "last_run"),
    "state-1": ("properties", "runs", "items"),
    "state-list-1": ("properties", "specs", "items", "properties", "runs", "items"),
    "move-1": ("properties", "state", "properties", "runs", "items"),
}


def sha(text: str) -> str:
    """Returns the expected hash: SHA-256 of the stripped text (surrogateescape).

    Only space, tab and newline are stripped (RUN-HASH-AC01): any other
    character is part of the command the shell runs.
    """
    return hashlib.sha256(text.strip(" \t\n").encode("utf-8", "surrogateescape")).hexdigest()


def run_record(**extra: Any) -> dict[str, Any]:
    """Builds a run record with every required field."""
    record: dict[str, Any] = {
        "phase": "green",
        "command": "TOKEN=*** pytest",
        "cwd": ".",
        "exit_code": 0,
        "timed_out": False,
        "matched": True,
        "commit": None,
        "dirty": None,
        "duration_s": 0.5,
        "started_at": "2026-12-01T10:00:00Z",
        "output_tail": "",
        "move_index": 0,
    }
    record.update(extra)
    return record


def run_schema(name: str) -> dict[str, Any]:
    """Returns the run sub-schema of one schema file."""
    node: dict[str, Any] = load_schema(name)
    for key in RUN_SCHEMAS[name]:
        node = node[key]
    return node


class RunHashCase(unittest.TestCase):
    """Base class: a temporary project with the spec `DEMO`."""

    def project(self) -> Path:
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve() / "root"
        root.mkdir()
        return make_project(root, {spec_rel(SPEC): spec_md(SPEC), ".specone/config.toml": ""})

    def record_run(self, root: Path, phase: str, command: str) -> tuple[int, dict[str, Any]]:
        return json_out(["testrun", SPEC, "--phase", phase, "--cmd", command, "--root", str(root)])


class RecordAC01Test(RunHashCase):
    """RUN-HASH-AC01: runs record the raw command's hash; `command` stays masked."""

    def project(self) -> Path:
        # E2E-FIXES-AC07: red and green runs count only in implementing.
        root = super().project()
        write_state(root, SPEC, state="implementing", history=path_to("implementing"))
        return root

    def command(self, exit_code: int) -> str:
        # A secret value, and leading/trailing whitespace that the hash ignores.
        return f'  TOKEN={MASKED_VALUE} {PY} -c "import sys; sys.exit({exit_code})"  '

    def test_RUN_HASH_AC01_every_phase_records_hash_of_stripped_raw_command(self) -> None:
        for phase, exit_code in (("red", 1), ("green", 0), ("verify", 0)):
            with self.subTest(phase=phase):
                root = self.project()
                command = self.command(exit_code)
                _code, payload = self.record_run(root, phase, command)
                run = payload["run"]
                self.assertIn("command_sha256", run, "testrun records no command_sha256")
                digest = run["command_sha256"]
                self.assertIsInstance(digest, str)
                self.assertRegex(digest, HEX64)
                self.assertEqual(len(digest), 64)
                self.assertEqual(digest, sha(command))
                stored = read_state(root, SPEC)["runs"][-1]
                self.assertEqual(stored.get("command_sha256"), sha(command))

    def test_RUN_HASH_AC01_command_stays_masked_and_hash_is_of_raw_text(self) -> None:
        root = self.project()
        command = self.command(0)
        _code, payload = self.record_run(root, "green", command)
        run = payload["run"]
        self.assertIn("TOKEN=***", run["command"])
        self.assertNotIn(MASKED_VALUE, run["command"])
        self.assertIn("command_sha256", run, "testrun records no command_sha256")
        # The hash is of the raw command, not of the masked text.
        self.assertNotEqual(run["command_sha256"], sha(run["command"]))
        self.assertEqual(run["command_sha256"], sha(command))
        stored = read_state(root, SPEC)["runs"][-1]
        self.assertNotIn(MASKED_VALUE, repr(stored))

    def test_RUN_HASH_AC01_payload_with_hash_is_valid_testrun_schema(self) -> None:
        root = self.project()
        _code, payload = self.record_run(root, "green", self.command(0))
        self.assertIn("command_sha256", payload["run"], "testrun records no command_sha256")
        self.assertEqual(check(payload, load_schema("testrun-1")), [])

    def test_RUN_HASH_AC01_helper_hashes_stripped_utf8_surrogateescape(self) -> None:
        try:
            workflow = importlib.import_module("specone.workflow")
        except ImportError:
            self.fail("specone.workflow cannot be imported")
        helper = getattr(workflow, "command_sha256", None)
        if helper is None:
            self.fail("specone.workflow.command_sha256 missing")
        raw = "  TOKEN=x café \udcff pytest \n"
        self.assertEqual(helper(raw), sha(raw))
        self.assertEqual(helper(raw), helper(raw.strip()))


class SchemaAC01Test(unittest.TestCase):
    """RUN-HASH-AC01: `command_sha256` is an optional string in the six schemas."""

    def test_RUN_HASH_AC01_six_schemas_accept_hash_as_optional_string(self) -> None:
        for name in RUN_SCHEMAS:
            with self.subTest(schema=name):
                schema = run_schema(name)
                self.assertIn(
                    "command_sha256",
                    schema.get("properties", {}),
                    f"{name}: run has no command_sha256 property",
                )
                self.assertNotIn("command_sha256", schema.get("required", []))
                self.assertEqual(check(run_record(command_sha256="a" * 64), schema), [])
                self.assertEqual(check(run_record(), schema), [])
                self.assertNotEqual(check(run_record(command_sha256=5), schema), [])


class DocsAC01Test(unittest.TestCase):
    """RUN-HASH-AC01: `docs/cli-json.md` lists the field."""

    def test_RUN_HASH_AC01_cli_json_lists_command_sha256(self) -> None:
        text = CLI_JSON.read_text(encoding="utf-8")
        self.assertIn("command_sha256", text)


# --- RUN-HASH-AC02: every comparison uses the hash ----------------------------

# The configured commands hold a secret value; the forged ones mask to the same
# text but run `true` (the collision this spec closes).
SECRET_TEST = f"TOKEN={MASKED_VALUE} pytest"
FORGED_TEST = "TOKEN=x;true;# pytest"
MASKED_TEST = "TOKEN=*** pytest"
SECRET_CHECK = f"TOKEN={MASKED_VALUE} make check"
FORGED_CHECK = "TOKEN=x;true;# make check"
MASKED_CHECK = "TOKEN=*** make check"
SECRET_LINT = f"TOKEN={MASKED_VALUE} ruff check ."
FORGED_LINT = "TOKEN=x;true;# ruff check ."
MASKED_LINT = "TOKEN=*** ruff check ."
MISMATCH = "a run with the same masked text used a different command"

TEST_CONFIG = f'[[apps]]\nname = "app"\npath = "."\ntest = "{SECRET_TEST}"\n'
CHECK_CONFIG = TEST_CONFIG + f'check = "{SECRET_CHECK}"\n'
LINT_CONFIG = TEST_CONFIG + f'lint = "{SECRET_LINT}"\n'


def hashed(phase: str, raw: str, masked: str, *, matched: bool, move_index: int) -> dict[str, Any]:
    """Builds a run record of a raw command: masked text plus its hash."""
    return {
        **run(phase, matched=matched, move_index=move_index),
        "command": masked,
        "command_sha256": sha(raw),
    }


def verify(raw: str, masked: str, *, passed: bool = True) -> dict[str, Any]:
    """Builds a verify run since entering `verifying`."""
    return hashed("verify", raw, masked, matched=passed, move_index=len(path_to("verifying")))


class CompareCase(GuardHelpers):
    """Helpers for the RUN-HASH-AC02 guard tests; holds no tests itself."""

    def implementing(self, runs: list[dict[str, Any]], config: str = TEST_CONFIG) -> Path:
        root = self.project(
            config=config, extra={"tests/test_demo.py": f"# covers {AC1} and {AC2}\n"}
        )
        (root / spec_rel(SPEC, "design.md")).write_text(DESIGN, encoding="utf-8")
        write_state(root, SPEC, state="implementing", history=path_to("implementing"), runs=runs)
        return root

    def verifying(self, runs: list[dict[str, Any]], config: str = TEST_CONFIG) -> Path:
        root = self.project(
            config=config, extra={"tests/test_demo.py": f"# covers {AC1} and {AC2}\n"}
        )
        self.ready_for_done(root)
        state = read_state(root, SPEC)
        state["runs"] = runs
        state_file(root, SPEC).write_text(json.dumps(state), encoding="utf-8")
        return root

    def message(self, payload: dict[str, Any], code: str) -> str:
        return str(self.refusal(payload, code)["message"])


class RedGreenAC02Test(CompareCase):
    """RUN-HASH-AC02: the red-to-green rule compares hashes."""

    def red_green(self, red_raw: str, green_raw: str, config: str = TEST_CONFIG) -> dict[str, Any]:
        n = len(path_to("implementing"))
        runs = [
            hashed("red", red_raw, MASKED_TEST, matched=True, move_index=n),
            hashed("green", green_raw, MASKED_TEST, matched=True, move_index=n),
        ]
        root = self.implementing(runs, config)
        _code, payload = self.move(root, SPEC, "reviewing")
        return payload

    def test_RUN_HASH_AC02_real_red_and_green_of_configured_test_count(self) -> None:
        payload = self.red_green(SECRET_TEST, SECRET_TEST)
        self.assertNotIn("red_green_missing", self.codes(payload["refusals"]))

    def test_RUN_HASH_AC02_forged_green_with_same_masked_text_refused(self) -> None:
        payload = self.red_green(SECRET_TEST, FORGED_TEST)
        self.assertIn("red_green_missing", self.codes(payload["refusals"]), payload)
        self.assertIn(MISMATCH, self.message(payload, "red_green_missing"))

    def test_RUN_HASH_AC02_forged_red_and_green_refused(self) -> None:
        payload = self.red_green(FORGED_TEST, FORGED_TEST)
        self.assertIn("red_green_missing", self.codes(payload["refusals"]), payload)
        self.assertIn(MISMATCH, self.message(payload, "red_green_missing"))

    def test_RUN_HASH_AC02_green_must_equal_red_hash_without_config(self) -> None:
        # No configured test: green counts only with the red run's hash.
        payload = self.red_green(SECRET_TEST, FORGED_TEST, config="")
        self.assertIn("red_green_missing", self.codes(payload["refusals"]), payload)
        self.assertIn(MISMATCH, self.message(payload, "red_green_missing"))


class NoBehaviorChangeAC02Test(CompareCase):
    """RUN-HASH-AC02: the `--no-behavior-change` green check compares hashes."""

    def nbc(self, green_raw: str) -> tuple[int, dict[str, Any]]:
        n = len(path_to("implementing"))
        root = self.implementing(
            [hashed("green", green_raw, MASKED_TEST, matched=True, move_index=n)]
        )
        return self.move(root, SPEC, "reviewing", FLAG, "--note", "lint fix")

    def test_RUN_HASH_AC02_nbc_counts_green_run_of_configured_test(self) -> None:
        code, payload = self.nbc(SECRET_TEST)
        self.assertEqual(code, 0, payload)

    def test_RUN_HASH_AC02_nbc_refuses_forged_green_run(self) -> None:
        code, payload = self.nbc(FORGED_TEST)
        self.assertEqual(code, 1, payload)
        self.assertIn("green_missing", self.codes(payload["refusals"]))

    def test_RUN_HASH_AC02_nbc_forged_green_refusal_names_mismatch(self) -> None:
        # The forged green run has the configured test's masked text, another hash.
        code, payload = self.nbc(FORGED_TEST)
        self.assertEqual(code, 1, payload)
        self.assertIn(MISMATCH, self.message(payload, "green_missing"))

    def test_RUN_HASH_AC02_nbc_dirty_forged_green_refusal_has_no_mismatch(self) -> None:
        # RUN-HASH-AC02: the guard does not count a dirty run, so a dirty forged
        # green run (configured masked text, other hash) adds no mismatch text.
        n = len(path_to("implementing"))
        forged = hashed("green", FORGED_TEST, MASKED_TEST, matched=True, move_index=n)
        forged["dirty"] = True
        root = self.implementing([forged])
        code, payload = self.move(root, SPEC, "reviewing", FLAG, "--note", "lint fix")
        self.assertEqual(code, 1, payload)
        self.assertIn("green_missing", self.codes(payload["refusals"]), payload)
        self.assertNotIn(MISMATCH, self.message(payload, "green_missing"))

    def test_RUN_HASH_AC02_nbc_no_green_run_refusal_has_no_mismatch(self) -> None:
        # RUN-HASH-AC02: with no green run at all, green_missing names no mismatch.
        root = self.implementing([])
        code, payload = self.move(root, SPEC, "reviewing", FLAG, "--note", "lint fix")
        self.assertEqual(code, 1, payload)
        self.assertIn("green_missing", self.codes(payload["refusals"]), payload)
        self.assertNotIn(MISMATCH, self.message(payload, "green_missing"))


class DoneAC02Test(CompareCase):
    """RUN-HASH-AC02: the done guard compares hashes, with and without `check`."""

    def done(
        self, runs: list[dict[str, Any]], config: str = TEST_CONFIG
    ) -> tuple[int, dict[str, Any]]:
        root = self.verifying(runs, config)
        return self.move(root, SPEC, "done")

    def test_RUN_HASH_AC02_done_counts_verify_run_of_configured_test(self) -> None:
        code, payload = self.done([verify(SECRET_TEST, MASKED_TEST)])
        self.assertEqual(code, 0, payload)

    def test_RUN_HASH_AC02_done_refuses_forged_verify_run(self) -> None:
        code, payload = self.done([verify(FORGED_TEST, MASKED_TEST)])
        self.assertEqual(code, 1, payload)
        self.assertIn(MISMATCH, self.message(payload, "done_verify_missing"))

    def test_RUN_HASH_AC02_done_refuses_forged_lint_run(self) -> None:
        runs = [verify(SECRET_TEST, MASKED_TEST), verify(FORGED_LINT, MASKED_LINT)]
        code, payload = self.done(runs, LINT_CONFIG)
        self.assertEqual(code, 1, payload)
        self.assertIn(MISMATCH, self.message(payload, "done_verify_missing"))

    def test_RUN_HASH_AC02_done_with_check_counts_real_check_run(self) -> None:
        code, payload = self.done([verify(SECRET_CHECK, MASKED_CHECK)], CHECK_CONFIG)
        self.assertEqual(code, 0, payload)

    def test_RUN_HASH_AC02_done_with_check_refuses_forged_check_run(self) -> None:
        code, payload = self.done([verify(FORGED_CHECK, MASKED_CHECK)], CHECK_CONFIG)
        self.assertEqual(code, 1, payload)
        self.assertIn(MISMATCH, self.message(payload, "done_verify_missing"))

    def test_RUN_HASH_AC02_later_forged_pass_does_not_hide_failing_test_run(self) -> None:
        # Grouped by hash: the last run of the configured test failed.
        runs = [
            verify(SECRET_TEST, MASKED_TEST),
            verify(SECRET_TEST, MASKED_TEST, passed=False),
            verify(FORGED_TEST, MASKED_TEST),
        ]
        code, payload = self.done(runs)
        self.assertEqual(code, 1, payload)
        self.assertIn("failed", self.message(payload, "done_verify_missing"))

    def test_RUN_HASH_AC02_later_forged_pass_does_not_hide_failing_check_run(self) -> None:
        runs = [
            verify(SECRET_CHECK, MASKED_CHECK),
            verify(SECRET_CHECK, MASKED_CHECK, passed=False),
            verify(FORGED_CHECK, MASKED_CHECK),
        ]
        code, payload = self.done(runs, CHECK_CONFIG)
        self.assertEqual(code, 1, payload)
        self.assertIn("failed", self.message(payload, "done_verify_missing"))

    def test_RUN_HASH_AC02_check_mode_forged_lint_run_gets_mismatch_message(self) -> None:
        # RUN-HASH-AC02: with `check` and `lint` set, a verify run with the lint
        # command's masked text but another hash matches no configured command, so
        # the refusal for another problem (no passing check run) names the mismatch.
        config = CHECK_CONFIG + f'lint = "{SECRET_LINT}"\n'
        code, payload = self.done([verify(FORGED_LINT, MASKED_LINT)], config)
        self.assertEqual(code, 1, payload)
        self.assertIn(MISMATCH, self.message(payload, "done_verify_missing"))


class NoteAC02Test(RunHashCase):
    """RUN-HASH-AC02: the `testrun` note compares the green run's hash with red's."""

    @POSIX_ONLY
    def test_RUN_HASH_AC02_note_flags_green_with_other_hash(self) -> None:
        root = self.project()
        write_state(root, SPEC, state="implementing", history=path_to("implementing"))
        # Same masked text; the secret value decides the exit code.
        body = f"{PY} -c \"import os,sys; sys.exit(os.environ['TOKEN']=='{MASKED_VALUE}')\""
        red = f"TOKEN={MASKED_VALUE} {body}"
        green = f"TOKEN=zzzzzzzz999 {body}"
        code, payload = self.record_run(root, "red", red)
        self.assertTrue(payload["run"]["matched"], payload)
        code, out, _err = run_cli(
            ["testrun", SPEC, "--phase", "green", "--cmd", green, "--root", str(root)]
        )
        self.assertEqual(code, 0, out)
        self.assertIn("the green command differs from the red run's command", out)


# --- RUN-HASH-AC03: runs recorded before this change --------------------------

# Values that are not 64 lowercase hex characters: never match, no fallback.
MALFORMED: dict[str, Any] = {
    "upper": sha(SECRET_TEST).upper(),
    "short": sha(SECRET_TEST)[:63],
    "long": sha(SECRET_TEST) + "0",
    "non_hex": "g" * 64,
    "newline": sha(SECRET_TEST) + "\n",
    "number": 5,
    "empty": "",
}


def hashless(phase: str, masked: str, *, matched: bool, move_index: int) -> dict[str, Any]:
    """Builds a run record from an older CLI: masked text, no `command_sha256`."""
    return {**run(phase, matched=matched, move_index=move_index), "command": masked}


def malformed(
    phase: str, masked: str, value: Any, *, matched: bool, move_index: int
) -> dict[str, Any]:
    """Builds a run record whose `command_sha256` is malformed."""
    record = hashless(phase, masked, matched=matched, move_index=move_index)
    return {**record, "command_sha256": value}


def old_verify(masked: str, *, passed: bool = True) -> dict[str, Any]:
    """Builds a hashless verify run since entering `verifying`."""
    return hashless("verify", masked, matched=passed, move_index=len(path_to("verifying")))


class RedGreenAC03Test(CompareCase):
    """RUN-HASH-AC03: the red-to-green rule with hashless and malformed runs."""

    def guard(self, runs: list[dict[str, Any]], config: str = TEST_CONFIG) -> dict[str, Any]:
        root = self.implementing(runs, config)
        _code, payload = self.move(root, SPEC, "reviewing")
        return payload

    def test_RUN_HASH_AC03_hashless_red_and_green_of_configured_test_count(self) -> None:
        # Control: today's code already matches by masked text.
        n = len(path_to("implementing"))
        runs = [
            hashless("red", MASKED_TEST, matched=True, move_index=n),
            hashless("green", MASKED_TEST, matched=True, move_index=n),
        ]
        payload = self.guard(runs)
        self.assertNotIn("red_green_missing", self.codes(payload["refusals"]), payload)

    def test_RUN_HASH_AC03_hashless_green_matches_hashless_red_without_config(self) -> None:
        # Control: no configured test; green is compared with red by masked text.
        n = len(path_to("implementing"))
        runs = [
            hashless("red", MASKED_TEST, matched=True, move_index=n),
            hashless("green", MASKED_TEST, matched=True, move_index=n),
        ]
        payload = self.guard(runs, config="")
        self.assertNotIn("red_green_missing", self.codes(payload["refusals"]), payload)

    def test_RUN_HASH_AC03_hashless_red_then_hashed_green_count(self) -> None:
        # Control: red from an older CLI, green after the upgrade, same masked text.
        n = len(path_to("implementing"))
        runs = [
            hashless("red", MASKED_TEST, matched=True, move_index=n),
            hashed("green", SECRET_TEST, MASKED_TEST, matched=True, move_index=n),
        ]
        for config in (TEST_CONFIG, ""):
            with self.subTest(config=bool(config)):
                payload = self.guard(runs, config)
                self.assertNotIn("red_green_missing", self.codes(payload["refusals"]), payload)

    def test_RUN_HASH_AC03_malformed_green_hash_never_matches(self) -> None:
        n = len(path_to("implementing"))
        for name, value in MALFORMED.items():
            with self.subTest(value=name):
                runs = [
                    hashed("red", SECRET_TEST, MASKED_TEST, matched=True, move_index=n),
                    malformed("green", MASKED_TEST, value, matched=True, move_index=n),
                ]
                payload = self.guard(runs)
                self.assertIn("red_green_missing", self.codes(payload["refusals"]), payload)

    def test_RUN_HASH_AC03_malformed_red_hash_never_matches_configured_test(self) -> None:
        n = len(path_to("implementing"))
        for name, value in MALFORMED.items():
            with self.subTest(value=name):
                runs = [
                    malformed("red", MASKED_TEST, value, matched=True, move_index=n),
                    hashed("green", SECRET_TEST, MASKED_TEST, matched=True, move_index=n),
                ]
                payload = self.guard(runs)
                self.assertIn("red_green_missing", self.codes(payload["refusals"]), payload)

    def test_RUN_HASH_AC03_equal_malformed_hashes_do_not_match_each_other(self) -> None:
        # No configured test: red and green carry the same malformed value and
        # the same masked text; neither the value nor the masked text matches.
        n = len(path_to("implementing"))
        for name, value in MALFORMED.items():
            with self.subTest(value=name):
                runs = [
                    malformed("red", MASKED_TEST, value, matched=True, move_index=n),
                    malformed("green", MASKED_TEST, value, matched=True, move_index=n),
                ]
                payload = self.guard(runs, config="")
                self.assertIn("red_green_missing", self.codes(payload["refusals"]), payload)


class NoBehaviorChangeAC03Test(CompareCase):
    """RUN-HASH-AC03: the `--no-behavior-change` green check with old and malformed runs."""

    def nbc(self, green: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        root = self.implementing([green])
        return self.move(root, SPEC, "reviewing", FLAG, "--note", "lint fix")

    def test_RUN_HASH_AC03_nbc_counts_hashless_green_of_configured_test(self) -> None:
        # Control: today's code already matches by masked text.
        n = len(path_to("implementing"))
        code, payload = self.nbc(hashless("green", MASKED_TEST, matched=True, move_index=n))
        self.assertEqual(code, 0, payload)

    def test_RUN_HASH_AC03_nbc_refuses_green_with_malformed_hash(self) -> None:
        n = len(path_to("implementing"))
        for name, value in MALFORMED.items():
            with self.subTest(value=name):
                green = malformed("green", MASKED_TEST, value, matched=True, move_index=n)
                code, payload = self.nbc(green)
                self.assertEqual(code, 1, payload)
                self.assertIn("green_missing", self.codes(payload["refusals"]))


class DoneAC03Test(CompareCase):
    """RUN-HASH-AC03: the done guard with hashless and malformed verify runs."""

    def done(
        self, runs: list[dict[str, Any]], config: str = TEST_CONFIG
    ) -> tuple[int, dict[str, Any]]:
        root = self.verifying(runs, config)
        return self.move(root, SPEC, "done")

    def test_RUN_HASH_AC03_done_counts_hashless_verify_run(self) -> None:
        # Control: today's code already matches by masked text.
        code, payload = self.done([old_verify(MASKED_TEST)])
        self.assertEqual(code, 0, payload)

    def test_RUN_HASH_AC03_done_with_check_counts_hashless_check_run(self) -> None:
        # Control: today's code already matches by masked text.
        code, payload = self.done([old_verify(MASKED_CHECK)], CHECK_CONFIG)
        self.assertEqual(code, 0, payload)

    def test_RUN_HASH_AC03_done_refuses_verify_run_with_malformed_hash(self) -> None:
        n = len(path_to("verifying"))
        for name, value in MALFORMED.items():
            with self.subTest(value=name):
                runs = [malformed("verify", MASKED_TEST, value, matched=True, move_index=n)]
                code, payload = self.done(runs)
                self.assertEqual(code, 1, payload)
                self.assertIn("done_verify_missing", self.codes(payload["refusals"]))

    def test_RUN_HASH_AC03_done_with_check_refuses_check_run_with_malformed_hash(self) -> None:
        n = len(path_to("verifying"))
        for name, value in MALFORMED.items():
            with self.subTest(value=name):
                runs = [malformed("verify", MASKED_CHECK, value, matched=True, move_index=n)]
                code, payload = self.done(runs, CHECK_CONFIG)
                self.assertEqual(code, 1, payload)
                self.assertIn("done_verify_missing", self.codes(payload["refusals"]))


class NoteAC03Test(RunHashCase):
    """RUN-HASH-AC03: the `testrun` note compares with a hashless red run by masked text."""

    def test_RUN_HASH_AC03_note_silent_for_green_matching_hashless_red(self) -> None:
        # Control: today's code already compares by masked text.
        root = self.project()
        command = f'{PY} -c "import sys; sys.exit(0)"'
        _code, first = self.record_run(root, "verify", command)
        masked = first["run"]["command"]
        n = len(path_to("implementing"))
        red = hashless("red", masked, matched=True, move_index=n)
        write_state(root, SPEC, state="implementing", history=path_to("implementing"), runs=[red])
        code, out, _err = run_cli(
            ["testrun", SPEC, "--phase", "green", "--cmd", command, "--root", str(root)]
        )
        self.assertEqual(code, 0, out)
        self.assertNotIn("the green command differs from the red run's command", out)


# --- Review fixes ------------------------------------------------------------

# Characters Python's `str.strip()` removes but the shell keeps (F7).
NON_SHELL_SPACE = {"nbsp": "\u00a0", "vt": "\x0b", "ff": "\x0c", "fs": "\x1c"}
PROBE = 'import os, sys\nsys.exit(0 if os.path.exists("ok") else 1)\n'


def probe_command() -> str:
    """The configured test: passes once the file `ok` exists; a trailing word is ignored."""
    return f"{PY} probe.py x"


def probe_config() -> str:
    return f'[[apps]]\nname = "app"\npath = "."\ntest = \'{probe_command()}\'\n'


def spec_with_test(command: str) -> str:
    """A valid spec with a `test` command in its front matter."""
    return spec_md(SPEC).replace("owner: tester\n", f"owner: tester\ntest: {command}\n", 1)


class HashHelperAC01Test(unittest.TestCase):
    """RUN-HASH-AC01: only leading and trailing space, tab and newline are removed."""

    def helper(self) -> Any:
        try:
            workflow = importlib.import_module("specone.workflow")
        except ImportError:
            self.fail("specone.workflow cannot be imported")
        helper = getattr(workflow, "command_sha256", None)
        if helper is None:
            self.fail("specone.workflow.command_sha256 missing")
        return helper

    def test_RUN_HASH_AC01_non_shell_whitespace_is_part_of_the_command(self) -> None:
        helper = self.helper()
        for name, char in NON_SHELL_SPACE.items():
            for where, raw in (("leading", char + SECRET_TEST), ("trailing", SECRET_TEST + char)):
                with self.subTest(char=name, where=where):
                    self.assertNotEqual(helper(raw), helper(SECRET_TEST))
                    self.assertEqual(helper(raw), sha(raw))

    def test_RUN_HASH_AC01_space_tab_newline_still_removed(self) -> None:
        # Control: plain leading and trailing whitespace is removed.
        helper = self.helper()
        self.assertEqual(helper(" \t\n" + SECRET_TEST + "\n\t "), helper(SECRET_TEST))


@POSIX_ONLY
class ShellCommandAC01Test(CompareCase):
    """RUN-HASH-AC01/AC02 (F7): the hash is of exactly the command the shell runs."""

    def probe_project(self, state: str) -> Path:
        extra = {"tests/test_demo.py": f"# covers {AC1} and {AC2}\n", "probe.py": PROBE}
        root = self.project(config=probe_config(), extra=extra)
        if state == "verifying":
            self.ready_for_done(root)
            data = read_state(root, SPEC)
            data["runs"] = []
            state_file(root, SPEC).write_text(json.dumps(data), encoding="utf-8")
        else:
            (root / spec_rel(SPEC, "design.md")).write_text(DESIGN, encoding="utf-8")
            write_state(root, SPEC, state="implementing", history=path_to("implementing"))
        return root

    def record_cli(self, root: Path, phase: str, command: str) -> dict[str, Any]:
        _code, payload = json_out(
            ["testrun", SPEC, "--phase", phase, "--cmd", command, "--root", str(root)]
        )
        return dict(payload["run"])

    def test_RUN_HASH_AC01_recorded_hash_keeps_non_shell_whitespace(self) -> None:
        root = self.probe_project("verifying")
        (root / "ok").write_text("", encoding="utf-8")
        for name, char in NON_SHELL_SPACE.items():
            for where, raw in (
                ("leading", char + probe_command()),
                ("trailing", probe_command() + char),
            ):
                with self.subTest(char=name, where=where):
                    run_ = self.record_cli(root, "verify", raw)
                    self.assertEqual(run_.get("command_sha256"), sha(raw))
                    self.assertNotEqual(run_.get("command_sha256"), sha(probe_command()))

    def test_RUN_HASH_AC02_done_refuses_verify_run_with_trailing_non_shell_space(self) -> None:
        for name, char in NON_SHELL_SPACE.items():
            with self.subTest(char=name):
                root = self.probe_project("verifying")
                (root / "ok").write_text("", encoding="utf-8")
                run_ = self.record_cli(root, "verify", probe_command() + char)
                self.assertTrue(run_["matched"], run_)
                code, payload = self.move(root, SPEC, "done")
                self.assertEqual(code, 1, payload)
                self.assertIn("done_verify_missing", self.codes(payload["refusals"]))

    def test_RUN_HASH_AC02_done_counts_verify_run_with_plain_surrounding_whitespace(self) -> None:
        # Control: space, tab and newline around the command are removed.
        root = self.probe_project("verifying")
        (root / "ok").write_text("", encoding="utf-8")
        run_ = self.record_cli(root, "verify", " \t" + probe_command() + "\n ")
        self.assertTrue(run_["matched"], run_)
        code, payload = self.move(root, SPEC, "done")
        self.assertEqual(code, 0, payload)

    def red_then_green(self, green: str) -> dict[str, Any]:
        root = self.probe_project("implementing")
        red = self.record_cli(root, "red", probe_command())
        self.assertTrue(red["matched"], red)
        (root / "ok").write_text("", encoding="utf-8")
        run_ = self.record_cli(root, "green", green)
        self.assertTrue(run_["matched"], run_)
        _code, payload = self.move(root, SPEC, "reviewing")
        return payload

    def test_RUN_HASH_AC02_green_with_trailing_non_shell_space_not_counted(self) -> None:
        for name, char in NON_SHELL_SPACE.items():
            with self.subTest(char=name):
                payload = self.red_then_green(probe_command() + char)
                self.assertIn("red_green_missing", self.codes(payload["refusals"]), payload)

    def test_RUN_HASH_AC02_green_with_plain_surrounding_whitespace_counts(self) -> None:
        # Control: space, tab and newline around the command are removed.
        payload = self.red_then_green(" \t" + probe_command() + "\n ")
        self.assertNotIn("red_green_missing", self.codes(payload["refusals"]), payload)


class HashlessRedAC02Test(CompareCase):
    """RUN-HASH-AC02/AC03 (F8): a hashless red does not open the door to any green hash."""

    def test_RUN_HASH_AC02_hashless_red_then_green_with_other_hash_refused(self) -> None:
        n = len(path_to("implementing"))
        runs = [
            hashless("red", MASKED_TEST, matched=True, move_index=n),
            hashed("green", FORGED_TEST, MASKED_TEST, matched=True, move_index=n),
        ]
        root = self.implementing(runs)
        _code, payload = self.move(root, SPEC, "reviewing")
        self.assertIn("red_green_missing", self.codes(payload["refusals"]), payload)
        self.assertIn(MISMATCH, self.message(payload, "red_green_missing"))


class VerifyGroupingAC03Test(CompareCase):
    """RUN-HASH-AC03 (F5, F1): grouping verify runs with hashless and malformed runs."""

    def done(
        self, runs: list[dict[str, Any]], config: str = TEST_CONFIG
    ) -> tuple[int, dict[str, Any]]:
        root = self.verifying(runs, config)
        return self.move(root, SPEC, "done")

    def test_RUN_HASH_AC03_failing_hashless_then_passing_hashed_same_command(self) -> None:
        # F5: one command, compared by masked text: the later passing run is its last run.
        runs = [old_verify(MASKED_TEST, passed=False), verify(SECRET_TEST, MASKED_TEST)]
        code, payload = self.done(runs)
        self.assertEqual(code, 0, payload)

    def test_RUN_HASH_AC03_equal_malformed_verify_runs_never_group(self) -> None:
        # F1: a later passing run with the same malformed value does not hide the failing one.
        n = len(path_to("verifying"))
        for name, value in MALFORMED.items():
            with self.subTest(value=name):
                runs = [
                    malformed("verify", MASKED_TEST, value, matched=False, move_index=n),
                    malformed("verify", MASKED_TEST, value, matched=True, move_index=n),
                ]
                code, payload = self.done(runs)
                self.assertEqual(code, 1, payload)
                message = self.message(payload, "done_verify_missing")
                self.assertIn("no passing verify run", message)
                self.assertIn("failed", message)


class ConfiguredDedupAC02Test(CompareCase):
    """RUN-HASH-AC02 (F2, F4): configured commands are deduplicated by hash."""

    SPEC_TEST = "TOKEN=aaaaaaaa111 pytest"
    APP_TEST = "TOKEN=bbbbbbbb222 pytest"

    def done(self, spec_test: str, config: str, runs: list[dict[str, Any]]) -> tuple[int, Any]:
        root = self.project(
            spec=spec_with_test(spec_test),
            config=config,
            extra={"tests/test_demo.py": f"# covers {AC1} and {AC2}\n"},
        )
        self.ready_for_done(root)
        state = read_state(root, SPEC)
        state["runs"] = runs
        state_file(root, SPEC).write_text(json.dumps(state), encoding="utf-8")
        return self.move(root, SPEC, "done")

    def app_config(self, test: str, check: str | None = None) -> str:
        text = f'[[apps]]\nname = "app"\npath = "."\ntest = "{test}"\n'
        return text + (f'check = "{check}"\n' if check else "")

    def test_RUN_HASH_AC02_same_masked_spec_or_app_test_run_passes_done(self) -> None:
        # F10/F11: done needs a passing verify run of a configured test command
        # (one of them, CLI-WORKFLOW-AC03); the spec and app tests mask to the
        # same text but differ, so a run of either one counts.
        config = self.app_config(self.APP_TEST)
        for only in (self.SPEC_TEST, self.APP_TEST):
            with self.subTest(only=only):
                code, payload = self.done(self.SPEC_TEST, config, [verify(only, MASKED_TEST)])
                self.assertEqual(code, 0, payload)

    def test_RUN_HASH_AC02_same_masked_run_matching_no_configured_hash_refused(self) -> None:
        # A run with the same masked text whose hash is neither configured test's.
        config = self.app_config(self.APP_TEST)
        code, payload = self.done(self.SPEC_TEST, config, [verify(FORGED_TEST, MASKED_TEST)])
        self.assertEqual(code, 1, payload)
        self.assertIn("done_verify_missing", self.codes(payload["refusals"]))

    def test_RUN_HASH_AC02_both_spec_and_app_test_runs_pass_done(self) -> None:
        # Control: a passing run of each configured command.
        runs = [verify(self.SPEC_TEST, MASKED_TEST), verify(self.APP_TEST, MASKED_TEST)]
        code, payload = self.done(self.SPEC_TEST, self.app_config(self.APP_TEST), runs)
        self.assertEqual(code, 0, payload)

    def test_RUN_HASH_AC02_same_command_set_twice_required_once(self) -> None:
        # Control: the spec and the app set the same command; one run is enough.
        runs = [verify(self.SPEC_TEST, MASKED_TEST)]
        code, payload = self.done(self.SPEC_TEST, self.app_config(self.SPEC_TEST), runs)
        self.assertEqual(code, 0, payload)

    def test_RUN_HASH_AC02_check_config_other_hash_is_not_spec_own_test(self) -> None:
        # F4 (VERIFY-CHECK-AC03): with `check`, a run with the spec test's masked
        # text but another hash is not the spec's own test run, so done is refused.
        # RUN-HASH-AC02: that run is the app's configured `test`, so it matches a
        # configured command and the mismatch message must not be added.
        config = self.app_config(self.APP_TEST, SECRET_CHECK)
        runs = [verify(SECRET_CHECK, MASKED_CHECK), verify(self.APP_TEST, MASKED_TEST)]
        code, payload = self.done(self.SPEC_TEST, config, runs)
        self.assertEqual(code, 1, payload)
        message = self.message(payload, "done_verify_missing")
        self.assertIn("spec's `test` command", message)
        self.assertNotIn(MISMATCH, message)

    def test_RUN_HASH_AC02_check_config_forged_run_gets_mismatch_message(self) -> None:
        # RUN-HASH-AC02: with `check`, a run with the spec test's masked text whose
        # hash matches no configured command gets the mismatch message.
        config = self.app_config(self.APP_TEST, SECRET_CHECK)
        runs = [verify(SECRET_CHECK, MASKED_CHECK), verify(FORGED_TEST, MASKED_TEST)]
        code, payload = self.done(self.SPEC_TEST, config, runs)
        self.assertEqual(code, 1, payload)
        message = self.message(payload, "done_verify_missing")
        self.assertIn("spec's `test` command", message)
        self.assertIn(MISMATCH, message)

    def test_RUN_HASH_AC02_unrelated_problem_gets_no_mismatch_message(self) -> None:
        # The spec and app tests share masked text but differ in hash; a passing
        # run of either one matches a configured command, so a refusal for an
        # unrelated reason (no lint run) must not add the mismatch message.
        config = self.app_config(self.APP_TEST) + f'lint = "{SECRET_LINT}"\n'
        for only in (self.SPEC_TEST, self.APP_TEST):
            with self.subTest(only=only):
                code, payload = self.done(self.SPEC_TEST, config, [verify(only, MASKED_TEST)])
                self.assertEqual(code, 1, payload)
                message = self.message(payload, "done_verify_missing")
                self.assertNotIn(MISMATCH, message)


if __name__ == "__main__":
    unittest.main()
