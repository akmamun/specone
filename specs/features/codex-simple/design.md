# Design: Plain Codex requests (CODEX-SIMPLE)

## Host plan

None.

## Approach

Use the existing project instructions and step-specific skill files. Keep Codex guidance conditional and regenerate portable skills with make skills.
Test the installed instructions in a temporary project and compare the setup example.

## Files to change

| File | Change | ACs |
|---|---|---|
| README.md and plugin/cli/src/specone/templates/AGENTS.md | Route feature requests | CODEX-SIMPLE-AC01 |
| plugin/skills/spec/ and generated portable skills | Clarification, summary and continuation | CODEX-SIMPLE-AC02, CODEX-SIMPLE-AC03, CODEX-SIMPLE-AC04 |
| plugin/cli/tests/test_codex_simple.py | Exercise setup | CODEX-SIMPLE-AC01, CODEX-SIMPLE-AC02, CODEX-SIMPLE-AC03, CODEX-SIMPLE-AC04 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| unittest and tempfile | Python >=3.11 | stack.md |

## New dependencies

None.

## Tasks

- [x] 1.1 Test and document plain requests (covers: CODEX-SIMPLE-AC01; reuse: guidance (`plugin/cli/src/specone/init.py:523`))
- [x] 1.2 Batch missing decisions (covers: CODEX-SIMPLE-AC02; reuse: guidance (`plugin/skills/spec/new-spec.md:43`))
- [x] 1.3 Present one approval summary (covers: CODEX-SIMPLE-AC03; reuse: guidance (`plugin/skills/spec/new-spec.md:89`))
- [x] 1.4 Continue by lane and report evidence (covers: CODEX-SIMPLE-AC04; reuse: guidance (`plugin/skills/spec/SKILL.md:15`))
