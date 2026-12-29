---
id: KNOWLEDGE-FRESH
title: Knowledge stays true after a feature is done
status: active
owner: akmamun
app: cli
code: [plugin/cli/src/specone/knowledge.py, plugin/cli/src/specone/context.py, plugin/agents/knowledge-curator.md, plugin/skills/done/SKILL.md, plugin/skills/done/knowledge.md, docs/cli-json.md, docs/guide.md, .specone/knowledge/, plugin/cli/src/specone/templates/skills/specone-done/SKILL.md, plugin/cli/src/specone/templates/skills/specone-done/knowledge.md, plugin/cli/src/specone/templates/skills/specone-done/references/knowledge-curator.md, plugin/cli/src/specone/templates/skills/specone-init/references/knowledge-curator.md, specs/features/cli-knowledge/spec.md, specs/features/patterns-per-spec/spec.md, specs/features/skill-done/spec.md]
tests: [plugin/cli/tests/]
test: make -C ../.. test-spec SPEC=KNOWLEDGE-FRESH
depends_on: [CLI-KNOWLEDGE, PATTERNS-PER-SPEC, SKILL-DONE]
last_reviewed: 2026-12-25
---

# Knowledge stays true after a feature is done

## Purpose

Every knowledge entry cites the code that shows its fact
(`<!-- source: <path>:<line>, ... -->`, or `` `<path>:<line>` `` on a
pattern's `Use:` line). `specone validate` checks only that the cited file
exists and the line is inside it (`_exists`, `knowledge.py:115-145`), so a
line that moved is never found. On 2026-12-25, 14 of the 26 citations
checked in `.specone/knowledge/apps/cli/architecture.md` and all 11 in its
`patterns.md` point at lines that no longer show the fact, and `validate`
reports none. The done step's knowledge-curator only adds items: it never
looks again at an entry that cites a file the spec changed. Pattern entries
from finished specs go to one file per spec (PATTERNS-PER-SPEC), and nothing
ever merges them: on 2026-12-25 the cli app had 60 such files, 116 entries
in all, about 17,700 tokens. Each pattern file gets only the per-file
`file_token_budget` check (`context.py:370-378`). No budget covers all of
an app's pattern files together, so 60 small per-spec files add up with no
warning, while one merged `patterns.md` would be warned on every
`specone context` run. Nine pattern headings are cut mid-sentence or too
long.

This change makes `validate` warn when a cited line no longer shows its
entry's backticked term, and suggest the line that does. The done step also
updates or drops the entries that cite a file the spec changed. The build
merges the per-spec pattern files into `patterns.md` once, and the owner
reviews the result; there is no merge command. `validate` warns about pattern files over a budget and about bad pattern
headings. The build fixes the knowledge this repository has now. Other tools
do the same: `patch` looks up to 3 lines around a moved hunk, and linters
warn about a stale reference and suggest a fix but never rewrite on their
own.

## Expected outcome

| Measure | Before (at v0.33 build time, v033 tip 63d99f2c, counted at verify) | After |
|---|---|---|
| Cited lines that no longer show the entry's term (AC01 rule), cli app | 0 reported; 167 by the rule in the cli app (architecture.md 14, integrations.md 5, patterns.md 11, `patterns/*.md` 137) and 8 in the action app | each one is a `knowledge_source_moved` warning; 0 left after the build, in every app |
| Done-step items for entries that cite a changed file | add only, never revisited | `replace` or `drop` items, applied by the done step |
| Per-spec pattern files in the cli app | 70 files (and 1 in the action app), never merged | 0 after the one-off merge in this build, reviewed by the owner |
| Pattern tokens per app, cli | about 20,807, no budget | at most `[knowledge] patterns_token_budget` (default 8,000), warned when over |
| Pattern headings with an odd number of backticks or over 80 characters | 11 | 0, warned by `validate` |

How measured: this spec's tests for the checks, the command and the skill
and agent text; for this repository, `specone validate --json` at verify
lists no `knowledge_source_moved`, `patterns_over_budget` or
`pattern_heading_bad`, and `.specone/knowledge/apps/*/patterns/` holds no
file. The Before column is counted again at v0.33 build time and filled in
at verify; the counts shown were taken on 2026-12-25 with the AC01 rule
(terms at least 3 characters, cited line plus or minus 3).

## Users and scenarios

- A developer changes `workflow.py`, and the lines below the change move.
  `specone validate` warns about each knowledge entry whose cited line no
  longer shows its term, and names the line that does now.
- A spec reaches done. The curator also reads the entries that cite a file
  the spec changed and returns `replace` or `drop` items; the done step
  applies them with the new items.
- Per-spec pattern files pile up again after many specs. `specone validate`
  warns that the app's pattern files are over the budget, so the owner sees
  it and has them merged into `patterns.md` and shortened.
- A spec author writes a pattern heading. `validate` warns when it has an odd
  number of backticks or is longer than 80 characters.

## Requirements

- When `specone validate` runs with no spec IDs and a knowledge entry cites
  a `path:line` whose lines from 3 above to 3 below hold none of the entry's
  terms, the system shall report the warning `knowledge_source_moved`, with
  the nearest line of that file that holds one of the terms, if any.
- When the done step's knowledge-curator runs in update mode, the system
  shall return `replace` or `drop` items for the app's knowledge entries
  that cite a file the spec changed and no longer match the code, and the
  done step shall apply them.
- While an app's pattern files hold more tokens than
  `[knowledge] patterns_token_budget`, the system shall report the warning
  `patterns_over_budget` in `specone validate`.
- If a pattern entry's heading has an odd number of backticks or is longer
  than 80 characters, then the system shall report the warning
  `pattern_heading_bad` in `specone validate`.

## Acceptance criteria

### KNOWLEDGE-FRESH-AC01: A moved citation is a warning with the new line

- **Given** a knowledge file under `.specone/knowledge/` with an entry that
  cites `<path>:<line>` (a source comment or a backticked `path:line`); the
  entry is the `## ` block in a pattern file, else the citing line, plus the
  line above when the citing line holds only a source comment; its terms
  are its backticked spans of at least 3 characters that are not a
  `path:line` citation, a path (it has a `/`) or a glob (it has `*`); a
  term matches a line when it is an exact, case-sensitive substring of it;
  the cited file is resolved as in CLI-KNOWLEDGE-AC01, from the first base
  where it exists
- **When** `specone validate --json` runs with no spec IDs
- **Then** when the cited file exists, the line is inside it, the entry has
  terms and none of them is on the lines from `<line>` minus 3 to `<line>`
  plus 3, there is one warning `knowledge_source_moved` with the knowledge
  file and the citing line; its message names the citation and the nearest
  line of the cited file that holds a term (the earlier one on a tie), or
  says no line holds one now; its hint says to cite that line after
  checking the fact, or to drop the entry
- **And** an entry with no terms, a citation without a line, a secret file
  (never opened) and a cited file over 1 MB are not checked; each cited file
  is read once per run; with spec IDs given, nothing is checked; the
  warning never blocks `knowledge record` or `done`
  (CLI-KNOWLEDGE-AC02 and AC03 unchanged)

### KNOWLEDGE-FRESH-AC02: The done step updates the entries a spec touched

- **Given** the knowledge-curator agent (`plugin/agents/knowledge-curator.md`)
  and the done skill's `plugin/skills/done/knowledge.md`, and their
  portable copies
- **When** the curator runs in update mode
- **Then** the agent text says: also read the app's knowledge entries that
  cite a file in the branch's changed files; for each whose fact the code
  no longer shows, return an item with `"action": "replace"` (the old entry
  text in `"old"`, the new entry with a real source in `"text"`) or
  `"action": "drop"` (the old entry in `"old"`); a new item has
  `"action": "add"`, the default when it is missing; for `replace` and
  `drop`, `"file"` is the entry's file relative to the app's knowledge
  folder (for example `patterns.md` or `patterns/pattern-paths.md`); for
  `add`, `patterns.md` still means the spec's own
  `patterns/<spec-id-lower>.md`; a pattern heading is a
  short "how we do X here" title of at most 80 characters with balanced
  backticks
- **And** the done skill text says: apply `replace` and `drop` items by
  matching `old` exactly in the named file, and skip one whose `old` is not
  found; fix each `knowledge_source_moved` warning whose citation names a
  file the spec changed (cite the checked line, or drop the entry); new
  pattern entries still go only into `patterns/<spec-id-lower>.md`; a
  `replace` or `drop` may change an existing entry in `patterns.md`; the
  `--summary` lists each replaced and dropped entry

### KNOWLEDGE-FRESH-AC03: The per-spec pattern files are merged once in this build

- **Given** this repository's per-spec pattern files
  `.specone/knowledge/apps/<app>/patterns/*.md` at v0.33 build time (60 in
  the cli app and 1 in the action app on 2026-12-25)
- **When** the build merges them one time, and the owner reviews the merged
  `patterns.md` files in the batch pull request
- **Then** each app's per-spec entries are in its `patterns.md` (made with
  the heading `# Patterns (<app>)` when missing), entries are merged and
  shortened, superseded and repeated entries and entries that only restate
  an approved spec AC are dropped, the per-spec files are removed, and each app's
  pattern tokens are at most `patterns_token_budget` (AC04)
