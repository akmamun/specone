# Design: Match recorded runs by the raw command's hash (RUN-HASH)

## Host plan

None.

## Approach

- `workflow.py` gains `command_sha256(cmd)`
  (`hashlib.sha256(cmd.strip(" \t\n").encode("utf-8", "surrogateescape")).hexdigest()`,
  only shell whitespace, so the hash is of what the shell runs)
  and `same_command(run, masked, sha)`, `same_run(first, second)` and
  `run_key(run, index, commands)`: a run with
  `command_sha256` matches only on an equal, valid hash (`[0-9a-f]{64}`
  fullmatch, else never matches); a run without one falls back to masked
  text (AC03).
- `run_testrun` stores `command_sha256` next to the masked `command` (AC01);
  context and handoff pass the record through unchanged (`context.py:592`,
  `context.py:1288`), so only schemas and docs change there.
- `configured_tests` / `_verify_commands` return `(masked, sha)` pairs,
  deduplicated by hash; every guard and `_run_notes` compares through
  `same_command`; latest-run grouping keys on `run_key` (AC02).
- When a masked match is refused for a hash mismatch, append "a run with the
  same masked text used a different command" to `red_green_missing` /
  `done_verify_missing`, and to `green_missing` (`--no-behavior-change`) through the same `_masked_mismatch` helper.
- Rejected: storing the raw command (leaks secrets); a new module (one
  caller file); hashing the masked text (does not fix the collision).
- Grouping: a hashless run groups with the configured command of the same
  masked text (AC03); each malformed-hash run is its own group, so it never
  hides or replaces another run.

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/src/specone/workflow.py | hash helpers; record field; all comparisons | RUN-HASH-AC01, RUN-HASH-AC02, RUN-HASH-AC03 |
| docs/schemas/testrun-1.schema.json | optional `command_sha256` string in run | RUN-HASH-AC01 |
| docs/schemas/context-1.schema.json | optional `command_sha256` string in run | RUN-HASH-AC01 |
| docs/schemas/handoff-1.schema.json | optional `command_sha256` string in run | RUN-HASH-AC01 |
| docs/schemas/state-1.schema.json | optional `command_sha256` string in run | RUN-HASH-AC01 |
| docs/schemas/state-list-1.schema.json | optional `command_sha256` string in run | RUN-HASH-AC01 |
| docs/schemas/move-1.schema.json | optional `command_sha256` string in run | RUN-HASH-AC01 |
| docs/cli-json.md | list `command_sha256` | RUN-HASH-AC01 |
| specs/features/cli-workflow/spec.md | amended AC03, AC04, AC05 text + History line (owner re-approves) | RUN-HASH-AC02 |
| specs/features/verify-check/spec.md | amended AC03 text + History line (owner re-approves) | RUN-HASH-AC02 |
| specs/features/no-behavior-change/spec.md | amended constraint + History line (owner re-approves) | RUN-HASH-AC02 |
| plugin/cli/src/specone/state.py | mismatch message on `green_missing` | RUN-HASH-AC02 |
| plugin/cli/tests/test_run_hash.py | New: tests | RUN-HASH-AC01, RUN-HASH-AC02, RUN-HASH-AC03 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| python `hashlib.sha256`, `str.encode(..., "surrogateescape")`, `re.fullmatch` (stdlib) | >=3.11 | stack.md; code in plugin/cli/src/specone/adopt.py:116, adopt.py:832 |

## New dependencies

None.

## Tasks

Phase 1: record
- [x] 1.1 Write failing tests: testrun stores 64-hex `command_sha256` of the stripped raw command, `command` stays masked, field valid in all six schemas and listed in docs/cli-json.md (covers: RUN-HASH-AC01)
- [x] 1.2 Add `command_sha256` helper; store it in the `run_testrun` record (covers: RUN-HASH-AC01; reuse: record dict (plugin/cli/src/specone/workflow.py:1878), sha256 hexdigest as in plugin/cli/src/specone/adopt.py:1266)
- [x] 1.3 Add the optional field to the six schemas and docs/cli-json.md (covers: RUN-HASH-AC01; reuse: the optional `output_tail` string property (docs/schemas/testrun-1.schema.json:63))

Phase 2: compare
- [x] 2.1 Write failing tests: masked collision (`TOKEN=x;true;# pytest`) refused for red/green, the --no-behavior-change green check, done with and without `check`, and the note; grouping by hash; refusal message suffix (covers: RUN-HASH-AC02)
- [x] 2.2 Write failing tests: a hashless run matches by masked text; a malformed hash never matches (covers: RUN-HASH-AC03)
- [x] 2.3 Add `same_command` / `run_key` (hex check); `configured_tests` and `_verify_commands` return (masked, sha), deduplicated by hash (covers: RUN-HASH-AC02, RUN-HASH-AC03; reuse: configured_tests (plugin/cli/src/specone/workflow.py:476), hex fullmatch as in plugin/cli/src/specone/adopt.py:832)
- [x] 2.4 Use them in `_red_green_guard`, `green_since_implementing`, `_run_notes` with the mismatch suffix (covers: RUN-HASH-AC02, RUN-HASH-AC03; reuse: plugin/cli/src/specone/workflow.py:929, workflow.py:898, workflow.py:1698)
- [x] 2.5 Use them in `verify_problems` and `_check_problems`; group latest by `run_key`; mismatch suffix (covers: RUN-HASH-AC02, RUN-HASH-AC03; reuse: plugin/cli/src/specone/workflow.py:629, workflow.py:692)

Phase 3: specs
- [x] 3.1 Amend CLI-WORKFLOW-AC03/AC04/AC05, VERIFY-CHECK-AC03 and the NO-BEHAVIOR-CHANGE constraint text with History lines; the owner re-approves those three specs (covers: RUN-HASH-AC02; reuse: the dated History line format (specs/features/no-behavior-change/spec.md:132))

Phase 4: spec sync (reopen, owner-approved 2026-12-12)
- [x] 4.1 Write failing tests: the `--no-behavior-change` refusal (`green_missing`) adds the mismatch message for a green run with a configured test's masked text and another hash; the done guard adds the message only for a run that matches no configured command (two configured commands sharing masked text) (covers: RUN-HASH-AC02)
- [x] 4.2 Add the message to `green_missing` (state.py) and make `_masked_mismatch` skip runs that match any configured command (covers: RUN-HASH-AC02; reuse: `MASKED_MISMATCH` and `same_command` (plugin/cli/src/specone/workflow.py:520))
