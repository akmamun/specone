# Design: Dependency audit, init and validate fixes from the v0.30.0 audit (FIX-DEPS-INIT)

## Host plan

None.

## Approach

Small fixes in place, each following the code that is already there (D0021).

- AC01: `read_requirements` (python.py:152) first joins lines that end in `\` into logical lines, keeping each one's first line number; text from the first ` --` (such as `--hash=`) is cut before `parse_requirement`.
- AC02: the lock readers reuse the registry checks the transitive walk already has. `read_python_lock` maps a non-registry name to ""; `resolve` then sets `resolved=None` with no pin fallback. `read_package_lock` and `read_yarn_lock` drop non-registry entries. `collect` (audit.py:455) emits a name-only row (`constraint: null`, reason `not a registry entry`); `_text` prints no constraint for it.
- AC03: `toml_str` (init.py:282) writes non-BMP characters as TOML `\UXXXXXXXX`; `launcher.tmpl` joins surrogate pairs in TARGET; the settings reads at init.py:776 and :819 also catch `RecursionError`. The `.cmd` launcher runs the same Python file.
- AC04: the `except` at audit.py:806 adds `http.client.HTTPException`.
- AC05: `apps_from_config` (detect.py:416) also rejects names with `\` or `:` and paths with `\` or a drive letter; `validate.run` calls it first, so a bad entry exits 1.
- AC06: `_check_multi_app(context, spec)`, called like `_check_requirement_form` (validate.py:820).
- AC07: `reports/` in `GITIGNORE_TEXT` and `GITIGNORE_LINES` (init.py:61-65); `_gitignore_file` already appends missing lines.

Rejected: a new `Dependency` field (changes the stack JSON); `ensure_ascii=False` in toml_str (leaves raw U+007F and lone surrogates); an error Issue in the stack check (STACK-DRIFT is frozen).

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/tests/test_fix_deps_init.py | New: tests for every AC | FIX-DEPS-INIT-AC01, FIX-DEPS-INIT-AC02, FIX-DEPS-INIT-AC03, FIX-DEPS-INIT-AC04, FIX-DEPS-INIT-AC05, FIX-DEPS-INIT-AC06, FIX-DEPS-INIT-AC07 |
| plugin/cli/src/specone/stack/python.py | Logical lines and option cut; "" lock value in resolve | FIX-DEPS-INIT-AC01, FIX-DEPS-INIT-AC02 |
| plugin/cli/src/specone/stack/locks.py | Lock readers use the registry checks | FIX-DEPS-INIT-AC02 |
| plugin/cli/src/specone/stack/node.py | skip exact-pin fallback for a non-registry lock entry | FIX-DEPS-INIT-AC02 |
| plugin/cli/src/specone/project.py | `app_for` and `spec_test` moved here so validate loads no command module | FIX-DEPS-INIT-AC06 |
| plugin/cli/src/specone/workflow.py | imports `app_for` and `spec_test` from project.py | FIX-DEPS-INIT-AC06 |
| plugin/cli/tests/test_audit.py | CLI-AUDIT-AC01 v1 lock test: a non-registry entry is now marked "" | FIX-DEPS-INIT-AC02 |
| plugin/cli/src/specone/audit.py | Name-only rows; catch HTTPException | FIX-DEPS-INIT-AC02, FIX-DEPS-INIT-AC04 |
| plugin/cli/src/specone/init.py | toml_str escapes; RecursionError; `reports/` | FIX-DEPS-INIT-AC03, FIX-DEPS-INIT-AC07 |
| plugin/cli/src/specone/templates/launcher.tmpl | Join surrogate pairs in TARGET | FIX-DEPS-INIT-AC03 |
| plugin/cli/src/specone/stack/detect.py | Stricter name and path rule | FIX-DEPS-INIT-AC05 |
| plugin/cli/src/specone/validate.py | Check [[apps]] in run; multi_app_tests | FIX-DEPS-INIT-AC05, FIX-DEPS-INIT-AC06 |
| docs/schemas/audit-1.schema.json | `not_checkable[].constraint` may be null | FIX-DEPS-INIT-AC02 |
| docs/cli-json.md | `multi_app_tests` warning code | FIX-DEPS-INIT-AC06 |
| plugin/cli/tests/test_init.py | CLI-INIT-AC03 ignore list gains `reports/` | FIX-DEPS-INIT-AC07 |
| specs/features/audit-transitive/spec.md | History line | FIX-DEPS-INIT-AC02 |
| specs/features/cli-init/spec.md | History line | FIX-DEPS-INIT-AC07 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| `http.client.HTTPException` (`IncompleteRead`, `BadStatusLine`) | Python >=3.11 | stack.md |
| `tomllib`, `json` (RecursionError on deep input), `re` | Python >=3.11 | stack.md |

## New dependencies

None.

## Tasks

### 1. Failing tests (no network)

- [x] 1.1 Write failing tests for AC01: hash-pinned, CRLF requirements file whose last line ends in `\`; versions, line numbers, OSV queries through a fake fetch, stack.md (covers: FIX-DEPS-INIT-AC01; reuse: AuditTestCase (plugin/cli/tests/test_audit.py:120))
- [x] 1.2 Write failing tests for AC02: one non-registry direct dependency per lockfile kind; name-only row; never sent; no version in stack.md (covers: FIX-DEPS-INIT-AC02; reuse: AuditTestCase (plugin/cli/tests/test_audit.py:120))
- [x] 1.3 Write failing tests for AC03: emoji app folder parses with tomllib; non-BMP CLI path and `--version` exits 0; 100,000-deep settings.json warning, byte-identical, no traceback (covers: FIX-DEPS-INIT-AC03; new pattern: no existing non-BMP init test)
- [x] 1.4 Write failing tests for AC04: urlopen raises IncompleteRead and BadStatusLine (covers: FIX-DEPS-INIT-AC04; reuse: urlopen side_effect (plugin/cli/tests/test_audit.py:532))
- [x] 1.5 Write failing tests for AC05: each bad name or path for init, validate and stack detect; exit 1, message, files unchanged; `a..b` valid (covers: FIX-DEPS-INIT-AC05; reuse: run_cli (plugin/cli/tests/test_audit.py:142))
- [x] 1.6 Write failing tests for AC06: warning, no-test wording, exit code unchanged, none with a spec test or in done/cancelled (covers: FIX-DEPS-INIT-AC06; reuse: run_cli (plugin/cli/tests/test_audit.py:142))
- [x] 1.7 Write failing tests for AC07: create, update and unchanged `.specone/.gitignore` (covers: FIX-DEPS-INIT-AC07; reuse: run_cli (plugin/cli/tests/test_audit.py:142))

### 2. Code

- [x] 2.1 Join logical lines and cut options in read_requirements (covers: FIX-DEPS-INIT-AC01; reuse: parse_requirement (plugin/cli/src/specone/stack/python.py:102))
- [x] 2.2 Lock readers use the registry checks; "" lock value in resolve; name-only rows (covers: FIX-DEPS-INIT-AC02; reuse: _toml_registry_entry (plugin/cli/src/specone/stack/locks.py:485), _npm_registry_entry (plugin/cli/src/specone/stack/locks.py:438))
- [x] 2.3 toml_str escapes, launcher TARGET join, RecursionError in both settings reads (covers: FIX-DEPS-INIT-AC03; new pattern: TOML rejects JSON surrogate escapes, no helper exists)
- [x] 2.4 Catch http.client.HTTPException in _http_fetch (covers: FIX-DEPS-INIT-AC04; reuse: OsvError mapping (plugin/cli/src/specone/audit.py:806))
- [x] 2.5 Stricter apps_from_config called from validate.run; _check_multi_app; `reports/`; History lines on AUDIT-TRANSITIVE and CLI-INIT (covers: FIX-DEPS-INIT-AC02, FIX-DEPS-INIT-AC05, FIX-DEPS-INIT-AC06, FIX-DEPS-INIT-AC07; reuse: apps_from_config (plugin/cli/src/specone/stack/detect.py:416), _gitignore_file (plugin/cli/src/specone/init.py:727))