- **And** specone gets no new command and no new JSON schema for the merge;
  a merge command is out of scope unless the files pile up again, which the
  AC04 warning shows; the done step still writes new entries only to
  `patterns/<spec-id-lower>.md` (PATTERNS-PER-SPEC-AC02, as amended for
  AC02)

### KNOWLEDGE-FRESH-AC04: Pattern files are checked for size and headings

- **Given** an app's pattern files (`patterns.md` and `patterns/*.md`) and
  `[knowledge] patterns_token_budget` in `.specone/config.toml` (default
  8,000 when missing or not a positive integer)
- **When** `specone validate --json` runs with no spec IDs
- **Then** when the app's pattern files hold more tokens than the budget
  (characters / 4, all files together), there is one warning
  `patterns_over_budget` naming the app folder, the tokens and the budget;
  its hint says to merge the per-spec files into `patterns.md` when any
  exist, and to shorten or drop entries
- **And** each pattern heading with an odd number of backticks, or longer
  than 80 characters after `## `, is one warning `pattern_heading_bad` with
  the file and line; the common folder's `patterns.md` gets the
  `pattern_heading_bad` check but no `patterns_over_budget` check;
  `patterns.md` and `patterns/*.md` get no `file_over_budget` warning
  from `specone context` (`[knowledge] file_token_budget`), as they are
  bounded only by `patterns_token_budget`, so a 3,000-token `patterns.md`
  gives none; docs/guide.md names `patterns_token_budget` next to
  `file_token_budget`, and the `specone.validate/1` row of docs/cli-json.md
  names `knowledge_source_moved`, `patterns_over_budget` and
  `pattern_heading_bad`

