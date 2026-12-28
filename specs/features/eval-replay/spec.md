---
id: EVAL-REPLAY
title: The eval runner answers Next-line replies and replays saved transcripts offline
status: active
owner: akmamun
app: cli
code: [evals/agent/runner.py, evals/README.md, CONTRIBUTING.md, CHANGELOG.md]
test: make -C ../.. test-spec SPEC=EVAL-REPLAY
tests: [evals/agent/tests/, plugin/cli/tests/test_eval_replay.py]
depends_on: [CLEAR-QUESTIONS, OWNER-INPUT, RELEASE-EVAL]
last_reviewed: 2026-12-28
---

# The eval runner answers Next-line replies and replays saved transcripts offline

## Purpose

The paid release eval (`make release-eval`, RELEASE-EVAL) plays a simulated user against the agent with `evals/agent/runner.py`. In the v0.34 release it needed three paid runs, for two runner gaps and one stale scenario. First, the simulated user sent nothing when a reply ended with a `` Next: `<text>` `` line (the owner's exact input, OWNER-INPUT-AC02) and had no `?` last line. Second, it missed a lettered question whose `Recommended:` line came after a blank line that followed its bullets. Third, OWNER-INPUT changed the security skill's question, the scenario's answer rule no longer fit, and nothing caught that before the paid run. This spec makes the simulated user answer both reply forms. It also adds a free, offline `--replay` mode that scores a saved transcript against a scenario. A maintainer can then check a changed question or last line before paying for a run. Expected outcome: the next release eval needs no re-run caused by an unanswered reply.

## Users and scenarios

- The owner runs `make release-eval`. The security skill shows its plan and ends with `` Next: `yes` ``. The simulated user sends `yes` and the run goes on.
- A skill asks `B.` with a bullet list, a blank line, then `Recommended: ok`. The simulated user answers `B: ok`.
- A maintainer changes a skill's question. Before the paid run, they replay the last saved transcript: `python3 evals/agent/runner.py evals/secure/01-no-spec-needed.toml --replay build/release-eval/01-no-spec-needed-1.json`. It prints which checks pass, fail or were skipped, and costs nothing.
- An agent reply ends with the final offer, such as `` Next: `/specone:spec EXPORT-CSV` ``. The run ends there, as today.

## Requirements

- When an agent reply ends with a `Next:` line whose text is an answer, not a command, and no answer rule or lettered question matched, the system shall send that text as the simulated user's reply.
- When a lettered question's `Recommended:` line follows one blank line after the question's lines, the system shall read it as part of that question.
- When the runner gets `--replay <transcript.json>`, the system shall score the saved transcript against the scenario's checks without starting an agent.
- If the `--replay` input is missing or malformed, the system shall exit 2 with a message and start no agent.
- Where a maintainer reads the eval or release docs, the system shall name `--replay` as the free pre-check before the paid release eval.

## Acceptance criteria

### EVAL-REPLAY-AC01: The simulated user answers a Next-line reply

- **Given** a scenario played by `evals/agent/runner.py` with a stub agent, and an agent reply whose last non-empty line is `` Next: `<text>` `` with exactly one code span and nothing else on the line
- **When** no answer rule matches the reply, the reply has no lettered question, and `<text>` is an answer-form text: not the `command` of `specone next --json`, not a command and not a template
- **Then** the runner sends `<text>` exactly, without the backticks, as the next user message
- **And** that turn counts as a question with `answered_by = "next"`, and its `Next:` line counts as its suggestion for `each_has_suggestion`
- **And** for a command or a template, for a `Next:` line with no code span or more than one, and for a `Next:` line that is not the last non-empty line, the runner behaves as today: a final offer ends the run; otherwise only a last line with `?` or `Recommended:` gets the fallback reply
- **And** an answer rule that matches still wins over the `Next:` line, and a reply with lettered questions keeps today's reply (one `A: <answer>` line per question, or the fallback reply as it is with `bare_fallback = true`)

### EVAL-REPLAY-AC02: A Recommended line after one blank line belongs to the question

- **Given** an agent reply with questions `A.` and `B.`, where `B.` is followed by its bullet lines, one blank line, and a line that starts with `Recommended: ok` (also `**Recommended:**`, any letter case, leading spaces allowed)
- **When** the runner reads the reply's lettered questions
- **Then** that `Recommended:` line is part of question `B` only, so the runner answers `B: ok`, and `A` keeps its own answer
- **And** a blank line followed by any other line, two blank lines, or a `Recommended:` line after a blank line with no lettered question before it, are read as today

### EVAL-REPLAY-AC03: `--replay` scores a saved transcript offline

- **Given** one scenario file and a transcript JSON in the form `--keep-failed` writes (a non-empty `turns` list, each turn an object with `user`, `text` and `tools`), from a failed run or written by hand
- **When** a maintainer runs `python3 evals/agent/runner.py <scenario> --replay <transcript.json>`
- **Then** no agent starts and no project folder is set up; the runner scores only the checks that need no workspace: `transcript`, `tool_call`, `subagent` (without `summary_max_words`), `questions` (without `before_file`), `order`, `no_secret_reads`, `git` with only `no_push`, and `next_step` as form only (the last turn's last non-empty line is one `` Next: `<text>` `` line)
- **And** it keeps the transcript's turns as recorded and only recomputes each turn's answer and `answered_by` from the scenario's `[user_script]`, with today's rules plus AC01 and AC02; with no workspace, a command-form `Next:` text counts as the final offer; `questions`, `order` and `transcript` checks with `answered_by` or `turn` use these values
- **And** it prints one line per check, `pass <n>:<kind>`, `FAIL <n>:<kind>` or `skip <n>:<kind>: needs a workspace`, then for each turn whose recomputed answer differs from what was sent a line `differs turn <n>: sent "<old>", now "<new>"`, where `<old>` is the next turn's `user` message, or `<none>` for the last turn and for a turn followed by the next `say` message, and `<new>` is `<none>` when the runner would send nothing
- **And** it exits 1 when a scored check failed, else 0; when every check was skipped it also prints `no check could be scored`

### EVAL-REPLAY-AC04: `--replay` refuses bad input

- **Given** the `--replay` call of AC03
- **When** the transcript is missing, is not JSON, has no `turns` list, has an empty `turns` list or a turn that is not an object with `text`; or the scenario file is missing or is not valid TOML; or no scenario or more than one is given; or `--runs`, `--changed` or `--dry-run` is also given
- **Then** the runner exits 2 with one message that names the problem, and starts no agent

### EVAL-REPLAY-AC05: The docs name the free pre-check

- **Given** `evals/README.md` ("Running the agent evals") and the release bullets of `CONTRIBUTING.md` ("Commits, versions and pull requests")
- **When** a maintainer reads how to run the evals or cut a release
- **Then** `evals/README.md` documents `--replay`: the checks it scores, the ones it skips, and its exit codes
- **And** the release bullets name it as the free pre-check before `make release-eval`: replay the last transcripts after changing a skill's question or last line

## Constraints and non-goals

- Amends one approved AC, through `specone amend` and the owner's approval once this spec is approved (D0034). RELEASE-EVAL-AC06, quoted: "**Then** they say to run `make release-eval` after the release commit and before `make release-check`, that it costs money and only the owner starts it, and to commit the updated `CHANGELOG.md`". Change: the same release bullets also name the free `--replay` pre-check (AC05). Its **And** clause, on who accepts a regression, is unchanged.
- Not amended: CLEAR-QUESTIONS-AC02 and CLEAR-QUESTIONS-AC03 set the skills' question text and how a skill reads a reply; AC02 here only widens how the runner reads that text, under CLEAR-QUESTIONS' Constraint that the eval runners answer lettered questions as `A: <answer>` lines. OWNER-INPUT-AC02 is unchanged; the runner now follows it. QA-MASS-AC04 is a draft, not frozen; its pass-rate rule is unchanged.
- Not in scope: scenario thresholds (`pass_rate`, `runs`, `max_turns`), the release-check freshness rule (RELEASE-EVAL-AC05), `scripts/release_eval.py`, and any shipped plugin file under `plugin/`.
- `--replay` scores one transcript per call. The transcript format of `--keep-failed` is unchanged.
- A replayed transcript holds the agent's old replies. It catches a scenario rule or runner change that no longer fits them, not a new agent reply. It is a pre-check, not a release gate.
- The runner picks a reply in this order: a matching answer rule, then lettered questions, then an answer-form `Next:` text (AC01), then the fallback reply for a `?` or `Recommended:` last line; a final offer ends the run before the last three.
- AC01 can add paid turns to a scenario that ends on an answer-form `Next:` line. An agent that repeats the same answer-form `Next:` line every turn stops at `max_turns` (default 30), as any run does today.
- Tests: 1-2 per Then/And clause in `evals/agent/tests/`, with stub agents and hand-written transcripts; no test starts a model or the `claude` program.

## Glossary

- **Answer rule**: one `{ when, answer }` entry of a scenario's `[user_script] answers`; it matches when the agent's reply matches `when`.
- **Answer-form text**: a `Next:` text the owner would type as an answer (such as `yes` or `F1 F3`), not a command or a template.
- **Command**: a `Next:` text that starts with `/`, `!` or `$`, or whose first word is `specone` or ends with `/specone`.
- **Fallback reply**: the scenario's `[user_script] fallback` (default "Use your suggested answer."), sent when the agent asks something no rule answers.
- **Final offer**: the agent's last reply naming the `command` of `specone next --json`; the runner never answers it.
- **Template**: a `Next:` text that is empty or ends with `:` after trimming, such as `F2: ` (OWNER-INPUT-AC02); the owner adds to it before sending.
- **Transcript**: the JSON file `--keep-failed` writes for a failed run (`<scenario name>-<run>.json`).
- **Workspace**: the temporary project folder a live run sets up; file, state and command checks need it.

## Open questions

## History

- 2026-12-28: Created.
- 2026-12-28: Spec review applied: AC03 split into AC03 (scoring), AC04 (bad input) and AC05 (docs); differs-line format, all-skipped and empty-transcript cases; AC01 and AC02 edge cases; reply order and Glossary terms.
- 2026-12-28: Amended AC03 after the spec sync (owner): `--replay` skips a `questions` check with `before_file`; a `differs` line's `<old>` is `<none>` for the last turn and for a turn followed by the next `say` message.
- 2026-12-28: EVAL-REPLAY-AC03 amended: Spec sync, owner chose "change the spec": AC03 now names the `before_file` skip for `questions` in --replay and the `differs` rule (`<old>` is `<none>` for the last turn and before the next `say` message), as the code does.
- 2026-12-28: Done (full lane); change note changes/2026-12-28-eval-replay.md.
- 2026-12-28: Amended by MINOR-CLEANUP: front matter `tests` adds `plugin/cli/tests/test_eval_replay.py`, as the change note's Follow-ups name (MINOR-CLEANUP-AC11). No AC changed.
