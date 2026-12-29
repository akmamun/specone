# Change note: The guard reads text as text, not as secret file names (GUARD-PROSE)

- Type: feature
- Date: 2026-12-29
- Spec: `specs/features/guard-prose/spec.md`
- Commit range: a156a05a..HEAD
- Review: 22 findings; by severity: blocker 6, major 3, minor 11, nit 2; by lens: security 11, spec-compliance 11; open 1, fixed 21, waived 0.

## What changed

- The guard no longer refuses a Bash call because a search pattern, a `jq`
  or `yq` filter, a test selector or a commit or pull request text holds a
  secret-like word. `grep -rn credentials src`, `jq '.credentials' a.json`,
  `pytest -k credentials` and `git commit -m 'chore: ignore .env'` are
  allowed.
- It does so only when it can read the whole call for sure. In any doubt it
  checks every word, as before. A word that a program opens stays checked.
- A heredoc that `cat` or `tee` writes may go to an absolute or quoted path,
  with `mkdir`, `wc`, `ls` or `git add` beside it when every target ends in
  `.md` or `.txt`. The launcher path counts as `specone`, and a report for
  `specone findings add` may name a tracked secret file.
- A heredoc written to a file named `cat` or `tee` keeps its body checked.
- `touch` on a proof file, a file below `.specone/bin/` or a shared hook file
  is refused, as other write commands are.
- `docs/security.md` lists what is read as text, what stays refused and what
  to write instead.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| GUARD-PROSE-AC01 | new | plugin/cli/tests/test_guard_prose.py |
| GUARD-PROSE-AC02 | new | plugin/cli/tests/test_guard_prose.py |
| GUARD-PROSE-AC03 | new | plugin/cli/tests/test_guard_prose.py |
| GUARD-PROSE-AC04 | new | plugin/cli/tests/test_guard_prose.py |
| GUARD-PROSE-AC05 | new | plugin/cli/tests/test_guard_prose.py |
| GUARD-PROSE-AC06 | new | plugin/cli/tests/test_guard_prose.py |
| GUARD-PROSE-AC07 | new | plugin/cli/tests/test_guard_prose.py |

## Decisions made during the work

- The spec sync found that the build refuses more calls than the ACs listed.
  The owner changed the spec on 2026-12-29: AC06 now says the guard may
  refuse more unclear calls, and `docs/security.md` lists the common cases.
- A second sync against the new text found a few places that were looser than
  the ACs or stricter without a reason. They were fixed in the code, with
  tests first: options after a `git grep` pattern, escaped shell characters
  and `/dev/null` as a heredoc target. The sync is clean since then.
- The review ran 3 rounds, then short checks of the later fixes. Each round found shell forms
  that the parser read in another way than bash or zsh (6 blockers, 1 major);
  all are fixed, each with a refused row in the tests. A random check against
  bash 3.2 and zsh then showed no difference. Bash 5 and Git Bash on Windows
  were checked by reading only.
- Review finding F5: the E2E-FIXES History line now also names the rule for a
  target named `cat` or `tee`. No AC text changed.
- Waivers: none.

## Follow-ups

- Review finding F20 (minor) stays open: `cat <<'EOF'>/tmp/notes.md`, with no
  space before the `>`, keeps its body checked. AC06's new clause allows
  the stricter reading; the finding is not waived. Put a space before the `>`.
- `touch` with a glob or a brace list on a shared hook file is not found. The
  guard has the same gap for `rm` today.
