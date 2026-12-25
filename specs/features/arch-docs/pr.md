feat(ARCH-DOCS): Architecture docs and diagrams that match the code, kept true by tests

## What changed

The CLI and review Action architecture docs, PROJECT_BRIEF and the
cli-json Refusals section now match the code, checked by
`plugin/cli/tests/test_arch_docs.py` (code read with `ast`). New diagrams:
module layers and the state machine for both lanes (tested), and a
hand-written review Action flow. The docs site draws mermaid from one
vendored, SHA-pinned file (mermaid 11.17.2), with no third-party request.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| ARCH-DOCS-AC01 | The import rule in both architecture docs is true | plugin/cli/tests/test_arch_docs.py |
| ARCH-DOCS-AC02 | Providers and the module map match the code | plugin/cli/tests/test_arch_docs.py |
| ARCH-DOCS-AC03 | Facts and refusal codes in ARCHITECTURE.md are the code's | plugin/cli/tests/test_arch_docs.py |
| ARCH-DOCS-AC04 | PROJECT_BRIEF matches the code | plugin/cli/tests/test_arch_docs.py |
| ARCH-DOCS-AC05 | The state machine is drawn from `state.allowed_moves` | plugin/cli/tests/test_arch_docs.py |
| ARCH-DOCS-AC06 | The docs site draws mermaid from one vendored, pinned file | plugin/cli/tests/test_arch_docs.py |

## Red and green

| Phase | Command | Exit | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=ARCH-DOCS` | 2 | 2026-12-25T06:32:40Z |
| green | `make -C ../.. test-spec SPEC=ARCH-DOCS` | 0 | 2026-12-25T06:43:48Z |
| red (review fix F1) | `make -C ../.. test-spec SPEC=ARCH-DOCS` | 2 | 2026-12-25T06:48:47Z |
| green (review fix F1) | `make -C ../.. test-spec SPEC=ARCH-DOCS` | 0 | 2026-12-25T06:49:16Z |
| verify | `make -C ../.. check` | 0 | 2026-12-25T08:15:07Z |

## Review

Review: 4 findings; by severity: blocker 0, major 1, minor 3, nit 0; by lens: spec-compliance 4; open 0, fixed 4, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-25-arch-docs.md](changes/2026-12-25-arch-docs.md)
