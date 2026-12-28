# Design: Close open minor review findings from v0.34 and earlier (MINOR-CLEANUP)

## Host plan

None.

## Approach

Twelve small, independent fixes, each in the module that already owns the
behavior (D0021). Guard: `_ps_comment_start` reads a lone `=` as an
assignment only after a `$name` word (AC02); `human_only_reason` sends
`--force` and `gh` approvals through the existing `_host_ask` for the `!`
hosts (AC09); AC01 is docs and tests only. Review Action: a new
`secrets.has_open_key` and `prompts.open_key_paths` name the files whose
sent text holds an open key line; `AcReviewer` records them when a request
is sent (also when it fails with `LlmError`, never on `Stopped`), and
`run.py` adds one `summary.open_key_note` per file (AC04). The CLI mask
moves to a `_MASK_PASSES` table like the Action's (AC05). init: a new
`skip_links` after `skip_outside` skips planned files that are links
(`init_path_link`), the launcher plan no longer reads through a link, and
`apply_plan` opens files with `O_NOFOLLOW` (AC06). `map --fill` leaves out
`<folder>/state.json` and `metrics.json` of another spec folder at a root
`specs_dir` (AC07). Docs, skill order, knowledge and four front matter
`tests` lists are text edits (AC03, AC08, AC11, AC12). The live check gets
one `git_env()` that drops `GIT_*` (AC10).

