# Design: Fix the small-fix check, raised waived findings, unmasked code and the launcher (AUDIT-FIXES)

## Host plan

None.

## Approach

- AC01: `_fix_run_reasons` keeps the app's `test` rule and adds one more way: scope `spec` plus an equal `command_sha256` of `spec_scoped_test` or `narrowed_test`, found now. A front matter `test` other than the app's `test` gets no second way. Before both, `_uncommitted` compares `.specone/config.toml` and `spec.md` with HEAD by content, index entry and `git diff --quiet HEAD`, so an ignored, untracked, skip-worktree or assume-unchanged file cannot hide a change; a failed `git` call counts as changed.
- AC02: the size check's list of left-out paths gets the spec folder's `review.sarif`; the test commit's list does not.
- AC03: `merge` gets one matching function for the four-step order. A report that a waiver covers changes nothing. `_same_as_problem` skips a waived finding when the named finding's lens, slug and file stay the same.
- AC04: three new patterns (typed or Go, default, escaped JSON) before the plain ones, and `=>` and `]=` as signs of the quoted name. Each pattern checks the secret name in a bounded lookahead, so a harmless outer assignment never hides a secret one inside its value. The plain quoted value may hold the other quote (CLI-FINDINGS-AC04, FA-04). Same text in both copies.
- AC04, amended 2026-12-29: the passes stay as they are, in the same order, but each mask is kept as a position in the original text. One last step, `_any_values`, finds every quoted value given to a secret name in the original text (`SECRET_ANY_RE` with `environ.get`, `const` and `str|None`, and the escaped JSON form) and adds those a pass missed, also when a pass took a quote or a name they need (review F4, F13 to F15, CLI-FINDINGS-AC04). It only adds positions, so nothing a pass masked can get readable again. Rejected: new passes in the table, or one pass for all forms (both let another value through in rare mixes of random text); finding the left values by their text (quadratic, and it misses a value whose quote a pass took, review F8 to F11).
- AC05: the launcher drops `sys.path[0]` (its own folder) before any import but `sys`, unless Python already left it out; it adds `-P` for Python 3.11 or newer.
- Rejected: accepting `scope: spec` alone (an edited state file could name any command); storing the severity in the waiver (no report changes a waived finding, so its own severity is enough); `-I` (hides a user install); refusing more commands in the guard (GUARD-PROSE).
- Risk: masking is on the path of every stored text, so the new patterns are bounded and timed on 1 MB of near matches.

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/src/specone/findings.py | red-run command, size check, matching order, `same_as` | AC01, AC02, AC03 |
| plugin/cli/src/specone/secrets.py | new masking forms | AC04 |
| review/src/specone_review/secrets.py | the same masking forms | AC04 |
| plugin/cli/src/specone/templates/launcher.tmpl | own folder out of `sys.path`, `-P` | AC05 |
| plugin/cli/src/specone/init.py | hash of the new launcher | AC05 |
| docs/cli-json.md | fixcheck and waiver rules | AC01, AC02, AC03 |
| docs/schemas/findings-fixcheck-1.schema.json | descriptions | AC01, AC02 |
| plugin/skills/implement/when-stuck.md | the undo keeps `review.sarif` | AC02 |
| plugin/cli/src/specone/templates/skills/specone-implement/when-stuck.md | copy by `make skills` | AC02 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib (`re`, `sys.flags.safe_path`, `-P`) | >=3.11 | stack.md; `-P` and `safe_path` are new in 3.11 |
| git CLI (`rev-parse`, `cat-file blob`, `diff --quiet`) | as used | plugin/cli/src/specone/secrets.py |

## New dependencies

None.

## Tasks

- [x] 1.1 Write failing tests for AC01 to AC05 (covers: AUDIT-FIXES-AC01, AUDIT-FIXES-AC02, AUDIT-FIXES-AC03, AUDIT-FIXES-AC04, AUDIT-FIXES-AC05)
- [x] 1.2 Red-run command and size check of `fixcheck`, docs, schema, skill text (covers: AUDIT-FIXES-AC01, AUDIT-FIXES-AC02; reuse: spec_scoped_test (plugin/cli/src/specone/workflow.py:498), narrowed_test (plugin/cli/src/specone/workflow.py:2703), same_command (plugin/cli/src/specone/workflow.py:529))
- [x] 1.3 Matching order of reports and `same_as` (covers: AUDIT-FIXES-AC03; reuse: _key (plugin/cli/src/specone/findings.py:602))
- [x] 1.4 New masking forms in both copies (covers: AUDIT-FIXES-AC04; reuse: _MASK_PASSES (plugin/cli/src/specone/secrets.py:282))
- [x] 1.5 Launcher without its own folder, hash and test copy (covers: AUDIT-FIXES-AC05; reuse: _shipped_launcher (plugin/cli/src/specone/init.py:1558))
- [x] 1.6 Failing tests, then the amended masking forms and finding F4 in both copies (covers: AUDIT-FIXES-AC04; reuse: _MASK_PASSES (plugin/cli/src/specone/secrets.py:319))
