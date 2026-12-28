# Design: The eval runner answers Next-line replies and replays saved transcripts offline (EVAL-REPLAY)

## Host plan

None.

## Approach

The reply choice inside `play` moves into one pure function,
`pick_reply(text, rules, used, fallback, bare, final_offer)`, that returns
the answer, its `answered_by` and the matched rule. It keeps today's order:
a matching answer rule, then the final offer (stop), then lettered
questions (or the bare fallback), then the new answer-form `Next:` text
(AC01), then the fallback for a `?` or `Recommended:` last line. `play` calls
it with a final-offer test built from `_next_command(root)`; `--replay`
calls it with a test that treats a command-form `Next:` text as the final
offer. So live runs and replays use the same rules.

`next_line(text)` returns the code span of a last non-empty line that is
exactly `` Next: `<text>` ``; `answer_form(text, command)` rejects the live
`command`, commands (`/`, `!`, `$`, first word `specone` or ending in
`/specone`) and templates (empty or ending in `:`). The `questions` check
counts a turn with `answered_by = "next"` as having a suggestion.

`lettered_questions` (AC02) keeps a question open over one blank line when
the next line is a `Recommended:` line (also `**Recommended:**`, any case,
leading spaces); any other line, a second blank line, or no open question
end it as today.

`--replay <file>` (AC03, AC04) is a separate branch in `main`, before any
scenario or agent setup: it checks the arguments and the files (exit 2 with
one `error:` line), rebuilds `Turn`s from the transcript (say index and
session from the scenario's `say` list), recomputes each turn's answer with
`pick_reply`, scores only the workspace-free checks with `evaluate` (a
`questions` check with `before_file`, a `subagent` check with
`summary_max_words` and a `git` check with more than `no_push` are skipped),
judges `next_step` by form, and prints `pass`/`FAIL`/`skip` and `differs`
lines. A turn followed by the next `say` message, or the last turn, counts
as having sent nothing (`<none>`).

Rejected: a second copy of the reply rules for replay (they would drift);
starting a fake agent that replays the texts (it would need a workspace).
Risk: AC01 adds paid turns to scenarios ending on an answer-form `Next:`
line; `max_turns` still caps them.

## Files to change

| File | Change | ACs |
|---|---|---|
| `evals/agent/runner.py` | `pick_reply`, `next_line`, `answer_form`; blank-line `Recommended:`; `--replay` | EVAL-REPLAY-AC01, EVAL-REPLAY-AC02, EVAL-REPLAY-AC03, EVAL-REPLAY-AC04 |
| `evals/README.md` | `--replay`: scored and skipped checks, output, exit codes; `answered_by = "next"` | EVAL-REPLAY-AC05 |
| `CONTRIBUTING.md` | Release bullets name `--replay` as the free pre-check | EVAL-REPLAY-AC05 |
| `CHANGELOG.md` | One line under [0.34.0] Changed | EVAL-REPLAY-AC05 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python `argparse`, `json`, `tomllib`, `re` | Python 3.11+ standard library | already imported by `evals/agent/runner.py:44-59` |

## New dependencies

None.

## Tasks

- [x] 1.1 Write failing tests for the Next-line reply and the blank-line Recommended line (covers: EVAL-REPLAY-AC01, EVAL-REPLAY-AC02; reuse: `scripted` fake agent (evals/agent/tests/test_runner.py:39))
- [x] 1.2 Write failing tests for `--replay` scoring and bad input (covers: EVAL-REPLAY-AC03, EVAL-REPLAY-AC04; reuse: `--keep-failed` transcript test (evals/agent/tests/test_runner.py:183))
- [x] 1.3 Write a failing doc test for `--replay` in the eval and release docs (covers: EVAL-REPLAY-AC05; new pattern: a plain text read of the two doc files)
- [x] 2.1 `pick_reply`, `next_line`, `answer_form`; `questions` counts `next` turns as suggested (covers: EVAL-REPLAY-AC01; reuse: `play` reply rules (evals/agent/runner.py:640))
- [x] 2.2 Blank-line `Recommended:` in `lettered_questions` (covers: EVAL-REPLAY-AC02; reuse: `lettered_questions` (evals/agent/runner.py:715))
- [x] 2.3 `--replay` in `main` (covers: EVAL-REPLAY-AC03, EVAL-REPLAY-AC04; reuse: `evaluate` (evals/agent/runner.py:990), `save_failed` format (evals/agent/runner.py:1298))
- [x] 2.4 Docs and the CHANGELOG line (covers: EVAL-REPLAY-AC05; new pattern: docs only)
