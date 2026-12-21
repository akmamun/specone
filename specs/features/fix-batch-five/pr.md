fix(FIX-BATCH-FIVE): close the v0.30.0 review gaps

## What changed

- AC01: the human-only and `--force` checks read words as bash makes them. `$'...'` outside quotes is decoded (`\xHH`, octal, `\u`, `\U`, one-letter escapes; unknown escapes keep the backslash; the text ends at a NUL; line breaks become spaces) before the command is split, and brace lists (comma lists, `{x..y[..step]}` sequences, nested) are expanded per word. `{}`, `{a}` and `${...}` stay literal. A specone command whose brace lists make more than 256 words, that passes the shared caps (2048 brace marks, 1024 expansion steps per command), or that still holds an unread `$'...'` escape is refused as `a command too complex to check`; an error while reading a specone command refuses it too. A part with a quoted or escaped brace mark and a human-only word is read on its raw text. The secret guard and the proof-file check are unchanged.
- AC02: `specone`, in any case, and `specone.cmd`, `.exe`, `.bat`, `.py` as the last path part (after `/` or `\`) count as the CLI.
- AC03: the `[models]` comment in `specone init` and the guide's `[models]` rows say `light` is used by the spec review and the knowledge step, and `default` is not read by any step yet.
- AC04: review/ARCHITECTURE.md names `github_error`, the 2, 4 and 8 second server-error retries, `publish.resend`, the 100-pull-request store prune, the `--batch-check` and 64 MB blob batches, and the wider `_stopped_before_review`.
- AC05: the spec skill's Finish names the `cancelled` next step (`/specone:spec <idea>`); the review skill's step 3 opens with "Only blocker and major findings go to the second pass". Portable copies regenerated.
- History lines on FIX-BATCH-FOUR (AC08), HUMAN-ONLY, GUARD-GAPS (review F2 closed) and SKILL-BUILD (its AC02 skill-text test follows AC05).

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| FIX-BATCH-FIVE-AC01 | Brace lists and ANSI-C escapes are read as bash does | plugin/cli/tests/test_fix_batch_five.py |
| FIX-BATCH-FIVE-AC02 | Windows launcher names are the CLI | plugin/cli/tests/test_fix_batch_five.py |
| FIX-BATCH-FIVE-AC03 | The models docs name the spec review | plugin/cli/tests/test_fix_batch_five.py |
| FIX-BATCH-FIVE-AC04 | The review Action notes match v0.30.0 | plugin/cli/tests/test_fix_batch_five.py |
| FIX-BATCH-FIVE-AC05 | Two skill sentences say what the CLI does | plugin/cli/tests/test_fix_batch_five.py, plugin/cli/tests/test_skill_build.py |

## Red and green

| Phase | Command | Exit | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-21T12:41:15Z |
| green | `make -C ../.. test` | 2 | 2026-12-21T12:47:20Z |
| green | `make -C ../.. test` | 0 | 2026-12-21T12:50:24Z |
| green | `make -C ../.. test` | 0 | 2026-12-21T13:03:15Z |
| green | `make -C ../.. test` | 0 | 2026-12-21T13:12:41Z |
| verify | `make -C ../.. check` | 0 | 2026-12-21T13:18:08Z |

## Review

14 findings over three review rounds (1 blocker, 5 major, 6 minor, 2 nit): F2-F10 fixed. F11 and F13 (major) fixed in 9239e7e7 and waived by akmamun, because they were recorded after the fix and the store kept them open. Open: F1 (minor, the brace caps are not named in AC01's text), F12 (minor) and F14 (nit), both fixed in 9239e7e7 and listed in docs/proposals/2026-12-21-v030-followups.md.

## Waivers

| ID | Slug | Reason | By |
|---|---|---|---|
| F11 | brace-quoted-delimiters | fixed in 9239e7e7 (quoted brace marks read raw); recorded after the fix | akmamun |
| F13 | ansi-c-comment-heredoc-quote | fixed in 9239e7e7 (unread `$'...'` escapes refused); recorded after the fix | akmamun |

## Change note

[changes/2026-12-21-fix-batch-five.md](changes/2026-12-21-fix-batch-five.md)
