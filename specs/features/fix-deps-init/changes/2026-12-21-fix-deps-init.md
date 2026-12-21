# Change note: Dependency audit, init and validate fixes (FIX-DEPS-INIT)

- Spec: specs/features/fix-deps-init/spec.md
- Date: 2026-12-21
- Type: fix
- Commits: b296d7f7..HEAD on feat/fix-deps-init

## What changed

- AC01: hash-pinned requirements files: continued lines are joined and `--hash=` options are cut, so the pinned versions are read, audited and recorded.
- AC02: a locked direct dependency that is not a registry entry (all seven lockfile kinds, npm v1 included) is never sent to OSV and is listed by name only (`not a registry entry`, constraint null); the exact package.json pin is not used for it.
- AC03: `init` writes non-BMP folder names as valid TOML, the launcher joins surrogate pairs (and keeps a lone surrogate as given), deep settings JSON warns and is kept.
- AC04: a cut-off OSV reply says the service cannot be reached.
- AC05: app names and paths with `\`, `:` or a drive letter are refused by init, validate and stack detect.
- AC06: `validate` warns `multi_app_tests` for an in-progress spec naming two or more apps without its own `test`; `app_for` and `spec_test` now live in project.py.
- AC07: `.specone/.gitignore` ignores `reports/`.

## Decisions

- The audit schema allows `constraint: null`; CLI-INIT-AC03 and CLI-AUDIT-AC01 tests follow the amendments (History lines on cli-init and audit-transitive).
- A uv.lock entry with no `source` counts as a registry entry in both the reader and the transitive walk.

## Review

12 findings (5 major, 5 minor, 2 nit): 11 fixed; F10 (minor) is closed by the History line on audit-transitive.

## Runs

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
