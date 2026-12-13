feat(GO-STACK): specone recognises Go projects

## What changed

Go apps are detected from `go.mod` (text only): version, toolchain, module, `go test ./...`, `go vet ./...`, `**/*_test.go`, written to stack.md; Go packages are modules in `apps` knowledge mode. Go build/setup failures and no-tests runs are collection errors; real failures stay red. Go test files and `Test`-prefixed names prove ACs (CLI-TRACE gains `**/*_test.go`).

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| GO-STACK-AC01 | init detects a Go app | plugin/cli/tests/test_go_stack.py |
| GO-STACK-AC02 | A Go build failure is not a valid red run | plugin/cli/tests/test_go_stack.py |
| GO-STACK-AC03 | Go test names prove ACs | plugin/cli/tests/test_go_stack.py, plugin/cli/tests/test_trace.py |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red (first) | `make -C ../.. test` | 2 | 2026-12-12T16:22:51Z |
| green (last) | `make -C ../.. test` | 0 | 2026-12-12T16:52:56Z |

Verify: `make -C ../.. check` passed (exit 0).

## Review

- By severity: 1 blocker, 1 major, 4 minor, 4 nit.
- By lens: spec-compliance 9, security 1.
- 7 fixed, 3 open (F2 nit, F8 minor, F10 minor), 0 waived.

## Waivers

Waivers: none

## Change note

[changes/2026-12-12-go-stack.md](changes/2026-12-12-go-stack.md)
