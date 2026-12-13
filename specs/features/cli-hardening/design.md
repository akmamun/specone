# Design: CLI hardening from the v0.21.0 audit (CLI-HARDENING)

## Host plan

None.

## Approach

Fix each finding where it happens, using existing helpers: `read_text_bounded` for reads; `SpeconeError` naming the project-relative file for bad shapes; `json.loads(parse_constant=...)` that rejects NaN/Infinity, plus `allow_nan=False` in `write_json_atomic`. The duplicate-ID check goes in `find_spec(..., writes=True)`, only at write call sites (AC06 leaves read-only commands alone). The new `secrets.mask_local_paths` masks the stored run only, so `command_sha256` and the raw output stay as they are. The waiver field is `acceptance` in the stored finding (spec says `accepted`). AC04 adds an init warning code `record_unreadable` for a skipped upgrade file.

Rejected: the duplicate check in `spec_folder`/`record_file` (it would change status/context/validate); a TOML writer package (new dependency); masking in the state writer for every field (bigger than AC08).

Risk: pre-hash runs match by masked text, so masking leaves `_configured` (workflow.py:478) on `mask_secret_values` only.

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/tests/test_cli_hardening.py | New: tests for AC01-AC08 and AC11 | CLI-HARDENING-AC01 |
| plugin/cli/src/specone/audit.py | `_sarif_target` refuses specone paths, exit 2 | CLI-HARDENING-AC01 |
| plugin/cli/src/specone/state.py | load_state item checks, NaN constants; write_json_atomic allow_nan=False; find_spec writes= | CLI-HARDENING-AC02, CLI-HARDENING-AC03, CLI-HARDENING-AC06 |
| plugin/cli/src/specone/metrics.py | load_metrics entry checks; `_bad_stat` caps floats; writes=True | CLI-HARDENING-AC02, CLI-HARDENING-AC03, CLI-HARDENING-AC06 |
| plugin/cli/src/specone/findings.py | load_findings summary/waiver/acceptance; bounded `_read_input`; writes=True | CLI-HARDENING-AC02, CLI-HARDENING-AC04, CLI-HARDENING-AC06 |
| plugin/cli/src/specone/upgrade.py | bounded read, RecursionError to SpeconeError, skip warning | CLI-HARDENING-AC02, CLI-HARDENING-AC04 |
| plugin/cli/src/specone/init.py | bounded `.gitmodules`; shows upgrade warnings | CLI-HARDENING-AC04 |
| docs/cli-json.md | `record_unreadable` warning code | CLI-HARDENING-AC04 |
| docs/schemas/init-1.schema.json | `record_unreadable` warning code | CLI-HARDENING-AC04 |
| plugin/cli/src/specone/map.py | bounded read; CRLF kept | CLI-HARDENING-AC04 |
| plugin/cli/src/specone/workflow.py | run_new one-line checks and fullmatch; writes=True for lane and testrun; masked record | CLI-HARDENING-AC05, CLI-HARDENING-AC06, CLI-HARDENING-AC08 |
| plugin/cli/src/specone/secrets.py | `mask_local_paths` | CLI-HARDENING-AC08 |
| plugin/cli/src/specone/stack/cmd.py | `set_test_command`: header regex, last key, CRLF, tomllib check | CLI-HARDENING-AC07 |
| plugin/cli/src/specone/stack/go.py | check the `go` value | CLI-HARDENING-AC11 |
| .github/workflows/ci.yml | `!= 'false'`; job `if: ${{ !cancelled() }}` | CLI-HARDENING-AC09 |
| plugin/cli/tests/test_ci_hygiene.py | STEP_IF and job-if test | CLI-HARDENING-AC09 |
| specs/features/ci-hygiene/spec.md | History line | CLI-HARDENING-AC09 |
| plugin/cli/src/specone/context.py | `next <ID>` reports an unreadable metrics.json cleanly | CLI-HARDENING-AC02 |
| plugin/cli/tests/test_workflow.py | expect the masked stored command | CLI-HARDENING-AC08 |
| plugin/cli/tests/test_skill_verify.py | expect the masked stored command | CLI-HARDENING-AC08 |
| plugin/cli/tests/test_hardening.py | masked command; bad history item gives a clean error | CLI-HARDENING-AC02 |
| plugin/cli/tests/test_skill_review.py | a bad runs item gives a clean error | CLI-HARDENING-AC02 |
| specs/features/cli-metrics/spec.md | History line | CLI-HARDENING-AC02 |
| specs/features/skill-review/spec.md | History line | CLI-HARDENING-AC02 |
| plugin/cli/tests/git_support.py | copy_specone from `git ls-files plugin/` (test helper, written by the test-writer) | CLI-HARDENING-AC10 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib (json parse_constant, allow_nan) | >=3.11 | stack.md; https://docs.python.org/3.11/library/json.html |
| tomllib | >=3.11 | stack.md; plugin/cli/src/specone/stack/cmd.py:8 |
| str.splitlines, re.fullmatch | >=3.11 | stack.md |

