feat(GUARD-PROSE): the guard reads text as text, not as secret file names

## What changed

- The guard no longer refuses a Bash call because a search pattern, a `jq`
  or `yq` filter, a test selector or a commit or pull request text holds a
  secret-like word.
- It does so only when it can read the whole call for sure (new module
  `guard_text.py`). In any doubt it checks every word, as before.
- A heredoc that `cat` or `tee` writes may go to an absolute or quoted path,
  and `mkdir`, `wc`, `ls` or `git add` may stand beside it when every target
  ends in `.md` or `.txt`. A report for `specone findings add` may name a
  tracked secret file.
- A heredoc written to a file named `cat` or `tee` keeps its body checked.
- `touch` on a proof file, a file below `.specone/bin/` or a shared hook file
  is refused.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| GUARD-PROSE-AC01 | A search pattern is not a file | plugin/cli/tests/test_guard_prose.py |
| GUARD-PROSE-AC02 | A jq or yq filter is not a file | plugin/cli/tests/test_guard_prose.py |
| GUARD-PROSE-AC03 | A test selector is not a file | plugin/cli/tests/test_guard_prose.py |
| GUARD-PROSE-AC04 | Commit and pull request text is not a file | plugin/cli/tests/test_guard_prose.py |
| GUARD-PROSE-AC05 | Heredoc notes to any plain path are prose | plugin/cli/tests/test_guard_prose.py |
| GUARD-PROSE-AC06 | When in doubt, the guard checks every word | plugin/cli/tests/test_guard_prose.py |
| GUARD-PROSE-AC07 | `touch` on a guarded file is refused | plugin/cli/tests/test_guard_prose.py |

## Red and green

- Red: `make -C ../.. test-spec SPEC=GUARD-PROSE`, exit 2, 2.0 s (2026-12-29T04:53:39Z)
- Green: `make -C ../.. test-spec SPEC=GUARD-PROSE`, exit 0, 2.8 s (2026-12-29T05:04:08Z)
- Review and spec sync fixes, last red and green: exit 2, 2.8 s (2026-12-29T06:56:01Z); exit 0, 3.0 s (2026-12-29T06:56:26Z)
- Verify: `make -C ../.. check`, exit 0, 1308.1 s (2026-12-29T06:59:11Z)

## Review

Review: 22 findings; by severity: blocker 6, major 3, minor 11, nit 2; by lens: security 11, spec-compliance 11; open 1, fixed 21, waived 0.

## Waivers

Waivers: none.

## Change note

[changes/2026-12-29-guard-prose.md](changes/2026-12-29-guard-prose.md)
