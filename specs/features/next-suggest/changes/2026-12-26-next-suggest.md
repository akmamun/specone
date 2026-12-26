# Change note: The next command shows as Claude Code's prompt suggestion (NEXT-SUGGEST)

- Type: feature
- Date: 2026-12-26
- Spec: `specs/features/next-suggest/spec.md`
- Commit range: 3eca73295cf46909e9ec878e321dbef74493eb08..HEAD
- Review: 17 findings; by severity: blocker 0, major 3, minor 12, nit 2; by lens: security 3, spec-compliance 13, task 1; open 0, fixed 17, waived 0.

## What changed

- Reopened after the 2026-12-25 done for a gap audit and review fixes. The behavior from the first change note stays.
- "Prompt suggestion missing" in docs/troubleshooting.md names the two reasons the mod may not run: Claude Code older than 2.1.287, and `allowManagedModsOnly` or `disableAllHooks`.
- docs/install.md and the README name the mod's 2.1.287 minimum next to specone's own.
- The done skill's "Without subagents or hooks" names the knowledge-curator agent file to follow.
- AC04 now names `.specone/knowledge/apps/cli/patterns.md` (rules-guard.md was merged into it).
- Review fixes: the done skill's trim keeps every instruction (the "no new files" message stays), and the trim test moved to test_skill_trim.py so no test cites the wrong AC (F17).

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| NEXT-SUGGEST-AC01: The offer goes above the Next line, in every skill | amended | test_next_hint.py, test_next_suggest.py, test_next_suggest_docs.py |
| NEXT-SUGGEST-AC02: The security skill's last step is a command | unchanged | test_skill_secure.py |
| NEXT-SUGGEST-AC03: Every Next example is one typeable command | unchanged | test_next_suggest.py |
| NEXT-SUGGEST-AC04: Owner steps with copied Claude Code skills run from the prompt | amended | test_next_suggest_owner.py, test_owner_commands_cli.py |
| NEXT-SUGGEST-AC05: The plugin's mod offers the Next command | unchanged | test_host_superpowers.py, test_next_suggest_mod.py, test_plugin_files.py |
| NEXT-SUGGEST-AC06: The mod is checked without a new dependency | unchanged | test_next_suggest.py, test_next_suggest_mod.py |
| NEXT-SUGGEST-AC07: Troubleshooting names why a suggestion is missing | amended | test_next_suggest_docs.py |
| NEXT-SUGGEST-AC08: A reply that only waits for running agents has no Next line | unchanged | test_next_suggest.py |

## Decisions made during the work

- Owner (2026-12-26): AC01, AC04 and AC07 amended for review fixes F14 and F15; each change was already built and tested by the reopen fix.
- Owner (2026-12-26): one more fix round for F17 (a test named the wrong AC).
- No waivers, no forced moves.

## Follow-ups

- Once per release, the owner checks the suggestion live (CONTRIBUTING.md, AC06).
- Earlier note: [2026-12-25-next-suggest.md](2026-12-25-next-suggest.md).
