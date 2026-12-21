fix(FIX-DEPS-INIT): dependency audit, init and validate fixes

## What changed

- Hash-pinned requirements are read (AC01).
- A private (non-registry) locked dependency never reaches OSV or stack.md, in all seven lockfile kinds (AC02).
- `init` handles emoji folder names and deep settings JSON; the launcher keeps any path (AC03).
- A cut-off OSV reply says the service cannot be reached (AC04).
- Bad app names and paths are refused everywhere (AC05).
- `validate` warns when only the first of several apps' tests run (AC06).
- `.specone/.gitignore` ignores `reports/` (AC07).

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| FIX-DEPS-INIT-AC01 | Hash-pinned requirements files are read | plugin/cli/tests/test_fix_deps_init.py |
| FIX-DEPS-INIT-AC02 | Direct non-registry dependencies stay private | plugin/cli/tests/test_audit.py, plugin/cli/tests/test_fix_deps_init.py |
| FIX-DEPS-INIT-AC03 | init handles non-BMP names and deep settings JSON | plugin/cli/tests/test_fix_deps_init.py |
| FIX-DEPS-INIT-AC04 | A cut-off OSV reply reads as "cannot reach" | plugin/cli/tests/test_fix_deps_init.py |
| FIX-DEPS-INIT-AC05 | App names and paths cannot leave the project | plugin/cli/tests/test_fix_deps_init.py |
| FIX-DEPS-INIT-AC06 | A spec that names two apps gets a warning | plugin/cli/tests/test_fix_deps_init.py |
| FIX-DEPS-INIT-AC07 | Generated reports are not committed | plugin/cli/tests/test_fix_deps_init.py, plugin/cli/tests/test_init.py |

## Red and green

| Phase | Command | Exit | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-20T16:52:11Z |
| green | `make -C ../.. test` | 2 | 2026-12-20T17:03:24Z |
| green | `make -C ../.. test` | 0 | 2026-12-20T17:07:02Z |
| red | `make -C ../.. test` | 2 | 2026-12-21T00:43:06Z |
| green | `make -C ../.. test` | 2 | 2026-12-21T01:00:33Z |
| green | `make -C ../.. test` | 0 | 2026-12-21T01:11:10Z |
| green | `make -C ../.. test` | 0 | 2026-12-21T01:25:16Z |
| green | `make -C ../.. test` | 0 | 2026-12-21T09:26:49Z |

## Review

12 findings: 5 major, 5 minor, 2 nit (security 1, spec-compliance 11). Fixed 11; open 1 (F10, minor, closed by the audit-transitive History line); waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-21-fix-deps-init.md](changes/2026-12-21-fix-deps-init.md)
