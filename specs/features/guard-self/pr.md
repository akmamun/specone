feat(GUARD-SELF): The guard protects its own launcher and hook files

## What changed

The guard now protects its own files. Agents can no longer write, delete,
move or `chmod` the project launcher (`.specone/bin/`) or
`.github/hooks/specone.json`, or remove a folder that holds one; only
`specone init` writes them. In `.codex/hooks.json` and
`.gemini/settings.json` an agent may change other settings, but not remove,
change or hide the specone hook. `git checkout <rev> --`,
`git restore --source` and readable patches that touch a guarded file are
refused. Owner steps run the project launcher only when it equals the one
`specone init` would write, and run that exact text with `python -I`;
otherwise they warn and run in the plugin's CLI. `specone init` rewrites a
launcher an older specone shipped and keeps any other one with a
`launcher_kept` warning. The docs list what is protected and the gaps that
stay open.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| GUARD-SELF-AC01 | Agents cannot write the launcher or the specone hook file | `plugin/cli/tests/test_guard_self.py` |
| GUARD-SELF-AC02 | Shared hook files keep the specone hook | `plugin/cli/tests/test_guard_self.py` |
| GUARD-SELF-AC03 | Proof files cannot be restored or patched from git | `plugin/cli/tests/test_guard_self.py` |
| GUARD-SELF-AC04 | Owner steps run only the launcher specone writes | `plugin/cli/tests/test_guard_self.py`, `plugin/cli/tests/test_owner_commands_cli.py`, `plugin/cli/tests/test_flow_trim.py` |
| GUARD-SELF-AC05 | init still writes the launcher and the hooks | `plugin/cli/tests/test_guard_self.py` |
| GUARD-SELF-AC06 | The docs say what is protected and what is not | `plugin/cli/tests/test_guard_self.py` |
| GUARD-SELF-AC07 | init rewrites a launcher an older specone wrote | `plugin/cli/tests/test_guard_self.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=GUARD-SELF` | 2 | 2026-12-27T14:13:53Z |
| green | `make -C ../.. test-spec SPEC=GUARD-SELF` | 0 | 2026-12-28T00:41:09Z |
| verify | `make -C ../.. check` | 0 | 2026-12-28T04:55:06Z |

## Review

Review: 34 findings; by severity: blocker 0, major 18, minor 13, nit 3; by lens: security 20, spec-compliance 14; open 1, fixed 31, waived 2. Waived: false-positive 0, accepted-risk 2, wont-fix 0.

## Waivers

| ID | Slug | Type | Reason | By |
|---|---|---|---|---|
| F27 | piped-patch-text-unchecked | accepted-risk | Known gaps by owner decision 2026-12-28, in the spec Constraints and docs/security.md | akmamun |
| F28 | shared-hook-chmod-unreadable | accepted-risk | Known gaps by owner decision 2026-12-28, in the spec Constraints and docs/security.md | akmamun |

## Change note

[changes/2026-12-28-guard-self.md](changes/2026-12-28-guard-self.md)
