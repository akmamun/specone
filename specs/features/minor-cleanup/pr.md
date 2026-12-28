feat(MINOR-CLEANUP): close open minor review findings from v0.34 and earlier

## What changed

- `docs/security.md` names the guard's two strict readings.
- PowerShell `=#` is a comment only after a `$name` assignment; any other form is read as code.
- README and `docs/index.md` link the red-and-green limit.
- The review Action notes each file whose sent text was cut at an open private key line, also when the request fails.
- The CLI secret mask runs from one `_MASK_PASSES` table.
- `specone init` skips file links (`init_path_link`) and writes with no-follow.
- `map --fill` at a root specs folder leaves out other specs' records.
- The reopen skill lists the special hand-over bullets first.
- Codex and Copilot CLI refusals for `--force` and `gh` approvals name the `!` form.
- The live check's git drops `GIT_*`; the CLI knowledge files fit their budget with current citations.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| MINOR-CLEANUP-AC01 | The guard's two strict readings are written down | `plugin/cli/tests/test_minor_cleanup.py` |
| MINOR-CLEANUP-AC02 | A lone `=#` in PowerShell argument mode is not a comment | `plugin/cli/tests/test_minor_cleanup.py` |
| MINOR-CLEANUP-AC03 | The README proof bullet links its limit | `plugin/cli/tests/test_minor_cleanup.py`, `plugin/cli/tests/test_docs_site_tidy.py` |
| MINOR-CLEANUP-AC04 | The review summary names a hunk cut by an open key line | `review/tests/test_minor_cleanup.py` |
| MINOR-CLEANUP-AC05 | Both mask copies use the same pass table | `plugin/cli/tests/test_minor_cleanup.py` |
| MINOR-CLEANUP-AC06 | init never writes through a file link | `plugin/cli/tests/test_minor_cleanup.py` |
| MINOR-CLEANUP-AC07 | `map --fill` leaves out other specs' records at a root specs folder | `plugin/cli/tests/test_minor_cleanup.py` |
| MINOR-CLEANUP-AC08 | The reopen skill puts the special hand-overs first | `plugin/cli/tests/test_minor_cleanup.py`, `plugin/cli/tests/test_skill_spec_review.py` |
| MINOR-CLEANUP-AC09 | Host refusals for `--force` and `gh` name the `!` form | `plugin/cli/tests/test_minor_cleanup.py` |
| MINOR-CLEANUP-AC10 | The live check's git runs only in its temp project | `plugin/cli/tests/test_minor_cleanup.py` |
| MINOR-CLEANUP-AC12 | The CLI knowledge files pass their own checks | `plugin/cli/tests/test_minor_cleanup.py` |

## Red and green

- red: `make -C ../.. test-spec SPEC=MINOR-CLEANUP`, exit 2, 2026-12-28T13:53:46Z (commit 2eabc58b); after the AC11 re-approval, exit 2, 2026-12-28T15:22:04Z, 16.1 s.
- green: `make -C ../.. test-spec SPEC=MINOR-CLEANUP`, exit 0, 2026-12-28T15:22:26Z, 13.4 s; after the F3 fix, exit 0, 2026-12-28T15:30:47Z (commit 57106fbf, 116 tests).
- verify: `make -C ../.. check`, exit 0, 2026-12-28T15:32:53Z, 604 s (commit 57106fbf).

## Review

4 findings; by severity: blocker 0, major 1, minor 3, nit 0; by lens: security 2, spec-compliance 2; open 3, fixed 1, waived 0.

Open: F1 and F2 (security, minor) and F4 (spec-compliance, minor); each fix would change an approved AC, so they are the owner's choice.

## Waivers

Waivers: none.

## Change note

[changes/2026-12-28-minor-cleanup.md](changes/2026-12-28-minor-cleanup.md)
