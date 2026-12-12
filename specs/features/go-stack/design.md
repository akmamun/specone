# Design: specone recognises Go projects (GO-STACK)

## Host plan

None.

## Approach

New `detect_go` in `stack/go.py`, same shape as `detect_python`/`detect_node`: reads `go.mod` via `AppFiles` and returns an `EcosystemResult("go")`. Runtime from the `go` line; `toolchain` kept as written; module path and test glob are new fields; test command `go test ./...`, lint `go vet ./...`. `detect_app` merges Go after Node. The red-run check gets the Go `[build failed]` and `[setup failed]` signatures and a no-tests rule (a failing run that found no tests and has no `--- FAIL:` line). Trace gets `**/*_test.go` and treats a leading `Test` as a word boundary, so `TestTICKET_TAGS_AC01` reads as `TICKET-TAGS-AC01`.

Rejected: reading `require` blocks into stack-deps (no AC needs it; GO-AUDIT reads them); running `go env`/`go version` (the spec says Go is never run); a command-gated regex like PYTEST_RE (Go is often run through `make`, so we match the output); toolchain as a second runtime row (it would change the Runtime table for every app).

Risks: a multi-package run printing `[no test files]` next to a real failure (handled: the no-tests rule needs no `--- FAIL:` line). The `Test` boundary also changes trace for a Python `class TestFOO_AC01`, for the better. `trace.py` is not in the spec's `code:` list but AC03 needs it; done adds it with `map --fill`.

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/src/specone/stack/go.py | New: `detect_go` | GO-STACK-AC01 |
| plugin/cli/src/specone/stack/apps.py | `go.mod` marker in `is_marker` | GO-STACK-AC01 |
| plugin/cli/src/specone/stack/model.py | `Ecosystem` + "go"; `module`, `toolchain`, `test_files` on EcosystemResult/AppStack | GO-STACK-AC01 |
| plugin/cli/src/specone/stack/detect.py | merge `detect_go`; `RUNTIME_FILES["go"] = "go.mod"` | GO-STACK-AC01 |
| plugin/cli/src/specone/stack/stackmd.py | Go module and Test files lines | GO-STACK-AC01 |
| docs/schemas/stack-1.schema.json | "go" in enums; `module`, `toolchain`, `test_files` | GO-STACK-AC01 |
| docs/schemas/init-1.schema.json | "go" in the language enum | GO-STACK-AC01 |
| plugin/cli/src/specone/modules.py | a `go` module finder for `apps` knowledge mode | GO-STACK-AC01 |
| plugin/cli/src/specone/workflow.py | Go collection signatures and the no-tests rule | GO-STACK-AC02 |
| specs/features/cli-trace/spec.md | History line (AC text unchanged) | GO-STACK-AC03 |
| plugin/cli/src/specone/trace.py | `**/*_test.go` glob; `Test` prefix boundary | GO-STACK-AC03 |
| plugin/skills/implement/full-lane.md | the CLI-TRACE default list gains `**/*_test.go` | GO-STACK-AC03 |
| plugin/cli/src/specone/templates/skills/specone-implement/full-lane.md | generated (`make skills`) | GO-STACK-AC03 |
| plugin/cli/ARCHITECTURE.md | default glob list | GO-STACK-AC03 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib `re`, `dataclasses`, `pathlib` | >=3.11 | stack.md |
| go.mod `module`/`go`/`toolchain` lines; `go test` `[build failed]`, `[setup failed]`, `[no test files]`, `no tests to run` | Go 1.21+ formats | Go module reference (go.dev/ref/mod) and `go test` output, from the spec text; Go is not in stack.md |

## New dependencies

None.

## Tasks

- [x] 1.1 Write failing tests in plugin/cli/tests/test_go_stack.py: go.mod gives the Go version, toolchain, module, commands, test glob and stack.md lines; no go.mod means not Go; `[build failed]`, `[setup failed]` and a failing no-tests run without `--- FAIL:` are collection errors, a `--- FAIL:` run is not; `func TestTICKET_TAGS_AC01_x` and a `// TICKET-TAGS-AC01` comment in a `_test.go` file count for the AC (covers: GO-STACK-AC01, GO-STACK-AC02, GO-STACK-AC03; reuse: stack test fixtures (plugin/cli/tests/test_stack.py))
- [x] 1.1.1 Update test_CLI_TRACE_AC01_default_globs_match for `**/*_test.go`; History line in CLI-TRACE (covers: GO-STACK-AC03; reuse: the existing test (plugin/cli/tests/test_trace.py:215))
- [x] 2.1 Add the `go.mod` marker and the model fields (covers: GO-STACK-AC01; reuse: is_marker (plugin/cli/src/specone/stack/apps.py:57), EcosystemResult (plugin/cli/src/specone/stack/model.py:189))
- [x] 2.2 Add `detect_go` (covers: GO-STACK-AC01; reuse: detect_node (plugin/cli/src/specone/stack/node.py:194), AppFiles (plugin/cli/src/specone/stack/files.py:215), invalid_warning (plugin/cli/src/specone/stack/model.py:319))
- [x] 2.3 Merge into `detect_app`, render in stack.md, update the schemas (covers: GO-STACK-AC01; reuse: detect_app (plugin/cli/src/specone/stack/detect.py:287), render_stack_md (plugin/cli/src/specone/stack/stackmd.py:44))
- [x] 3.1 Add the Go signatures and the no-tests rule (covers: GO-STACK-AC02; reuse: COLLECTION_SIGNATURES (plugin/cli/src/specone/workflow.py:1773), collection_error (plugin/cli/src/specone/workflow.py:1798))
- [x] 4.1 Add `**/*_test.go` and the `Test` boundary; the same glob in full-lane.md (then `make skills`) and ARCHITECTURE.md (covers: GO-STACK-AC03; reuse: DEFAULT_TEST_GLOBS (plugin/cli/src/specone/trace.py:28), find_ac_refs (plugin/cli/src/specone/trace.py:378))
- [ ] 5.1 Write failing tests for the task-review fixes: `specone init` in `apps` knowledge mode on a go.mod project exits 0 and lists Go modules; a failing run with `[no test files]` and a `FAIL\t<pkg>` or `panic:` line (no `--- FAIL:`) is a normal failure, while a failing run with only no-tests lines is a collection error; go.mod `module (` block form and a quoted module path give the module; a module or toolchain token outside the module-path character set or over 300 characters is not written; stack.md shows the toolchain in backticks; the `no_apps` warning names Go (covers: GO-STACK-AC01, GO-STACK-AC02; reuse: test_go_stack.py helpers (plugin/cli/tests/test_go_stack.py))
- [ ] 5.2 Fix: a `go` finder in modules.py (package folders with `.go` files), the no-tests rule needs no `FAIL` package line and no `panic:` line, module block and quoted forms, the token check, toolchain in backticks, the `no_apps` text; History line in CLI-TRACE for the `Test` prefix boundary (covers: GO-STACK-AC01, GO-STACK-AC02, GO-STACK-AC03; reuse: node finder (plugin/cli/src/specone/modules.py:329), collection_error (plugin/cli/src/specone/workflow.py:1798))
