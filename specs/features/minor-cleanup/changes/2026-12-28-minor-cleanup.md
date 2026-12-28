# Change note: Close open minor review findings from v0.34 and earlier (MINOR-CLEANUP)

- Type: feature
- Date: 2026-12-28
- Spec: `specs/features/minor-cleanup/spec.md`
- Commit range: a156a05a..track/v035-cleanup (the spec's own commits are be6adc16..HEAD; the branch also holds the v0.34 work)
- Review: 4 findings; by severity: blocker 0, major 1, minor 3, nit 0; by lens: security 2, spec-compliance 2; open 3, fixed 1, waived 0.

## What changed

- `docs/security.md` names the guard's two strict readings and says they can refuse a harmless call on purpose.
- PowerShell: a `#` right after a lone `=` starts a comment only when a `$name` variable comes before the `=` (an assignment); every other form is read as code, so `Write-Output =# x; ...` no longer hides the rest of the line.
- The README proof bullet and the "not the AI" sentence in `docs/index.md` link the red-and-green limit in the concepts page.
- The review Action adds one summary note per file whose sent text was cut at a private key line with no end line, also when the model request fails; no note when no request is sent.
- The CLI's secret mask runs from one `_MASK_PASSES` table, like the Action's.
- `specone init` skips planned files that are file links (new JSON code `init_path_link`), does not read the launcher through a link, and writes with no-follow.
- `specone map --fill` with specs at the project root leaves out other specs' `state.json` and `metrics.json`.
- The reopen skill lists the spec-sync and review hand-over bullets before the general reopen bullet.
- In Codex and Copilot CLI, a refused `--force` or `gh` pull request approval asks the owner to type `! <command>` in the prompt, with the terminal form in brackets; long or multi-line commands get only the terminal form.
- The live check's git commands drop the caller's `GIT_*` settings.
- The CLI knowledge files fit their token budget and cite current lines.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| MINOR-CLEANUP-AC01 | new | `plugin/cli/tests/test_minor_cleanup.py` |
| MINOR-CLEANUP-AC02 | new | `plugin/cli/tests/test_minor_cleanup.py` |
| MINOR-CLEANUP-AC03 | new | `plugin/cli/tests/test_minor_cleanup.py`, `plugin/cli/tests/test_docs_site_tidy.py` |
| MINOR-CLEANUP-AC04 | new | `review/tests/test_minor_cleanup.py` |
| MINOR-CLEANUP-AC05 | new | `plugin/cli/tests/test_minor_cleanup.py` |
| MINOR-CLEANUP-AC06 | new | `plugin/cli/tests/test_minor_cleanup.py` |
| MINOR-CLEANUP-AC07 | new | `plugin/cli/tests/test_minor_cleanup.py` |
| MINOR-CLEANUP-AC08 | new | `plugin/cli/tests/test_minor_cleanup.py`, `plugin/cli/tests/test_skill_spec_review.py` |
| MINOR-CLEANUP-AC09 | new | `plugin/cli/tests/test_minor_cleanup.py` |
| MINOR-CLEANUP-AC10 | new | `plugin/cli/tests/test_minor_cleanup.py` |
| MINOR-CLEANUP-AC12 | new | `plugin/cli/tests/test_minor_cleanup.py` |

## Decisions made during the work

- Owner, 2026-12-28: AC11 (adding missing `tests:` entries to four done specs) was dropped: a done spec's `tests:` front matter is part of its approval, and trace finds those tests by AC ID. The spec was re-approved without it.
- After the re-approval the red run was recorded again with the code files reset to the test commit (2eabc58b) in the working tree, then restored; green followed on the unchanged code.
- Review F3 (major: `map.py` repeated the record file list of `tools.py`) was fixed as a no-behavior-change refactor.
- F1, F2 (security, minor) and F4 (spec-compliance, minor) stay open: each fix would change the text of an approved AC (AC02, AC09, AC08), so they are the owner's choice.
- Forced moves: none. Waivers: none.

## Follow-ups

- F1: count `$name =#` as a comment only when `$name` starts a statement (needs an AC02 amendment).
- F2: offer the `!` form only for a single simple command with no shell operators (needs an AC09 amendment).
- F4: AC08 says each bullet's text is unchanged, but two words had to change so "as the first case" and "validate as above" still point at the right bullet; amend AC08 or accept.
