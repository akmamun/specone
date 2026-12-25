# Design: Knowledge stays true after a feature is done (KNOWLEDGE-FRESH)

## Host plan

None.

## Approach

All four checks go in `knowledge.py`. They run in one pass over the
knowledge files, inside the existing `_sources_check` (renamed
`_knowledge_check`), so each knowledge file and each cited file is read
once per `validate` run. This keeps the FAST-STATUS "reads each file once"
property. `source_issues` keeps returning only `knowledge_source_missing`
errors, so its guard callers (`_knowledge_guard`) do not change.

- **AC01 `knowledge_source_moved`:** reuse `_citations` (`knowledge.py:65`)
  and extract the base lookup in `_exists` (`knowledge.py:115`) into
  `_resolve(project, bases, rel) -> Path | None`, so both rules find the
  file the same way. The entry is the `parse_patterns` block that holds
  the line in a pattern file (`is_patterns_file`). Anywhere else it is the
  citing line, plus the line above when the citing line holds only a
  source comment. Terms come from a new `_TERM_RE` (`` `([^`\r\n]+)` ``).
  Spaces are allowed, as in the glossary's `maxTurns: 80`, so
  `_BACKTICK_RE` (no whitespace) is not reused. Spans shorter than 3
  characters, `path:line` spans, spans with `/` and spans with `*` are
  dropped. A cited file's lines are cached in a dict for the run. The rule
  skips secret files (`is_secret`, never opened), non-regular files and
  files over `MAX_BYTES`. The nearest line is the one closest to the cited
  line that holds a term, the earlier one on a tie. The rule warns only
  when the file exists, the line is in range, the entry has terms and none
  of them is on the lines from line-3 to line+3. It returns nothing when
  spec IDs are given (the check already returns early). The guard reads
  only `knowledge_source_missing`, so the warning never blocks
  `knowledge record` or `done`.
- **AC04 `patterns_over_budget`:** for each `.specone/knowledge/apps/<app>/`
  folder, add up the characters of `patterns.md` and `patterns/*.md`, then
  compute `(chars + 3) // 4` (the formula of `context.tokens`,
  `context.py:108`). `knowledge.py` cannot import `context.py`, because
  `context.py` already imports `knowledge` (`context.py:23`), so the
  one-line formula is repeated with a CLI-CONTEXT-AC01 comment. The budget
  is `[knowledge] patterns_token_budget` when it is an int (not a bool)
  above 0, else 8,000. `workflow.config_int` is not used, because it
  raises on a bad value and the spec asks for a fallback. The hint
  mentions merging into `patterns.md` only when `patterns/*.md` exist. The
  common folder gets no budget check.
- **AC04 `pattern_heading_bad`:** for each `_HEADING_RE` heading in any
  pattern file (the app's and the common folder's `patterns.md`, plus the
  apps' `patterns/*.md`), warn on an odd backtick count or more than 80
  characters after `## `. Skip the starter placeholder (`<...>`), the same
  rule as `parse_patterns`.
- **AC04 `file_over_budget` exclusion:** in the budget loop at
  `context.py:370-378`, skip rows where `is_patterns_file(row["path"],
  folders)` is true. `folders` are the app folder and the common folder.
- **AC02:** text only. Edit `plugin/agents/knowledge-curator.md` (update
  mode: `action` add/replace/drop, `old`, `file` meaning, the heading rule)
  and `plugin/skills/done/knowledge.md` (apply replace/drop by exact
  `old`, skip when not found, fix `knowledge_source_moved` for changed
  files, list them in `--summary`). Then run `make skills` to regenerate
  the portable copies.
- **AC03:** a one-off merge by hand of the data under `.specone/knowledge/`
  (merge plan below). No command and no schema.
- **Data fix (Constraints):** check each `knowledge_source_moved` citation
  against the code. Re-cite it to the checked line, or drop the entry. The
  suggested line is never applied without a look.

Rejected alternatives: a separate check function for the new rules (it
reads every knowledge file a second time and breaks read-once); importing
`context.tokens` (import cycle); automatic re-citing (non-goal).

Risks: (1) the specs still to come in the batch move lines and add
per-spec files, so the merge and the re-citing are done last (build
order): tasks 1.x to 3.x are built and reviewed first; the AC03 repo test
stays red until v033 holds every other spec, then v033 is merged in, tasks
4.2 and 4.3 run, and only then the green run. (2) Reaching the 8,000 budget needs merging
and shortening, not only dropping repeats (see the open points).

## Files to change

| File | Change | ACs |
|---|---|---|
| `plugin/cli/src/specone/knowledge.py` | `_resolve` extracted from `_exists`; one-pass `_knowledge_check` with `knowledge_source_moved`, `patterns_over_budget`, `pattern_heading_bad`; `_TERM_RE`; docstring header | AC01, AC04 |
| `plugin/cli/src/specone/context.py` | skip pattern files in the `file_over_budget` loop | AC04 |
| `plugin/agents/knowledge-curator.md` | update mode: replace/drop items, `old`, `file`, heading rule; output shape adds `action`, `old` | AC02 |
| `plugin/skills/done/knowledge.md` | apply replace/drop; fix moved warnings for changed files; `--summary` lists them; "never add to the app's `patterns.md`" | AC02 |
| `plugin/skills/done/SKILL.md` | step 3: the curator's item fields add `action` and `old` | AC02 |
| `plugin/cli/src/specone/templates/skills/specone-done/SKILL.md` | regenerated by `make skills` | AC02 |
| `plugin/cli/src/specone/templates/skills/specone-done/{knowledge.md,references/knowledge-curator.md}`, `.../specone-init/references/knowledge-curator.md` | regenerated by `make skills` | AC02 |
| `docs/cli-json.md` | `specone.validate/1` row: the three codes, after `spec_test_same_as_app` | AC04 |
| `docs/guide.md` | `[knowledge]` row (line 294): `patterns_token_budget`, 8000 | AC04 |
| `specs/features/skill-done/spec.md`, `specs/features/patterns-per-spec/spec.md` | `Amended by KNOWLEDGE-FRESH` History lines (no AC rewrite) | AC02, AC03 |
| `specs/features/skill-done/spec.md`, `specs/features/cli-knowledge/spec.md` | History lines for the narrowed Constraint and non-goal | AC01, AC04 |
| `plugin/cli/tests/test_patterns_per_spec.py` | phrase "never edit the app's `patterns.md`" becomes "never add to the app's `patterns.md`" | AC02 |
| `plugin/cli/tests/test_knowledge_fresh.py` (new) | tests for AC01-AC04 | all |
| `.specone/knowledge/apps/cli/patterns.md`, `.specone/knowledge/apps/cli/patterns/` (every per-spec file removed) | one-off merge | AC03 |
| `.specone/knowledge/apps/action/patterns.md`, `.specone/knowledge/apps/action/patterns/` (every per-spec file removed) | one-off merge | AC03 |
| `.specone/knowledge/apps/cli/{architecture.md,integrations.md}` | re-cite or drop moved citations | AC01 (data) |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib `re`, `pathlib` | as in stack.md (no new API) | already used in `knowledge.py:11-15` |
| `specone.secrets.read_bounded`, `is_secret`, `is_regular_file` | in repo | `knowledge.py:27-33` |

## New dependencies

None.

## Tasks

- [x] 1.1 Write failing tests for AC01: moved citation warns with the nearest line and the earlier one on a tie; "no line holds one now"; in-window term is quiet; no-terms, line-less, secret and >1 MB entries are skipped; a cited file is read once; spec IDs give nothing; `knowledge record` is not blocked (covers: KNOWLEDGE-FRESH-AC01)
- [x] 1.2 Extract `_resolve`, add `_TERM_RE`, the entry builder and the moved rule in the one-pass check (covers: KNOWLEDGE-FRESH-AC01; reuse: `_citations` (plugin/cli/src/specone/knowledge.py:65), `_exists` (plugin/cli/src/specone/knowledge.py:115), `parse_patterns` (plugin/cli/src/specone/knowledge.py:612))
- [x] 2.1 Write failing tests for AC04: over budget with and without per-spec files (hint differs); budget from config, a bad value falls back to 8000; no budget check on common; odd backticks and >80-character headings in app and common files; a 3,000-token `patterns.md` gives no `file_over_budget`; `specone init` gives no `unread_setting` for `patterns_token_budget`; docs/guide.md and docs/cli-json.md name the keys and codes (covers: KNOWLEDGE-FRESH-AC04)
- [ ] 2.2 Add the budget and heading rules, and the context.py exclusion (covers: KNOWLEDGE-FRESH-AC04; reuse: `is_patterns_file` (plugin/cli/src/specone/knowledge.py:637), `_HEADING_RE` (plugin/cli/src/specone/knowledge.py:61))
- [ ] 2.3 Update docs/guide.md and the docs/cli-json.md validate/1 row (covers: KNOWLEDGE-FRESH-AC04; new pattern: docs text only, no code)
- [x] 3.1 Write failing text tests for AC02 on the agent, the done knowledge.md and every portable copy (covers: KNOWLEDGE-FRESH-AC02; reuse: the every-skill-copy text test (plugin/cli/tests/test_finding_same_as.py, the FINDING-SAME-AS pattern))
- [ ] 3.2 Edit the curator and done text, run `make skills`, change the PATTERNS-PER-SPEC test phrase, add the Amended by and History lines in SKILL-DONE, PATTERNS-PER-SPEC and CLI-KNOWLEDGE (covers: KNOWLEDGE-FRESH-AC02; new pattern: skill and agent text only, no code)
- [x] 4.1 Write a failing repo test for AC03: no `.specone/knowledge/apps/*/patterns/*.md`; each app's `patterns.md` starts `# Patterns (<app>)`; `specone validate --json` on this repo lists no `patterns_over_budget` or `pattern_heading_bad` (covers: KNOWLEDGE-FRESH-AC03)
- [ ] 4.2 Do the one-off merge by the procedure below, after every other v0.33 spec is merged into v033 (covers: KNOWLEDGE-FRESH-AC03; new pattern: a one-off data merge by hand, no code)
- [ ] 4.3 Re-cite or drop every `knowledge_source_moved` in every app, until `validate --json` lists none (covers: KNOWLEDGE-FRESH-AC01 outcome; new pattern: data fix by hand, no code)

## Merge procedure (AC03, repeatable)

Run it once, after `git merge v033` brings in every other spec:

1. List every `.specone/knowledge/apps/*/patterns/*.md` and count entries
   (`## ` headings) and tokens (all pattern files of the app, characters /
   4) per app. Write the counts into the Expected outcome Before column at
   verify.
2. Map each per-spec entry to a target entry of the starting map below.
   An entry from a file not in the map goes into the nearest target, or
   becomes a new entry.
3. Write each app's `patterns.md` fresh: `# Patterns (<app>)`, then the
   target entries in map order, in the entry form below. For each `Use:`
   citation, open the cited file and cite the line that shows the fact
   now; drop an entry whose fact the code no longer shows.
4. Drop superseded and repeated entries and entries that only restate an
   approved spec AC (AC03 as amended 2026-12-25).
5. `git rm` every per-spec file.
6. Run `specone validate --json`: no `patterns_over_budget`,
   `pattern_heading_bad` or `knowledge_source_moved` in any app; else
   shorten or re-cite and run it again (task 4.3 also covers
   `architecture.md` and `integrations.md`).

## Starting map (AC03)

Measured on 2026-12-25 at `a89fab47` (v033). Tokens are characters / 4,
the way the CLI counts them. Recount at step 1 above.

| App | Before: files (patterns.md + per-spec) | Entries | Tokens | After: files | Entries | Tokens (target) |
|---|---|---|---|---|---|---|
| cli | 65 (1 + 64) | 122 | 19,083 | 1 | 53 | at most 7,500 (budget 8,000) |
| action | 2 (1 + 1) | 8 | 1,125 | 1 | 8 | about 1,100 |

The spec says 60 cli files and 116 entries. Four files were added on
2026-12-25 (agent-loop, ci-queue-linux, docs-site-more, install-dist).
Any per-spec file that lands before the merge goes into the nearest
target below, or becomes a new entry.

Entry form after the merge: a heading of at most 80 characters with
balanced backticks, then `Use:` (a checked `path:line`), `Helper:` (one
short clause) and `Paths:`. There is no separate source comment when
`Use:` cites the code (AC01 counts that as the citation). The target is
about 140 tokens or less per entry. The file starts `# Patterns (cli)`.
Entries are ordered by theme, with no extra headings, because a `# `
line would be swallowed into the entry before it.

### cli: 122 entries become 53 (6 dropped, 116 merged into 53)

| # | Target entry | Sources (file: heading, shortened) | In |
|---|---|---|---|
| 1 | How we read git output as text | patterns.md: read git output | 1 |
| 2 | How we pick a spec's base and diff | stale-main: base branch; rules-build: since-the-branch-began start; rules-review: findings scope base, verify spec sync diff, review diffs renames and secrets | 5 |
| 3 | How we check for uncommitted feature files | patterns.md: same | 1 |
| 4 | How we call an external program and fake it in tests | spec-pr-sync: calls `gh`, test fakes `gh` | 2 |
| 5 | How we read an app's check command | patterns.md: same; agent-loop: `check` already runs the spec's test | 2 |
| 6 | How a validate check reads a spec's state | fast-status: state in a check, state when the spec is loaded | 2 |
| 7 | How validate checks read each file once | fast-status: shared test scan, tokens of a read file, reads each file once; pattern-paths: walk once | 4 |
| 8 | How we check that a path is inside a folder | fast-status: set lookup | 1 |
| 9 | How checks and guards load, and only their modules | fast-start: both | 2 |
| 10 | How validate quotes spec text and finds codes | req-wording; docs-match-cli | 2 |
| 11 | How a multi-step state move stays all or nothing | spec-amend: all or nothing, "specone amend" (cut heading); skill-fix: change type through amend | 3 |
| 12 | How a state guard refuses | approve-pr: check helper refuses; rules-guard: spec_review guard | 2 |
| 13 | What the approval covers | rules-build: test fields, lane switch keeps proof round, release guard | 3 |
| 14 | How to show the approve command | rules-guard: same | 1 |
| 15 | How runs are matched to a command | run-hash: all 4 | 4 |
| 16 | How a test run is recorded and counted | agent-loop: same testrun twice; fix-batch-four: build claim, run classified; metrics-baseline: failed verify rounds | 4 |
| 17 | How findings close and review rounds count | rules-review: unreported finding closes, task-review commits | 2 |
| 18 | How a spec leaves implementing or is mapped | rules-review: leave implementing without behavior change, map --fill approved | 2 |
| 19 | How JSON output carries fields and error codes | finding-same-as: input-only field, error code; done-lean: two shapes | 3 |
| 20 | How a command over many specs reads records safely | metrics-baseline: JSON record file, one bad spec; legacy-specs: lost state file | 3 |
| 21 | How a command picks its spec targets | approve-no-id; cli-approve | 2 |
| 22 | How the guard finds human-only commands | rules-guard: human-only; guard-gaps: reads a specone command; spec-pr-sync: line it cannot split; approve-pr: gh approvals linear time | 4 |
| 23 | How the guard reads word forms and drive paths | fix-batch-five; guard-windows | 2 |
| 24 | How the guard checks a long command for secrets | rules-guard: same | 1 |
| 25 | How owner-only commands run | owner-commands: both (one cut heading) | 2 |
| 26 | How we hash a skill folder | patterns.md: same | 1 |
| 27 | How we replace an installed folder and undo a failed swap | patterns.md: replace folder; swap-rollback-fail | 2 |
| 28 | How we check a tool's skill folders | tool-check-all | 1 |
| 29 | How a release and its skill list are built | make-release; slim-tag; rules-build: skill release list | 3 |
| 30 | How a maintainer check runs tools without the real HOME | install-dist (heading 88 chars, rewritten) | 1 |
| 31 | How the update check stays off in tests | update-notice: both (one heading 85 chars) | 2 |
| 32 | How init detects apps and ecosystems | cli-init; go-stack | 2 |
| 33 | How init writes into user files and workflows | init-nudge; init-suggest; flow-ship: init writes workflow; scheduled-audit: both | 5 |
| 34 | How init warns about unread settings | init-unread-settings; init-default-quiet | 2 |
| 35 | How init shows per-tool guidance | cli-prompt-suggestions | 1 |
| 36 | How we walk a lockfile's tree | audit-transitive: both | 2 |
| 37 | How the audit keeps private packages out of OSV | private-registry | 1 |
| 38 | How audit text names skills | security-next: both; secure-via-spec | 3 |
| 39 | How we write skill text | fix-batch-two: inline code; skill-trim; skill-wording | 3 |
| 40 | How a skill ends with one command | next-hint; command-consistency: both | 3 |
| 41 | How we test a text rule in every skill copy | finding-same-as: same | 1 |
| 42 | How a step gets only its knowledge and patterns | step-knowledge; patterns-per-spec | 2 |
| 43 | How doc examples come from a recorded run | docs-site-more (90 chars, rewritten) | 1 |
| 44 | How code runs on Windows and macOS | rules-build: same | 1 |
| 45 | How a frontend app without a test runner is handled | rules-build: same | 1 |
| 46 | How a CI job skips on a pull request and fails closed | ci-dedup: skip slow steps; ci-hygiene: macOS skip; ci-queue-linux | 3 |
| 47 | How CI stays fast | ci-cache; ci-hygiene: parallel OS; ci-windows-fast: par_tests order, worker count | 4 |
| 48 | How a test loads a repo script or CI job | ci-hygiene: both | 2 |
| 49 | How tests share helpers, fixtures and status rows | fix-batch-two: helpers; ci-dedup: shared fixture; fix-deps-init; legacy-specs: status rows | 4 |
| 50 | How tests stay free of leaks and unknown ACs | rules-build: same; friction-fixes | 2 |
| 51 | How a test runs coverage in a subprocess | guard-coverage | 1 |
| 52 | How make check and the commit hook run | agent-loop: same | 1 |
| 53 | How CLI output shows repo names and values | stack-drift | 1 |
| - | Dropped: restate an approved AC (repeated in the spec), not a how-to | flow-trim: all 3; flow-ship: `pr` pushes only done, `branch.is_fix`; skill-spec-review | 6 |

The "In" column adds up to 116 merged entries plus 6 dropped, 122 in all.
All 11 bad headings go. 7 have an odd backtick count (flow-trim x3, the
flow-ship `branch.is_fix` heading, owner-commands, scheduled-audit,
security-next). Two of those 7 are also over 80 characters (flow-ship 81,
scheduled-audit 87). 4 more are only too long (docs-site-more 90,
install-dist 88, update-notice 85, the flow-ship `pr` heading 81).
Headings cut mid-sentence with balanced backticks (secure-via-spec,
spec-amend, command-consistency) are rewritten too.

### action: 8 entries stay 8

`patterns/review-harden.md` (3 entries: resend a write once, end the
GitHub phase on a failing call, keep secrets out of a model request) is
appended to `patterns.md` (5 entries). The per-spec file is removed. Each
citation is re-checked. Total is about 1,100 tokens, under budget.

## Moved citations today (AC01 rule, approximate script)

| File | Moved / checked |
|---|---|
| apps/cli/architecture.md | 16 / 28 |
| apps/cli/integrations.md | 5 / 8 |
| apps/cli/patterns.md | 10 / 11 |
| apps/cli/patterns/*.md | 135 / 202 |
| apps/action/patterns.md | 6 / 13 |
| apps/action/patterns/*.md | 2 / 8 |
| Total | 174 / 270 |

Merging removes many of these. The remaining ones are fixed in task 4.3.
