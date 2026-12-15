# Change note: validate warns about requirements not in the standard form (REQ-WORDING)

- Type: feature
- Date: 2026-12-15
- Spec: `specs/features/req-wording/spec.md`
- Commit range: e4dc47a..HEAD

## What changed

- `specone validate` warns `requirement_form` for each requirement in `## Requirements` that does not read "When/While/If/Where <trigger>, the system shall <response>". The warning names the spec, the file and the requirement's first line, and quotes that line (cut to 200 characters, control characters written as `\xNN`). It never changes the exit code.
- Only specs with a `state.json` that are not `done` or `cancelled` are checked. Legacy specs (no `state.json`), generated specs (`specone adopt`), `deprecated` specs and specs whose state cannot be read are left alone. In this repository the check gives 0 warnings.
- docs/spec-format.md names the four openers; docs/cli-json.md and plugin/cli/ARCHITECTURE.md list the new code.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| REQ-WORDING-AC01 | changed | `plugin/cli/tests/test_req_wording.py` |
| REQ-WORDING-AC02 | changed | `plugin/cli/tests/test_req_wording.py` |

## Decisions made during the work

- Owner (akmamun), 2026-12-14: after a consistency review against v0.24.0, the spec was amended (legacy, generated and deprecated specs exempt; state from `state.json`; a requirement defined) and re-approved.
- Started in the quick lane; moved to the full lane when the three doc files took the branch to 5 files (`quick.max_files` 3). The red and green runs carried over (LANE-KEEPS-PROOF-AC01).
- Review: the quoted line is escaped and cut (security F2); the state test reuses `state_path`, the same test as the `legacy` label (F4).
- Owner, 2026-12-15, three spec-sync mismatches, each "change the spec": the Constraints now state the quoted-line cut and escape, that a top-level item starts at column 0, and that the check reads the section as the shared spec parser gives it. Each was re-approved.
- Open: F6 (minor; the cut and escape is now in the spec, but the finding stays open because its code file did not change again) and F3 (nit; the state path is resolved twice for a spec whose folder is not its lower-cased ID).
- No waivers and no forced moves.

## Follow-ups

- Optional: cache the resolved state path in the validate check context (F3).
- Optional: escape Unicode bidi and format characters in quoted lines, and quote `placeholder_text` lines the same way (security review note).
