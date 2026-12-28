# Design: One source for the secret-file rule in agents and skills (SECRET-RULE-ONE)

## Host plan

None.

## Approach

A new dev-tool module `scripts/secret_rule.py` (standard library only)
holds the pure logic over a `{repo path: bytes}` map, so the same code
serves the working tree (`make skills`, `skills --check`) and a commit's
blobs (`make dist`):

- `SOURCE = "scripts/blocks/secret-files.md"`, `START` (`` `.env`, `.env.*`, ``)
  and `END` (the setting phrase).
- `source_lines(data)`: the list lines of the source file; refuses a missing,
  empty or non-UTF-8 file, or one that does not start with `START` and end
  with `END` (one trailing newline allowed).
- `target_paths(files)`: every `plugin/agents/*.md` and every
  `plugin/skills/*/SKILL.md` that is not owner-only
  (`tools.owner_only_text`, the text form of `tools.owner_only`).
- `rewrite(text, lines)`: finds `START` once, the first `END` after it,
  takes the indent of the region's second line and returns the text with
  the region replaced; raises with the reason (no list, start more than
  once, no end, one line).
- `sync(files) -> Sync(new, drifted, errors)`: runs `rewrite` on every
  target; `errors` are `path: reason` lines, `drifted` the targets whose
  text changes.

`scripts/dist.py` uses it:

- `make skills`: reads `RENDER_DIRS` plus the source, runs `sync`; on any
  error prints each and exits 1 with no write. Else renders the portable
  skills from the updated files in memory, then writes the drifted targets
  and the portable folder (as today).
- `skills --check`: errors or drifted targets print the path and exit 1,
  then the existing stale-portable check.
- `make dist` (`_checked_entries`): reads the source from the commit
  (`ls-tree` + `blob_files`) or the working tree and refuses on any error
  or drifted target, naming the files and `make skills`.

Tests: `test_secret_rule_one.py` reads the real source file against
`DENYLIST` (AC01), checks the real tree has no drift and that `make skills`
changes no byte on a copy (AC02, AC03), and drives `dist.py` on copies of
the repo (`copy_specone`, which now also copies the source file so the
existing dist fixtures stay valid). PLUGIN-BASE-AC06's tests are amended as
the spec's Constraints say: the block's list part is no longer compared;
the source file is compared with `DENYLIST` instead.

Rejected: markers in the prompts (spec Constraints), building the list from
`DENYLIST` (wording), putting the logic inside `dist.py` (it is already
large; a pure module is easier to test).

Risks: an indent change in a target would show as drift; the rewrite uses
the file's own second-line indent, so the starting tree is a fixed point
(checked by the tests).

## Files to change

| File | Change | ACs |
|---|---|---|
| scripts/blocks/secret-files.md | new: the list text | SECRET-RULE-ONE-AC01 |
| scripts/secret_rule.py | new: read source, find targets, rewrite, sync | SECRET-RULE-ONE-AC02, SECRET-RULE-ONE-AC03, SECRET-RULE-ONE-AC04 |
| scripts/dist.py | skills writes and checks the lists; dist refuses drift | SECRET-RULE-ONE-AC02, SECRET-RULE-ONE-AC03, SECRET-RULE-ONE-AC04 |
| plugin/cli/src/specone/tools.py | `owner_only_text`, used by `owner_only` | SECRET-RULE-ONE-AC02 |
| CONTRIBUTING.md | where the list lives, which copies to edit | SECRET-RULE-ONE-AC05 |
| plugin/cli/ARCHITECTURE.md | same note | SECRET-RULE-ONE-AC05 |
| plugin/cli/tests/test_secret_rule_one.py | new tests | SECRET-RULE-ONE-AC01, SECRET-RULE-ONE-AC02, SECRET-RULE-ONE-AC03, SECRET-RULE-ONE-AC04, SECRET-RULE-ONE-AC05 |
| plugin/cli/tests/test_plugin_files.py | PLUGIN-BASE-AC06 amendment | SECRET-RULE-ONE-AC01 |
| plugin/cli/tests/git_support.py | `copy_specone` copies the source file | SECRET-RULE-ONE-AC03 |
| CHANGELOG.md | 0.34.0 line | SECRET-RULE-ONE-AC05 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| `dist.worktree_files`, `blob_files`, `_ls_tree`, `portable_render` | in repo | scripts/dist.py:536, scripts/dist.py:567, scripts/dist.py:276, scripts/dist.py:487 |
| `specone.tools.owner_only` | in repo | plugin/cli/src/specone/tools.py:464 |
| `specone.secrets.DENYLIST` | in repo | plugin/cli/src/specone/secrets.py:32 |

## New dependencies

None.

## Tasks

### 1. Tests

- [ ] 1.1 Write failing tests for SECRET-RULE-ONE-AC01 to SECRET-RULE-ONE-AC05 and the PLUGIN-BASE-AC06 amendment (covers: SECRET-RULE-ONE-AC01, SECRET-RULE-ONE-AC02, SECRET-RULE-ONE-AC03, SECRET-RULE-ONE-AC04, SECRET-RULE-ONE-AC05; reuse: dist_module (plugin/cli/tests/test_dist.py:39))

### 2. Code

- [ ] 2.1 Source file and `scripts/secret_rule.py` (covers: SECRET-RULE-ONE-AC01, SECRET-RULE-ONE-AC02, SECRET-RULE-ONE-AC04; new pattern: pure list sync over a path-to-bytes map)
- [ ] 2.2 Wire `dist.py` skills, skills --check and dist (covers: SECRET-RULE-ONE-AC02, SECRET-RULE-ONE-AC03, SECRET-RULE-ONE-AC04; reuse: stale_skills (scripts/dist.py:519))
- [ ] 2.3 Docs in CONTRIBUTING.md and ARCHITECTURE.md (covers: SECRET-RULE-ONE-AC05; new pattern: prose only, no code)
