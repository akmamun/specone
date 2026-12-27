# Change note: The next command shows as Claude Code's prompt suggestion (NEXT-SUGGEST)

- Type: feature
- Date: 2026-12-25
- Spec: `specs/features/next-suggest/spec.md`
- Commit range: 3eca73295cf46909e9ec878e321dbef74493eb08..HEAD
- Review: 12 findings; by severity: blocker 0, major 3, minor 9, nit 0; by lens: security 3, spec-compliance 8, task 1; open 0, fixed 12, waived 0.

## What changed

- Every skill now puts its offer ("Shall I run it?") above the `Next:` line, so the command is always the last line of the reply.
- The security skill ends a fix round with a commit command: `git add -u`, then `git add` with each new file named, then `git commit -m "fix: security fixes <date>"`. It never uses `git add -A` or `git add .`, so an untracked secret file is never staged.
- Every `Next:` example in the skills is one command you can type.
- With copied Claude Code skills, owner steps show as `! .specone/bin/specone ...`, so they run from the prompt.
- New plugin mod `plugin/hooks/next-suggest.js` (terminal only). It turns the last `Next:` command into Claude Code's prompt suggestion. It offers a command only in a known form: a `/specone:` skill command, `$specone-<name>`, a `! specone ...` command, or the security commit command. Anything else (`! rm -rf ~`, `! curl ... | sh`, a plain sentence) gives no suggestion.
- While only the skill's own agents are running, the reply ends with one plain waiting line and no `Next:` line.
- New troubleshooting entry "Prompt suggestion missing", linked from the guide and the install page.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| NEXT-SUGGEST-AC01: The offer goes above the Next line, in every skill | new | test_next_hint.py, test_next_suggest.py |
| NEXT-SUGGEST-AC02: The security skill's last step is a command | new (amended) | test_skill_secure.py |
| NEXT-SUGGEST-AC03: Every Next example is one typeable command | new | test_next_suggest.py |
| NEXT-SUGGEST-AC04: Owner steps with copied Claude Code skills run from the prompt | new | test_next_suggest_owner.py, test_owner_commands_cli.py |
| NEXT-SUGGEST-AC05: The plugin's mod offers the Next command | new (amended) | test_host_superpowers.py, test_next_suggest_mod.py, test_plugin_files.py |
| NEXT-SUGGEST-AC06: The mod is checked without a new dependency | new | test_next_suggest.py, test_next_suggest_mod.py |
| NEXT-SUGGEST-AC07: Troubleshooting names why a suggestion is missing | new | test_next_suggest_docs.py |
| NEXT-SUGGEST-AC08: A reply that only waits for running agents has no Next line | new | test_next_suggest.py |

## Decisions made during the work

- Owner (2026-12-25): added AC08 for the reply that only waits for running agents; kept 8 ACs.
- Owner (2026-12-25): fixed review findings F2 (the mod suggested any `! <shell>` text) and F3 (`git add -A` could stage secrets) by amending AC02 and AC05.
- Approved ACs of other specs are amended by History lines only: SKILL-SECURE, SECURE-VIA-SPEC, OWNER-COMMANDS, HUMAN-COMMANDS, OWNER-NEXT, NEXT-HINT, NEXT-ONE-STEP, HOST-SUPERPOWERS, PLUGIN-BASE, HUMAN-NEXT-STEP.
- No waivers, no forced moves.
- Verify failed once: three test lines over the length limit, and the done and verify skills had lost the `references/` file names that INSTALL-ANY-TOOL-AC02 checks. Fixed with no behavior change; the route skills stay under the size limit.

## Follow-ups

- Once per release, the owner checks the suggestion live (CONTRIBUTING.md, AC06).
- `! specone ...` commands that hold `<placeholder>` text (the waive step) get no suggestion by design: `<` and `>` are shell redirection.
