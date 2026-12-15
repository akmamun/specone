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
| `plugin/cli/tests/test_skill_spec.py` | Check discovery metadata and new/resume routes | CODEX-SPEC-WORKFLOW-AC02, CODEX-SPEC-WORKFLOW-AC03, CODEX-SPEC-WORKFLOW-AC04, CODEX-SPEC-WORKFLOW-AC05 |
| `plugin/skills/spec/SKILL.md` | Clarify native discovery and invocation guidance | CODEX-SPEC-WORKFLOW-AC02, CODEX-SPEC-WORKFLOW-AC03, CODEX-SPEC-WORKFLOW-AC04, CODEX-SPEC-WORKFLOW-AC05 |
| `plugin/cli/src/specone/templates/skills/specone-spec/SKILL.md` | Regenerate portable skill from canonical source | CODEX-SPEC-WORKFLOW-AC02, CODEX-SPEC-WORKFLOW-AC03, CODEX-SPEC-WORKFLOW-AC04 |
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
- [ ] 1.2 Write AC02, AC03, and AC04 tests for discovery metadata and the idea/ID routes (covers: CODEX-SPEC-WORKFLOW-AC02, CODEX-SPEC-WORKFLOW-AC03, CODEX-SPEC-WORKFLOW-AC04; reuse: source/portable skill test (`plugin/cli/tests/test_skill_spec.py:258`))
- [ ] 1.3 Clarify skill discovery description and native invocation guidance (covers: CODEX-SPEC-WORKFLOW-AC02, CODEX-SPEC-WORKFLOW-AC03, CODEX-SPEC-WORKFLOW-AC04, CODEX-SPEC-WORKFLOW-AC05; reuse: `PLUGIN_COMMAND_RE` (`plugin/cli/src/specone/tools.py:377`))
- [ ] 1.4 Regenerate the portable skill from the plugin source (covers: CODEX-SPEC-WORKFLOW-AC02, CODEX-SPEC-WORKFLOW-AC03, CODEX-SPEC-WORKFLOW-AC04; reuse: `make skills` (`Makefile:85`))
- [ ] 1.5 Document Claude, Codex, and other supported tools' native entry points (covers: CODEX-SPEC-WORKFLOW-AC01, CODEX-SPEC-WORKFLOW-AC02, CODEX-SPEC-WORKFLOW-AC05; reuse: the supported-tools table (`docs/install.md:140`))