## Constraints and non-goals

- Changes approved ACs of other specs by an `Amended by KNOWLEDGE-FRESH` History line
  in each spec (docs/spec-format.md; owner decision 2026-12-25), written by
  the build, with no AC rewrite and no re-approval: SKILL-DONE-AC02 (the
  curator also returns `replace` and `drop` items for entries citing a
  changed file, the done step applies them and fixes the
  `knowledge_source_moved` warnings for the files the spec changed; new
  patterns still go only into `patterns/<id-lower>.md`),
  PATTERNS-PER-SPEC-AC02 (the done step never adds an entry to
  `patterns.md`, but may replace or drop one that cites a file the spec
  changed; its test phrase "never edit the app's `patterns.md`" changes to
  "never add to the app's `patterns.md`").
- Narrows SKILL-DONE's Constraints line "Token budgets per knowledge file
  apply (default 1,500)": pattern files are bounded by
  `patterns_token_budget` instead (AC04). Its test
  (`test_SKILL_DONE_AC02_context_gives_knowledge_paths_and_budget_warning`,
  a `lessons.md` file) and STEP-KNOWLEDGE-AC02's budget-warning test
  (`domain.md`) stay valid. Recorded in SKILL-DONE History when this spec
  is approved.
- Narrows CLI-KNOWLEDGE's non-goal "checking that a cited line says what
  the knowledge line claims": the CLI now checks that a cited line, plus
  or minus 3 lines, holds one of the entry's backticked terms. It still
  does not check that the fact is true. Recorded in CLI-KNOWLEDGE History
  when this spec is approved.
- The done step skips a `replace` or `drop` item whose `file` is absolute,
  has `..` or is not a `.md` file inside the app's knowledge folder, and
  the curator is told the same limit (review F7, CWE-22: curator output
  steered by repo text never edits a file elsewhere). AC02 stays as
  approved.
- CLI-KNOWLEDGE-AC01 to AC05 stay as approved: a missing path or line is
  still the error `knowledge_source_missing`; the new codes are warnings.
- The build fixes this repository's knowledge in every app: each moved
  citation is checked against the code and re-cited or dropped (the
  suggested line is a hint, never applied without a look), the cli and
  action per-spec pattern files are merged once by hand (AC03), entries are
  merged and shortened, and superseded and repeated entries and entries
  that only restate an approved spec AC are dropped until the budget holds
  (owner, 2026-12-25), and the bad
  headings are rewritten.
- No merge command and no `specone.knowledge-merge` schema (owner,
  2026-12-25): the merge is a one-off in this build (AC03); a command is
  added only if per-spec files pile up again, in a later spec.