## New dependencies

None.

## Tasks

- [x] 1.1 Write failing tests in test_cli_hardening.py: audit --sarif refusals (specs-dir-as-root case included); bad metrics/state/sarif shapes and deep nesting; NaN, 1e999 and floats over 10^15 (covers: CLI-HARDENING-AC01, CLI-HARDENING-AC02, CLI-HARDENING-AC03; reuse: test_audit.py and test_metrics_baseline.py helpers (plugin/cli/tests/test_audit.py))
- [x] 1.2 Write failing tests: symlink, FIFO and oversize input for findings/audit/map/init/upgrade; stdin limit; map CRLF; new line breaks; duplicate IDs for each write command (covers: CLI-HARDENING-AC04, CLI-HARDENING-AC05, CLI-HARDENING-AC06; reuse: run_cli (plugin/cli/tests/test_init.py))
- [x] 1.3 Write failing tests: config comment, array and CRLF cases; testrun masking incl. `<root>2`; go.mod `go` values (covers: CLI-HARDENING-AC07, CLI-HARDENING-AC08, CLI-HARDENING-AC11; reuse: test_go_stack.py helpers (plugin/cli/tests/test_go_stack.py))
- [x] 1.4 Update test_ci_hygiene.py STEP_IF and add the job-if test; rewrite git_support.copy_specone from `git ls-files -z plugin/` (skip missing files) with a test using an untracked and a deleted file (covers: CLI-HARDENING-AC09, CLI-HARDENING-AC10; reuse: copy_specone (plugin/cli/tests/git_support.py:115))
- [x] 2.1 audit.py `_sarif_target` refusals, exit 2 (covers: CLI-HARDENING-AC01; reuse: SARIF_NAME (plugin/cli/src/specone/spec.py:21))
- [x] 2.2 state.py load_state checks, parse_constant, allow_nan, `find_spec(writes=)` naming both folders (covers: CLI-HARDENING-AC02, CLI-HARDENING-AC03, CLI-HARDENING-AC06; reuse: load_state (plugin/cli/src/specone/state.py:416), find_spec (plugin/cli/src/specone/state.py:212))
- [x] 2.3 metrics.py entry checks, float cap, writes=True (covers: CLI-HARDENING-AC02, CLI-HARDENING-AC03, CLI-HARDENING-AC06; reuse: _bad_stat (plugin/cli/src/specone/metrics.py:319))
- [x] 2.4 findings.py load_findings checks; `_read_input` bounded, stdin capped; writes=True (covers: CLI-HARDENING-AC02, CLI-HARDENING-AC04, CLI-HARDENING-AC06; reuse: read_text_bounded (plugin/cli/src/specone/secrets.py:365))
- [x] 2.5 upgrade.py bounded read and warnings; init.py shows them and reads `.gitmodules` bounded; docs and schema code (covers: CLI-HARDENING-AC02, CLI-HARDENING-AC04; reuse: read_text_bounded (plugin/cli/src/specone/secrets.py:365))
- [x] 2.6 map.py bounded read; newline style kept (covers: CLI-HARDENING-AC04; reuse: read_text_bounded (plugin/cli/src/specone/secrets.py:365))
- [x] 2.7 workflow.py run_new checks; writes=True for lane and testrun; secrets.mask_local_paths on the full output, then tail (covers: CLI-HARDENING-AC05, CLI-HARDENING-AC06, CLI-HARDENING-AC08; new pattern: no path-mask helper exists)
- [x] 2.8 stack/cmd.py set_test_command fixes and tomllib check (covers: CLI-HARDENING-AC07; reuse: set_test_command (plugin/cli/src/specone/stack/cmd.py:220))
- [x] 2.9 stack/go.py check the `go` value (covers: CLI-HARDENING-AC11; reuse: _token (plugin/cli/src/specone/stack/go.py:201))
- [x] 2.10 ci.yml step and job `if`; ci-hygiene History line (covers: CLI-HARDENING-AC09; reuse: os-tests job (.github/workflows/ci.yml:73))
- [x] 1.5 Update older tests to the approved CLI-HARDENING ACs: stored `command` compared masked (test_workflow.py CLI-WORKFLOW-AC04, test_skill_verify.py, test_hardening.py); a non-object history or runs item gives exit 1 naming the file (test_hardening.py CLI-METRICS-AC02, test_skill_review.py SKILL-REVIEW-AC01 scope edge inputs); History lines in CLI-METRICS and SKILL-REVIEW (covers: CLI-HARDENING-AC02, CLI-HARDENING-AC08; reuse: secrets.mask_local_paths (plugin/cli/src/specone/secrets.py))
- [x] 2.11 context.py: `next <ID>` reports a metrics.json or state.json that cannot be parsed (deep nesting) with exit 1 naming the file (covers: CLI-HARDENING-AC02; reuse: upgrade._migrated (plugin/cli/src/specone/upgrade.py:50))
- [ ] 1.6 Write failing tests for the task-review fixes: `new` refuses an owner or app ending with or being a line break; masking also covers a path after `/`, `file://`, `-I`, `-L`, `@` and other non-path characters but not a longer path that only ends with the root text, and the `\\`-escaped and mixed-separator Windows forms (string-level tests of mask_local_paths); a tokens `agents` value that is not a whole number of 0 or more up to 10^15 makes `metrics record` exit 1 naming the file; `state get` reports a refused metrics file instead of hiding it; a falsy non-object waiver or acceptance is refused; `read_bounded` refuses a symlink even without O_NOFOLLOW (patch it away); stdin over 1,000,000 bytes (multi-byte text) is refused; `map --fill` exits 1 naming a symlinked or oversize spec.md; config with a quoted-key header `[tool."a/b"]` after the app table and a one-element array line `["c"]` both get the test line after the app's last key; a `go` line with no value or several values gives the warning (covers: CLI-HARDENING-AC02, CLI-HARDENING-AC03, CLI-HARDENING-AC04, CLI-HARDENING-AC05, CLI-HARDENING-AC07, CLI-HARDENING-AC08, CLI-HARDENING-AC11; reuse: test_cli_hardening.py helpers (plugin/cli/tests/test_cli_hardening.py))
- [ ] 2.12 Fix the task-review findings in workflow.py, secrets.py, metrics.py, state.py, findings.py, upgrade.py (drop its own symlink copy), map.py, stack/cmd.py (also check the parsed app's `test` equals the command), stack/go.py (covers: CLI-HARDENING-AC02, CLI-HARDENING-AC03, CLI-HARDENING-AC04, CLI-HARDENING-AC05, CLI-HARDENING-AC07, CLI-HARDENING-AC08, CLI-HARDENING-AC11; reuse: read_bounded (plugin/cli/src/specone/secrets.py:455))
