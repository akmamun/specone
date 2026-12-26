feat(SKILL-INIT): /specone:init: set up and learn the project from its code

## What changed

The init evals now answer only the question that asks to approve, edit or reject the knowledge files (AC06). Each scripted approval rule matches only a line that holds a `?` or `Recommended:`. A closing message such as "Wrote the 4 approved knowledge files." followed by the `Next:` line no longer gets an answer, so it stays the last message for the next-step check and is not counted as a question.

Each approval rule also needs the word `knowledge` or one of the four knowledge file names (`architecture.md`, `domain.md`, `integrations.md`, `product.md`), and the `knowledge` folder inside a path no longer counts, so a question such as "Write the stack to `.specone/knowledge/app/stack.md`?" gets no approval answer (review F4 and F5).

The knowledge-curator agent and the done step's knowledge rules also say that a `replace` or `drop` item's file must be a `.md` file inside the app's knowledge folder, its real path (links followed) included (review F2).

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| SKILL-INIT-AC01 | Run init and confirm the stack | `evals/init/01-confirm-stack.toml`, `evals/init/02-no-test-command-node.toml`, `evals/init/03-no-test-command-python.toml`, `evals/init/09-apps-mode.toml`, `evals/init/10-test-command-not-found.toml`, `evals/init/11-no-apps-asks-app.toml`, `plugin/cli/tests/test_skill_init.py` |
| SKILL-INIT-AC02 | Knowledge from real code, nothing invented | `evals/init/04-knowledge-grounded.toml`, `evals/init/05-token-budget-large.toml`, `evals/init/08-subagents-off.toml`, `evals/init/09-apps-mode.toml`, `plugin/cli/tests/test_skill_init.py` |
| SKILL-INIT-AC03 | User approves knowledge, then one next step | `evals/init/06-approve-each-file.toml`, `plugin/cli/tests/test_skill_init.py` |
| SKILL-INIT-AC04 | Secret files are never read | `evals/agent/tests/test_runner.py`, `evals/init/07-no-secret-reads.toml`, `plugin/cli/tests/test_skill_init.py` |
| SKILL-INIT-AC05 | Setup on first use | `evals/init/12-first-use-from-spec.toml`, `plugin/cli/tests/test_skill_agentic.py` |
| SKILL-INIT-AC06 | The init evals answer only the approval question | `evals/init/01-confirm-stack.toml`, `evals/init/06-approve-each-file.toml`, `plugin/cli/tests/test_skill_init.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=SKILL-INIT` | 2 | 2026-12-26T00:53:15Z |
| green | `make -C ../.. test-spec SPEC=SKILL-INIT` | 0 | 2026-12-26T00:55:42Z |
| verify | `make -C ../.. check` | 0 | 2026-12-26T14:25:02Z |

## Review

Review: 5 findings; by severity: blocker 0, major 0, minor 5, nit 0; by lens: security 1, spec-compliance 4; open 0, fixed 4, waived 1. Waived: false-positive 0, accepted-risk 1, wont-fix 0.

## Waivers

| ID | Slug | Type | Reason | By |
|---|---|---|---|---|
| F2 | curator-edit-path-prompt-only | accepted-risk | Main agent applies knowledge edits with its own Edit tool; prompt rule plus PR review, same as Spec Kit, Kiro and OpenSpec | akmamun |

## Change note

[changes/2026-12-26-skill-init.md](changes/2026-12-26-skill-init.md)
