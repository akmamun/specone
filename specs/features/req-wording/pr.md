feat(REQ-WORDING): validate warns about requirements not in the standard form

## What changed

- `specone validate` warns `requirement_form` for each requirement in `## Requirements` that does not read "When/While/If/Where <trigger>, the system shall <response>". The warning names the spec, the file and the requirement's first line, quoting that line (cut to 200 characters, control characters written as `\xNN`). It never changes the exit code.
- Only specs with a `state.json` that are not `done` or `cancelled` are checked; legacy, generated (`specone adopt`), `deprecated` specs and specs whose state cannot be read are left alone. This repository gives 0 warnings.
- docs/spec-format.md names the four openers; docs/cli-json.md and plugin/cli/ARCHITECTURE.md list the new code.
- Also on this branch: the 2026-12-14 amendments of INIT-NUDGE, STACK-DRIFT and STEP-KNOWLEDGE after the consistency review (re-approved), and DONE-LESSON cancelled.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| REQ-WORDING-AC01 | A requirement in another form is warned about | `plugin/cli/tests/test_req_wording.py` |
| REQ-WORDING-AC02 | Old and generated specs are left alone | `plugin/cli/tests/test_req_wording.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-14T15:32:56Z |
| green | `make -C ../.. test` | 0 | 2026-12-15T00:45:23Z |

## Review

Findings: major 1, minor 4, nit 1 (spec-compliance 4, security 2). Fixed 4, open 2 (F6 minor: the quoted-line cut and escape, now stated in the spec; F3 nit: the state path is resolved twice for a spec whose folder is not its lower-cased ID). Accepted 0, waived 0.

## Waivers

Waivers: none

## Change note

[specs/features/req-wording/changes/2026-12-15-req-wording.md](changes/2026-12-15-req-wording.md)
