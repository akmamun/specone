fix(CLI-KNOWLEDGE): validate citations under dot directories

## What changed

Knowledge validation now checks backticked citations under dot directories. It reports missing files and lines beyond the end of a file, including when the path begins with `./`. This fixes CLI-KNOWLEDGE-AC01 without changing approved criteria.

## Acceptance criteria

| AC | Criterion | Tests |
|---|---|---|
| CLI-KNOWLEDGE-AC01 | Knowledge sources exist | plugin/cli/tests/test_knowledge.py |
| CLI-KNOWLEDGE-AC02 | Record the knowledge step | plugin/cli/tests/test_knowledge.py |
| CLI-KNOWLEDGE-AC03 | Done needs the knowledge step | plugin/cli/tests/test_knowledge.py, plugin/cli/tests/test_workflow.py |
| CLI-KNOWLEDGE-AC04 | Patterns in the context | plugin/cli/tests/test_init.py, plugin/cli/tests/test_knowledge.py, plugin/cli/tests/test_skill_review.py |
| CLI-KNOWLEDGE-AC05 | The plan cites real code | plugin/cli/tests/test_knowledge.py |

## Red and green

- red `make -C ../.. test` exited 2 at 2026-12-18T11:10:28Z.
- green `make -C ../.. test` exited 0 at 2026-12-18T11:15:55Z.
- verify `make -C ../.. check` exited 0 at 2026-12-18T11:20:54Z.

## Review

Spec compliance found one major issue (F1, fixed). Security found one minor issue (F2, open) in terminal output masking.

## Waivers

None.

## Change note

[Knowledge citation validation](changes/2026-12-18-cli-knowledge.md)
