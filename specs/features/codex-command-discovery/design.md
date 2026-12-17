# Design: Discover and use every Specone CLI command in Codex (CODEX-COMMAND-DISCOVERY)

## Host plan

None.

## Approach

Keep ordinary help short. For `all`, use the CLI's grouped `--help` as the command inventory and point to per-group help for nested actions. Update the Codex quick start. Avoid a static command list and extra skills per command.

## Files to change

| File | Change | ACs |
|---|---|---|
| `plugin/skills/help/SKILL.md` | Keep common help short; use CLI help for the full inventory and uncommon commands | CODEX-COMMAND-DISCOVERY-AC01, CODEX-COMMAND-DISCOVERY-AC02, CODEX-COMMAND-DISCOVERY-AC03 |
| `plugin/cli/src/specone/templates/skills/specone-help/SKILL.md` | Regenerate portable skill from source with `make skills` | CODEX-COMMAND-DISCOVERY-AC01, CODEX-COMMAND-DISCOVERY-AC02, CODEX-COMMAND-DISCOVERY-AC03 |
| `README.md` | Add simple Codex help examples | CODEX-COMMAND-DISCOVERY-AC01, CODEX-COMMAND-DISCOVERY-AC02 |
| `plugin/cli/tests/test_codex_command_discovery.py` | Test Codex setup help, inventory discovery and safe command use | CODEX-COMMAND-DISCOVERY-AC01, CODEX-COMMAND-DISCOVERY-AC02, CODEX-COMMAND-DISCOVERY-AC03 |
| `plugin/cli/src/specone/tools.py` | Apply the shared Codex chat invocation rule | CODEX-COMMAND-DISCOVERY-AC01 |
| `plugin/cli/src/specone/templates/skills/specone-done/SKILL.md` | Apply the shared Codex chat invocation rule | CODEX-COMMAND-DISCOVERY-AC01 |
| `plugin/cli/src/specone/templates/skills/specone-fix/SKILL.md` | Apply the shared Codex chat invocation rule | CODEX-COMMAND-DISCOVERY-AC01 |
| `plugin/cli/src/specone/templates/skills/specone-implement/SKILL.md` | Apply the shared Codex chat invocation rule | CODEX-COMMAND-DISCOVERY-AC01 |
| `plugin/cli/src/specone/templates/skills/specone-init/SKILL.md` | Apply the shared Codex chat invocation rule | CODEX-COMMAND-DISCOVERY-AC01 |
| `plugin/cli/src/specone/templates/skills/specone-plan/SKILL.md` | Apply the shared Codex chat invocation rule | CODEX-COMMAND-DISCOVERY-AC01 |
| `plugin/cli/src/specone/templates/skills/specone-review/SKILL.md` | Apply the shared Codex chat invocation rule | CODEX-COMMAND-DISCOVERY-AC01 |
| `plugin/cli/src/specone/templates/skills/specone-security/SKILL.md` | Apply the shared Codex chat invocation rule | CODEX-COMMAND-DISCOVERY-AC01 |
| `plugin/cli/src/specone/templates/skills/specone-spec/SKILL.md` | Apply the shared Codex chat invocation rule | CODEX-COMMAND-DISCOVERY-AC01 |
| `plugin/cli/src/specone/templates/skills/specone-status/SKILL.md` | Apply the shared Codex chat invocation rule | CODEX-COMMAND-DISCOVERY-AC01 |
| `plugin/cli/src/specone/templates/skills/specone-verify/SKILL.md` | Apply the shared Codex chat invocation rule | CODEX-COMMAND-DISCOVERY-AC01 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python standard library (`unittest`, `tempfile`) | Python >=3.11 | `stack.md`; `plugin/cli/pyproject.toml:13` |
| CLI test helper `run_cli` | repository code | `plugin/cli/tests/support.py:1` |

## New dependencies

None.

## Tasks

- [x] 1.1 Write failing Codex command discovery tests (covers: CODEX-COMMAND-DISCOVERY-AC01, CODEX-COMMAND-DISCOVERY-AC02, CODEX-COMMAND-DISCOVERY-AC03; reuse: `run_cli` (`plugin/cli/tests/support.py:1`))
- [ ] 1.2 Update the source help skill and Codex quick start (covers: CODEX-COMMAND-DISCOVERY-AC01, CODEX-COMMAND-DISCOVERY-AC02, CODEX-COMMAND-DISCOVERY-AC03; reuse: grouped CLI help (`plugin/cli/src/specone/cli.py:142`))
- [ ] 1.3 Regenerate portable skills and run the CLI test suite (covers: CODEX-COMMAND-DISCOVERY-AC01, CODEX-COMMAND-DISCOVERY-AC02, CODEX-COMMAND-DISCOVERY-AC03; reuse: `make skills` (`Makefile:85`))

## Auto-replans

- plugin/cli/src/specone/tools.py
