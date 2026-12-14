feat(NEXT-HINT): the Next line is the exact text to type

## What changed

Every user-facing skill (spec, fix, status, help, init, security) and its portable copy ends each reply with exactly one `Next:` line as the last line: the step `specone next` gives, as exactly the text to type. An agent step is `/specone:<name>` (`specone-<name>` in portable copies); a human step is the `cli_command` from `specone next`, written `! <cli_command>` in Claude Code and bare elsewhere. No condition words and nothing else on the line; a step the user takes first goes above it. Claude Code's grey prompt hint then shows that exact text.

AC02 (a hint-rate eval) was dropped by the owner: headless Claude Code 2.1.332 sends no `prompt_suggestion` message. See `docs/proposals/2026-12-14-hint-eval.md`. Also removes the cancelled HINT-ON draft (prompt suggestions are on by default in Claude Code).

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| NEXT-HINT-AC01 | The Next line is exact and unconditional | `plugin/cli/tests/test_next_hint.py` |

## Red and green

| Phase | Command | Exit | Time (UTC) |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-13T18:30:29Z |
| green | `make -C ../.. test` | 0 | 2026-12-13T18:43:06Z |
| green | `make -C ../.. test` | 0 | 2026-12-13T18:50:25Z |
| red | `make -C ../.. test` | 2 | 2026-12-13T18:55:04Z |
| green | `make -C ../.. test` | 0 | 2026-12-13T18:57:08Z |
| green | `make -C ../.. test` | 0 | 2026-12-13T19:00:04Z |
| green | `make -C ../.. test` | 0 | 2026-12-13T19:06:15Z |
| red | `make -C ../.. test` | 2 | 2026-12-14T00:07:37Z |
| green | `make -C ../.. test` | 0 | 2026-12-14T00:09:36Z |

Verify: `make -C ../.. check` and `make -C ../.. test` pass (3,246 tests); `specone validate --require-tests` clean; spec sync: no mismatches.

## Review

4 findings, all fixed: major 1, minor 1, nit 2; by lens: spec-compliance 3, security 1. Open 0, fixed 4, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-14-next-hint.md](changes/2026-12-14-next-hint.md)
