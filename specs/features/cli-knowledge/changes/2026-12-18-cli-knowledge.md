# Knowledge citation validation (CLI-KNOWLEDGE)

- Type: fix
- Date: 2026-12-18
- Spec: `specs/features/cli-knowledge/spec.md`
- Commit range: `e8339e96..f36d1f18`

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

## Decisions made during the work

Reuse the existing path and secret-file checks. No waivers or forced moves in this fix.

## Follow-ups

F2 remains open. Use the masked record values for terminal output.
