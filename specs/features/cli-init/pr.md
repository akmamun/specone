fix(CLI-INIT): Initialize specone in a project

## What changed

- `specone init` no longer treats a package folder inside a Python app
  (such as a Django app folder next to the root `requirements.txt`) as an
  app of its own (CLI-INIT-AC08, new).
- The root app always takes the project folder's name, not a root
  `package.json` `name` such as `my-app`; sub-folder apps keep their
  `package.json` name (CLI-INIT-AC01, changed).
- Existing configs keep their `[[apps]]` names (CLI-INIT-AC03).

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| CLI-INIT-AC01 | Detect apps | `plugin/cli/tests/test_frontend_ready.py`, `plugin/cli/tests/test_init.py`, `plugin/cli/tests/test_init_django_apps.py`, `plugin/cli/tests/test_init_root_name.py` |
| CLI-INIT-AC02 | Write config, knowledge files and AGENTS.md | `plugin/cli/tests/test_init.py` |
| CLI-INIT-AC03 | Never overwrite | `plugin/cli/tests/test_init.py` |
| CLI-INIT-AC04 | Common knowledge starter files | `plugin/cli/tests/test_init.py` |
| CLI-INIT-AC05 | Launcher | `evals/install-any-tool/04-dist-submodule-clone.toml`, `plugin/cli/tests/test_ci_dedup.py`, `plugin/cli/tests/test_dist.py`, `plugin/cli/tests/test_init.py`, `plugin/cli/tests/test_init_nudge.py` |
| CLI-INIT-AC06 | Knowledge mode common or app-based | `plugin/cli/tests/test_context.py`, `plugin/cli/tests/test_init.py` |
| CLI-INIT-AC07 | Old names are updated after an upgrade | `plugin/cli/tests/test_upgrade.py` |
| CLI-INIT-AC08 | A package folder inside a Python app is part of that app | `plugin/cli/tests/test_init_django_apps.py`, `plugin/cli/tests/test_stack_drift.py` |

## Red and green

| Run | Command (in `plugin/cli`) | Exit code | Time (UTC) |
|---|---|---|---|
| red (amended AC01) | `make -C ../.. test` | 2 | 2026-12-22T06:39:12Z |
| green | `make -C ../.. test` | 0 | 2026-12-22T07:48:14Z |

An earlier red run for AC08 (2026-12-22T05:51:04Z, exit code 2) came
before the AC01 amendment.

## Review

- By severity: minor 2
- By lens: spec-compliance 2
- Open 0, fixed 2, waived 0, accepted 0.

## Waivers

Waivers: none.

## Change note

[changes/2026-12-22-cli-init.md](changes/2026-12-22-cli-init.md)
