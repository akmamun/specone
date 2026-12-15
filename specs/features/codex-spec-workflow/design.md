# Design: Supported AI tools can discover and run the specone spec workflow (CODEX-SPEC-WORKFLOW)

## Host plan

None.

## Approach

Keep one canonical spec skill. Clarify its discovery description and native
invocations, regenerate its portable copy, and document each platform's entry
point. Codex uses `$specone-spec`; Claude plugin uses `/specone:spec`.
Rejected: a separate Codex plugin, because the existing portable skill is
already installed by `specone init`.

## Files to change

| File | Change | ACs |
|---|---|---|
| `plugin/cli/tests/test_tools.py` | Check selected tool installs expose the spec skill | CODEX-SPEC-WORKFLOW-AC01 |
| `plugin/cli/tests/test_skill_spec.py` | Check idea/ID routes and the existing Claude plugin entry | CODEX-SPEC-WORKFLOW-AC03, CODEX-SPEC-WORKFLOW-AC04, CODEX-SPEC-WORKFLOW-AC05 |
| `plugin/cli/tests/test_codex_spec_workflow.py` | Check documented native invocations | CODEX-SPEC-WORKFLOW-AC02 |
| `README.md` | Show tool-specific skill invocations | CODEX-SPEC-WORKFLOW-AC02, CODEX-SPEC-WORKFLOW-AC05 |
| `docs/install.md` | Clarify invocation in the supported-tools table | CODEX-SPEC-WORKFLOW-AC01, CODEX-SPEC-WORKFLOW-AC02, CODEX-SPEC-WORKFLOW-AC05 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| None | — | No library APIs or dependencies are added |

## New dependencies

None.

## Tasks

- [ ] 1.1 Write AC01 and AC05 tests for selected-tool installation and the Claude plugin entry (covers: CODEX-SPEC-WORKFLOW-AC01, CODEX-SPEC-WORKFLOW-AC05; reuse: `render_portable` (`plugin/cli/src/specone/tools.py:390`))
- [ ] 1.2.1 Write the AC02 discovery metadata test (covers: CODEX-SPEC-WORKFLOW-AC02; reuse: source/portable skill test (`plugin/cli/tests/test_skill_spec.py:258`))
- [ ] 1.2.2 Write the AC03 idea route test (covers: CODEX-SPEC-WORKFLOW-AC03; reuse: route tests in `plugin/cli/tests/test_skill_spec.py:281`)
- [ ] 1.2.3 Write the AC04 spec ID resume test (covers: CODEX-SPEC-WORKFLOW-AC04; reuse: route tests in `plugin/cli/tests/test_skill_spec.py:281`)
- [ ] 1.2.4 Write the AC02 docs test for native skill invocation names (covers: CODEX-SPEC-WORKFLOW-AC02; reuse: supported-tools table (`docs/install.md:140`))
- [ ] 1.3 Document Claude, Codex, and other supported tools' native entry points (covers: CODEX-SPEC-WORKFLOW-AC01, CODEX-SPEC-WORKFLOW-AC02, CODEX-SPEC-WORKFLOW-AC05; reuse: the supported-tools table (`docs/install.md:140`))
