# Design: Knowledge: real sources, the knowledge step and patterns (CLI-KNOWLEDGE)

<!-- Written during planning. Keep it short: specone's job is the evidence,
     not a second plan (D0031). -->

## Host plan

None.

## Approach

Extend the existing knowledge checks, context assembly and init starter files with standard-library parsing and existing CLI guard patterns. Keep source validation, knowledge recording, pattern matching and plan citations in the current knowledge/context modules. Rejected a new dependency because the spec requires standard-library only; rejected a separate subsystem because current check and guard registration already provide the needed paths.

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/src/specone/knowledge.py | Source checks, record command, done guard, pattern parsing and plan checks | AC01, AC02, AC03, AC04, AC05 |
| plugin/cli/src/specone/context.py | Include matching patterns in context output and token count | AC04 |
| plugin/cli/src/specone/init.py | Ship common patterns starter file | AC04 |
| plugin/cli/tests/test_knowledge.py | Cover source, record, guard, pattern and plan behavior | AC01, AC02, AC03, AC04, AC05 |
| plugin/cli/tests/test_init.py | Cover patterns starter | AC04 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python standard library | >=3.11 | stack.md |

## New dependencies

None.

## Tasks

- [ ] 1.1 Write failing tests for knowledge source validation (covers: CLI-KNOWLEDGE-AC01)
- [ ] 1.2 Write failing tests for recording the knowledge step (covers: CLI-KNOWLEDGE-AC02)
- [ ] 1.3 Write failing tests for the done guard (covers: CLI-KNOWLEDGE-AC03)
- [ ] 1.4 Implement source validation, record command and done guard (covers: CLI-KNOWLEDGE-AC01, CLI-KNOWLEDGE-AC02, CLI-KNOWLEDGE-AC03; reuse: check and guard registration in `plugin/cli/src/specone/knowledge.py:168`)
- [ ] 2.1 Write failing tests for matching patterns, init starter and plan citation checks (covers: CLI-KNOWLEDGE-AC04, CLI-KNOWLEDGE-AC05)
- [ ] 2.2 Implement pattern handling and plan checks (covers: CLI-KNOWLEDGE-AC04, CLI-KNOWLEDGE-AC05; reuse: pattern file matching in `plugin/cli/src/specone/knowledge.py:225`)
- [ ] 2.3 Add matching patterns to context assembly (covers: CLI-KNOWLEDGE-AC04; reuse: `matching_patterns` in `plugin/cli/src/specone/context.py:572`)
- [ ] 2.4 Ship patterns.md from init and verify starter coverage (covers: CLI-KNOWLEDGE-AC04; reuse: `COMMON_FILES` in `plugin/cli/src/specone/init.py:71`)
