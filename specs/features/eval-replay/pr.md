feat(EVAL-REPLAY): The eval runner answers Next-line replies and replays saved transcripts offline

## What changed

- The release eval's simulated user answers a reply that ends with an answer-form `` Next: `<text>` `` line (not a command, template or final offer), counted as `answered_by = "next"`.
- A `Recommended:` line after one blank line belongs to its lettered question (`B: ok`).
- New `runner.py <scenario> --replay <transcript.json>`: scores a saved transcript offline (no agent, no workspace), prints `pass`/`FAIL`/`skip` and `differs` lines, exits 0, 1 or 2.
- `evals/README.md` and the CONTRIBUTING.md release bullets name `--replay` as the free pre-check before `make release-eval`.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| EVAL-REPLAY-AC01 | The simulated user answers a Next-line reply | `evals/agent/tests/test_runner.py` |
| EVAL-REPLAY-AC02 | A Recommended line after one blank line belongs to the question | `evals/agent/tests/test_runner.py` |
| EVAL-REPLAY-AC03 | `--replay` scores a saved transcript offline | `evals/agent/tests/test_runner.py` |
| EVAL-REPLAY-AC04 | `--replay` refuses bad input | `evals/agent/tests/test_runner.py` |
| EVAL-REPLAY-AC05 | The docs name the free pre-check | `evals/agent/tests/test_runner.py` |

`plugin/cli/tests/test_eval_replay.py` runs these tests in the CLI suite.

## Red and green

- red: `make -C ../.. test-spec SPEC=EVAL-REPLAY`, exit 2 (18 assertion failures), 3.8 s
- green: `make -C ../.. test-spec SPEC=EVAL-REPLAY`, exit 0, 4.1 s (again after the AC03 amend: exit 0, 4.2 s)
- verify: `make -C ../.. check`, exit 0, 557 s

## Review

Review: 2 findings; by severity: blocker 0, major 0, minor 2, nit 0; by lens: spec-compliance 2; open 0, fixed 2, waived 0.

Both findings were fixed by the owner-approved AC03 amend. Security: no findings. Spec sync clean.

## Waivers

Waivers: none

## Change note

`specs/features/eval-replay/changes/2026-12-28-eval-replay.md`
