feat(NEXT-SUGGEST): the next command shows as Claude Code's prompt suggestion

## What changed

- Every skill puts its offer above the `Next:` line, so the command is the last line.
- The security skill ends a fix round with `git add -u && git add <new files> && git commit -m "fix: security fixes <date>"`. It never uses `git add -A`.
- Every `Next:` example is one typeable command; with copied Claude Code skills, owner steps show as `! .specone/bin/specone ...`.
- New terminal-only plugin mod `plugin/hooks/next-suggest.js` turns the last `Next:` command into the prompt suggestion, only for known command forms.
- A reply that only waits for the skill's own agents has no `Next:` line.
- New troubleshooting entry "Prompt suggestion missing"; it, docs/install.md and the README name the mod's Claude Code 2.1.287 minimum and the settings that turn mods off.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| NEXT-SUGGEST-AC01 | The offer goes above the Next line, in every skill | test_next_hint.py, test_next_suggest.py |
| NEXT-SUGGEST-AC02 | The security skill's last step is a command | test_skill_secure.py |
| NEXT-SUGGEST-AC03 | Every Next example is one typeable command | test_next_suggest.py |
| NEXT-SUGGEST-AC04 | Owner steps with copied Claude Code skills run from the prompt | test_next_suggest_owner.py, test_owner_commands_cli.py |
| NEXT-SUGGEST-AC05 | The plugin's mod offers the Next command | test_host_superpowers.py, test_next_suggest_mod.py, test_plugin_files.py |
| NEXT-SUGGEST-AC06 | The mod is checked without a new dependency | test_next_suggest.py, test_next_suggest_mod.py |
| NEXT-SUGGEST-AC07 | Troubleshooting names why a suggestion is missing | test_next_suggest_docs.py |
| NEXT-SUGGEST-AC08 | A reply that only waits for running agents has no Next line | test_next_suggest.py |

## Red and green

| Phase | Command | Exit | Time |
|---|---|---|---|
| red | make -C ../.. test-spec SPEC=NEXT-SUGGEST | 2 | 2026-12-26T07:06:54Z (15.6 s) |
| green | make -C ../.. test-spec SPEC=NEXT-SUGGEST | 0 | 2026-12-26T09:27:41Z (18.9 s) |

## Review

Review: 17 findings; by severity: blocker 0, major 3, minor 12, nit 2; by lens: security 3, spec-compliance 13, task 1; open 0, fixed 17, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-26-next-suggest.md](changes/2026-12-26-next-suggest.md) (earlier: [changes/2026-12-25-next-suggest.md](changes/2026-12-25-next-suggest.md))
