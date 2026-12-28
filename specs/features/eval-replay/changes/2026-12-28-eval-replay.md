# Change note: The eval runner answers Next-line replies and replays saved transcripts offline (EVAL-REPLAY)

- Type: feature
- Date: 2026-12-28
- Spec: `specs/features/eval-replay/spec.md`
- Commit range: a156a05a..HEAD
- Review: 2 findings; by severity: blocker 0, major 0, minor 2, nit 0; by lens: spec-compliance 2; open 0, fixed 2, waived 0.

## What changed

- The release eval's simulated user (`evals/agent/runner.py`) now answers a reply whose last line is `` Next: `<text>` `` with an answer such as `yes`. It does not answer a command, a template or the final offer. The turn counts as a question with `answered_by = "next"`.
- A `Recommended:` line after one blank line now belongs to the lettered question above it, so the runner answers `B: ok` too.
- `python3 evals/agent/runner.py <scenario> --replay <transcript.json>` scores a saved transcript offline: no agent, no project folder, no cost. It prints `pass`, `FAIL` and `skip` lines per check and `differs` lines for replies the runner would now send differently. It exits 0, 1 or 2.
- `evals/README.md` documents both; the CONTRIBUTING.md release bullets name `--replay` as the free pre-check before `make release-eval`.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| EVAL-REPLAY-AC01 | new | `evals/agent/tests/test_runner.py` |
| EVAL-REPLAY-AC02 | new | `evals/agent/tests/test_runner.py` |
| EVAL-REPLAY-AC03 | new (amended once after the spec sync) | `evals/agent/tests/test_runner.py` |
| EVAL-REPLAY-AC04 | new | `evals/agent/tests/test_runner.py` |
| EVAL-REPLAY-AC05 | new | `evals/agent/tests/test_runner.py` |

`plugin/cli/tests/test_eval_replay.py` loads the `EvalReplayTest` class into the CLI suite, so `make test-spec SPEC=EVAL-REPLAY` finds it.

## Decisions made during the work

- Spec sync (owner, 2026-12-28): change the spec. AC03 now names the `before_file` skip for `questions` in `--replay` and the `differs` rule (`<old>` is `<none>` for the last turn and before the next `say` message). Findings F1 and F2 were fixed by this amend; the owner approved it again.
- `make test-spec` only scans the CLI and review suites, so the first red and green runs used `--cmd` and the move guard did not count them. The test loader was added, and red was recorded again with `make test-spec` on the code from before the change (working tree only), then green at HEAD.
- After the amend, the spec left `implementing` with `--no-behavior-change`: only the spec text changed, and green passed again.
- No forced moves, no waivers.

## Follow-ups

- `plugin/cli/tests/test_eval_replay.py` is not in the spec's `tests:` list; adding it needs a new approval.