- Build order: KNOWLEDGE-FRESH is built last in the v0.33 batch, after
  REMOVE-UNUSED and every other spec that moves cited lines, so "0 left
  after the build" still holds at release. It adds its three codes to the
  `specone.validate/1` row after AGENT-LOOP's `spec_test_same_as_app`.
- No automatic rewrite of citations: the CLI suggests, the agent or owner
  decides. No semantic check of a fact beyond its terms.
- The portable skill copies are regenerated with `make skills`.
- No new dependency.

## Glossary

- **Citation:** a `<!-- source: <path>:<line>, ... -->` comment or a
  backticked `` `<path>:<line>` `` in a knowledge file.
- **Term:** a backticked span of at least 3 characters in an entry, other
  than a `path:line` citation, a path (has `/`) or a glob (has `*`),
  matched as an exact, case-sensitive substring, such as `app_check` or `maxTurns: 80`.
- **Per-spec pattern file:** `patterns/<spec-id-lower>.md` in an app's
  knowledge folder, written by the done step (PATTERNS-PER-SPEC).
- **Pattern tokens:** characters / 4 of all of an app's pattern files, the
  same estimate as `specone context`.

## Open questions

- [x] Default `[knowledge] patterns_token_budget`? Recommended: 8,000 tokens
  per app (about 60 short entries; the context sends only the matching
  entries, so this bounds the curated set, not one prompt).
  **Answer (owner, 2026-12-25):** Yes, 8,000 tokens per app.
- [x] May the done step replace or drop an existing `patterns.md` entry that
  cites a file the spec changed (amending PATTERNS-PER-SPEC-AC02)?
  Recommended: yes, never add there; after a merge most entries live in
  `patterns.md`, and a conflict can only touch that one entry.
  **Answer (owner, 2026-12-25):** Yes: replace or drop an entry citing a
  changed file, never add there (amends PATTERNS-PER-SPEC-AC02).
- [x] Build order: REMOVE-UNUSED edits `plugin/cli/src/specone/workflow.py`
  and moves cited lines again. Build KNOWLEDGE-FRESH after it, so "0 left
  after the build" still holds at release? Recommended: yes, build it last
  in the batch.
  **Answer (owner, 2026-12-25):** Yes, build it last in the batch.

## History

- 2026-12-25: Drafted from the v0.33 plan row KNOWLEDGE-FRESH; counts taken
  from this repository's knowledge with the AC01 rule.
- 2026-12-25: Spec review applied: pattern files left out of
  `file_over_budget` (AC04, SKILL-DONE Constraints narrowed); Purpose
  budget claim corrected; CLI-KNOWLEDGE non-goal narrowing named; AC01
  match rule, path base and path/glob spans defined; AC02 `file` meaning
  for replace/drop; common `patterns.md` scope; build-order question.
- 2026-12-25: Owner answers applied: no merge command or schema, a one-off
  owner-reviewed merge of the per-spec pattern files in this build (AC03
  rewritten, AC04 hint, Purpose, outcome, scenario, requirement); budget
  8,000 tokens per app; done may replace or drop a `patterns.md` entry,
  never add (PATTERNS-PER-SPEC-AC02 amend); build last in the batch.
- 2026-12-25: Consistency review applied: the specone amend sentence
  replaced by Amended by lines (owner decision); the validate/1 row builds
  on AGENT-LOOP's code.
- 2026-12-25: Owner decision: dropping only superseded and repeated entries
  cannot bring about 17,700 pattern tokens (116 entries) under 8,000, so
  the one-off cleanup may also merge, shorten, and drop entries that only
  restate an approved spec AC (AC03 Then, Constraints); counts read "at
  v0.33 build time", the Before column filled at verify (AC03 Given,
  Expected outcome).
- 2026-12-25: End review F7 (security, minor) applied: a Constraints line
  limits a `replace` or `drop` item's `file` to a `.md` file inside the
  app's knowledge folder.
- 2026-12-25: Done (full lane); change note changes/2026-12-25-knowledge-fresh.md.
- 2026-12-27: Amended by LOOP-SPEED: KNOWLEDGE-FRESH-AC02, KNOWLEDGE-FRESH-AC03: on `patterns_over_budget` after writing, the done step merges the app's per-spec pattern files into `patterns.md` and shortens or drops entries (LOOP-SPEED-AC02); the AC03 repo test drops its per-spec-file check (LOOP-SPEED-AC03). AC text unchanged.
