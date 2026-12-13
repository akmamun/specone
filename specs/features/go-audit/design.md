# Design: specone audit checks Go modules (GO-AUDIT)

## Host plan

None.

## Approach

Follow the Python path: the detector emits `Dependency` (python.py:343 `resolve`), a lock reader in locks.py (locks.py:21), audit maps the ecosystem (audit.py:43). go.py reads go.mod `require` (single line and block, `// indirect` goes to group `indirect`) and `replace`; the version comes from go.sum (`<mod> <ver>[/go.mod] h1:`, `/go.mod` lines skipped, deduplicated), else the require version (exact in Go), resolved_from go.mod. `replace X => Y vZ` queries Y vZ; `=> ./path` or `../path` gives resolved None (audit lists it under not_checkable, which is the note). No go.sum gives a new `lock_missing` warning. audit.py: add `"go": "Go"`; pseudo-versions already pass REGISTRY_VERSION_RE (audit.py:48). Versions are sent as written: a live OSV query (2026-12-12) returned the same advisories for `v0.3.7` and `0.3.7`, and accepted `v3.2.0+incompatible`.

Rejected: query every go.sum version (go.sum keeps versions outside the build list: false advisories); run `go list -m all` (spec: no Go toolchain); a separate Go collector in audit.py (a second pattern; `collect` at audit.py:109 already fits).

Side effect: Go dependencies now show in stack-deps.md.

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/src/specone/stack/locks.py | `read_go_sum` returns a set of (module, version) | GO-AUDIT-AC01 |
| plugin/cli/src/specone/stack/go.py | read require/replace, build Dependency, `lock_missing` warning | GO-AUDIT-AC01, GO-AUDIT-AC02 |
| plugin/cli/src/specone/stack/model.py | `lock_missing` in WarningCode | GO-AUDIT-AC02 |
| plugin/cli/src/specone/audit.py | ECOSYSTEMS `go: Go` | GO-AUDIT-AC01 |
| docs/schemas/audit-1.schema.json | `Go` / `go` in the ecosystem enums | GO-AUDIT-AC01 |
| docs/schemas/stack-1.schema.json | `lock_missing` code | GO-AUDIT-AC02 |
| docs/cli-json.md | `lock_missing` code | GO-AUDIT-AC02 |
| docs/schemas/init-1.schema.json | `lock_missing` code | GO-AUDIT-AC02 |
| plugin/cli/src/specone/stack/detect.py | warning order names `lock_missing` | GO-AUDIT-AC02 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib `re` | >=3.11 | stack.md |
| OSV `/v1/query`, `/v1/querybatch`, ecosystem `Go` | v1 API | existing client in audit.py; live query 2026-12-12 (with and without `v`, `+incompatible`) |

## New dependencies

None.

## Tasks

- [x] 1.1 Write failing tests in plugin/cli/tests/test_go_audit.py: go.sum plus go.mod (block, single line, indirect, `/go.mod` lines, duplicates, `replace => Y vZ`) give `Go` queries; a fake-transport advisory has the same fields and fixed versions as Python and npm; a pseudo-version is queried as written; a local replace is in not_checkable; no go.sum gives a `lock_missing` warning and exit 0 (covers: GO-AUDIT-AC01, GO-AUDIT-AC02; reuse: fake transport (plugin/cli/tests/test_audit.py))
- [x] 2.1 `read_go_sum` in locks.py (covers: GO-AUDIT-AC01; reuse: read_python_lock (plugin/cli/src/specone/stack/locks.py:21))
- [x] 2.2 go.py: parse require and replace, resolve, add dependencies and the `lock_missing` warning; WarningCode in model.py (covers: GO-AUDIT-AC01, GO-AUDIT-AC02; reuse: resolve (plugin/cli/src/specone/stack/python.py:343))
- [x] 2.3 audit.py ECOSYSTEMS `go: Go`; schema enums; cli-json.md code (covers: GO-AUDIT-AC01, GO-AUDIT-AC02; reuse: collect (plugin/cli/src/specone/audit.py:109))
- [x] 3.1 Write failing tests for the task-review fixes: `specone init --json` on a Go app with requires and no go.sum matches init-1 (with `lock_missing`); a require or replace line with an odd shape or unsafe token gives a `manifest_invalid` warning naming go.mod and its line (no value echoed); the audit text no longer says "direct dependencies only" when Go indirect modules were checked (covers: GO-AUDIT-AC01, GO-AUDIT-AC02; reuse: test_go_audit.py helpers (plugin/cli/tests/test_go_audit.py))
- [x] 3.2 Fix: init-1 enum, warning for odd lines via `app.fail`, audit text and Query docstring, locks.py and detect.py docstrings (covers: GO-AUDIT-AC01, GO-AUDIT-AC02; reuse: app.fail (plugin/cli/src/specone/stack/go.py:202))