Rejected: a new `LlmRequest` field for open-key paths (changes the request
shape every client and cache key uses); parsing paths back out of request
text (fragile); recomputing sent files in `run.py` (duplicates the
reviewer's selection).

Risk: AC11's `approval_stale` clause needs the four specs' recorded
`test_field_hashes` refreshed, which only the owner may do (proof files).

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/src/specone/guard.py | `=#` rule; `!` form for `--force`/`gh` | MINOR-CLEANUP-AC02, MINOR-CLEANUP-AC09 |
| docs/security.md | two strict readings named | MINOR-CLEANUP-AC01 |
| README.md | proof bullet links concepts | MINOR-CLEANUP-AC03 |
| docs/index.md | "not the AI" sentence links concepts | MINOR-CLEANUP-AC03 |
| review/src/specone_review/secrets.py | `has_open_key` | MINOR-CLEANUP-AC04 |
| review/src/specone_review/prompts.py | `open_key_paths` | MINOR-CLEANUP-AC04 |
| review/src/specone_review/checks.py | record sent open-key paths | MINOR-CLEANUP-AC04 |
| review/src/specone_review/summary.py | `open_key_note` | MINOR-CLEANUP-AC04 |
| review/src/specone_review/run.py | add the notes | MINOR-CLEANUP-AC04 |
| plugin/cli/src/specone/secrets.py | `_MASK_PASSES` table | MINOR-CLEANUP-AC05 |
| plugin/cli/src/specone/init.py | `skip_links`, launcher link, no-follow write | MINOR-CLEANUP-AC06 |
| docs/cli-json.md | `init_path_link` code | MINOR-CLEANUP-AC06 |
| docs/schemas/init-1.schema.json | `init_path_link` code | MINOR-CLEANUP-AC06 |
| plugin/cli/src/specone/map.py | leave out other specs' records at root | MINOR-CLEANUP-AC07 |
| plugin/skills/spec/reopen.md | bullet order | MINOR-CLEANUP-AC08 |
| plugin/cli/src/specone/templates/skills/specone-spec/reopen.md | generated copy (`make skills`) | MINOR-CLEANUP-AC08 |
| evals/agent/runner.py | `git_env()` for `_git`, `_git_out` | MINOR-CLEANUP-AC10 |
| scripts/tool_live.py | `_clean` uses `runner.git_env()` | MINOR-CLEANUP-AC10 |
| specs/features/loop-speed/spec.md | `tests` list | MINOR-CLEANUP-AC11 |
| specs/features/guard-self/spec.md | `tests` list | MINOR-CLEANUP-AC11 |
| specs/features/eval-replay/spec.md | `tests` list | MINOR-CLEANUP-AC11 |
| specs/features/guard-shell/spec.md | `tests` list | MINOR-CLEANUP-AC11 |
| .specone/knowledge/apps/cli/architecture.md | shorter wording | MINOR-CLEANUP-AC12 |
| .specone/knowledge/apps/cli/patterns.md | `owner.py` citation line | MINOR-CLEANUP-AC12 |
| plugin/cli/src/specone/owner.py | comment naming the owner step at the launcher text check, so the citation check finds a term there | MINOR-CLEANUP-AC12 |
| plugin/cli/tests/test_minor_cleanup.py | New: CLI, docs and spec tests | MINOR-CLEANUP-AC01, MINOR-CLEANUP-AC02, MINOR-CLEANUP-AC03, MINOR-CLEANUP-AC05, MINOR-CLEANUP-AC06, MINOR-CLEANUP-AC07, MINOR-CLEANUP-AC08, MINOR-CLEANUP-AC09, MINOR-CLEANUP-AC10, MINOR-CLEANUP-AC11, MINOR-CLEANUP-AC12 |
| review/tests/test_minor_cleanup.py | New: Action tests | MINOR-CLEANUP-AC04 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python `os.open` with `O_NOFOLLOW`, `os.fchmod` | Python 3.11+ | stack.md; code in plugin/cli/src/specone/init.py:1479 |
| Python `re` | Python 3.11+ | stack.md |

## New dependencies

None.

## Tasks

- [x] 1.1 Write failing tests for the CLI, docs, skill, eval and spec ACs (covers: MINOR-CLEANUP-AC01, MINOR-CLEANUP-AC02, MINOR-CLEANUP-AC03, MINOR-CLEANUP-AC05, MINOR-CLEANUP-AC06, MINOR-CLEANUP-AC07, MINOR-CLEANUP-AC08, MINOR-CLEANUP-AC09, MINOR-CLEANUP-AC10, MINOR-CLEANUP-AC11, MINOR-CLEANUP-AC12)
- [x] 1.2 Write failing tests for the review Action note (covers: MINOR-CLEANUP-AC04)
- [x] 2.1 Guard: `=#` rule and `!` form for `--force`/`gh`; docs/security.md sentences (covers: MINOR-CLEANUP-AC01, MINOR-CLEANUP-AC02, MINOR-CLEANUP-AC09; reuse: `_host_ask` (plugin/cli/src/specone/guard.py:3740), `_ps_comment_start` (plugin/cli/src/specone/guard.py:4112))
- [x] 2.2 Review Action open-key note (covers: MINOR-CLEANUP-AC04; reuse: `nul_hunk_notes` (review/src/specone_review/summary.py:124), `PRIVATE_KEY_OPEN_RE` (review/src/specone_review/secrets.py:122))
- [x] 2.3 CLI `_MASK_PASSES` table (covers: MINOR-CLEANUP-AC05; reuse: `_MASK_PASSES` (review/src/specone_review/secrets.py:197))
- [x] 2.4 init link skip and no-follow write; JSON docs (covers: MINOR-CLEANUP-AC06; reuse: `skip_outside` (plugin/cli/src/specone/init.py:1902), `write_claude_md` no-follow open (plugin/cli/src/specone/init.py:1479))
- [x] 2.5 `map --fill` root records (covers: MINOR-CLEANUP-AC07; reuse: `_left_out` (plugin/cli/src/specone/map.py:240))
- [ ] 2.6 Docs, reopen order, knowledge, front matter (covers: MINOR-CLEANUP-AC03, MINOR-CLEANUP-AC08, MINOR-CLEANUP-AC11, MINOR-CLEANUP-AC12; new pattern: text edits only)
- [x] 2.7 Live check `git_env()` (covers: MINOR-CLEANUP-AC10; new pattern: no helper strips `GIT_*` today)

## Auto-replans

- plugin/cli/src/specone/owner.py
