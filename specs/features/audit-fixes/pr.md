feat(AUDIT-FIXES): fix the small-fix check, raised waived findings, unmasked code and the launcher

## What changed

- AUDIT-FIXES-AC01: `specone findings fixcheck` accepts the red run that `specone testrun` makes for the spec itself (`test_spec`, or `test` narrowed to the spec's test files). An uncommitted change to `.specone/config.toml` or `spec.md` still fails the check.
- AUDIT-FIXES-AC02: the size check of a small fix leaves out the uncommitted `review.sarif` in the spec's own folder.
- AUDIT-FIXES-AC03: when a review reports a waived finding again with a higher severity, a new open finding appears and the waived one stays as it was.
- AUDIT-FIXES-AC04: more secret values in code are masked, in the CLI and in the review Action: names with a type, Go `:=`, `os.environ["API_KEY"] = ...`, `os.getenv` defaults, `=>`, escaped JSON, the default in `os.environ.get(...)`, Go `const` with a type and a type such as `str|None`.
- AUDIT-FIXES-AC05: a file such as `re.py` next to the project launcher no longer breaks it. `specone init` updates an older unchanged launcher.

Known gap: some code forms stay unmasked; `docs/security.md` lists the main ones, and the owner accepted the rare ones of F16 and F17.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| AUDIT-FIXES-AC01 | fixcheck accepts the spec's own test run | `plugin/cli/tests/test_audit_fixes.py` |
| AUDIT-FIXES-AC02 | The size check leaves out the spec's own review.sarif | `plugin/cli/tests/test_audit_fixes.py` |
| AUDIT-FIXES-AC03 | A raised severity opens a new finding | `plugin/cli/tests/test_audit_fixes.py` |
| AUDIT-FIXES-AC04 | More code assignments are masked | `plugin/cli/tests/test_audit_fixes.py` |
| AUDIT-FIXES-AC05 | The launcher loads no module from its own folder | `plugin/cli/tests/test_audit_fixes.py`, `plugin/cli/tests/fixtures/launchers/cf73bfd8.tmpl` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=AUDIT-FIXES` | 2 | 2026-12-29T02:07:05Z (14.6 s) |
| green | `make -C ../.. test-spec SPEC=AUDIT-FIXES` | 0 | 2026-12-29T03:21:56Z (17.9 s) |
| red (review fix) | `make -C ../.. test-spec SPEC=AUDIT-FIXES` | 2 | 2026-12-29T03:25:46Z (15.9 s) |
| green (review fix) | `make -C ../.. test-spec SPEC=AUDIT-FIXES` | 0 | 2026-12-29T03:31:30Z (16.8 s) |
| verify | `make -C ../.. check` | 0 | 2026-12-29T07:16:14Z (1,132 s) |
| red (AC04 amend and review) | `make -C ../.. test-spec SPEC=AUDIT-FIXES` | 2 | 2026-12-29T10:28:07Z (33.6 s) |
| green (AC04 amend and review) | `make -C ../.. test-spec SPEC=AUDIT-FIXES` | 0 | 2026-12-29T10:57:55Z (59.0 s) |
| red (AC04 amend and review) | `make -C ../.. test-spec SPEC=AUDIT-FIXES` | 2 | 2026-12-29T11:06:35Z (65.1 s) |
| green (AC04 amend and review) | `make -C ../.. test-spec SPEC=AUDIT-FIXES` | 0 | 2026-12-29T11:11:19Z (52.0 s) |
| red (AC04 amend and review) | `make -C ../.. test-spec SPEC=AUDIT-FIXES` | 2 | 2026-12-29T11:16:40Z (34.7 s) |
| red (AC04 amend and review) | `make -C ../.. test-spec SPEC=AUDIT-FIXES` | 2 | 2026-12-29T11:18:49Z (40.3 s) |
| green (AC04 amend and review) | `make -C ../.. test-spec SPEC=AUDIT-FIXES` | 0 | 2026-12-29T11:20:08Z (44.7 s) |
| verify (after the AC04 amend) | see `state.json` | see `state.json` | see `state.json` |

## Review

Review: 17 findings; by severity: blocker 0, major 6, minor 7, nit 4; by lens: security 8, spec-compliance 8, task 1; open 0, fixed 15, waived 2. Waived: false-positive 0, accepted-risk 2, wont-fix 0.

## Waivers

| ID | Slug | Type | Reason | By |
|---|---|---|---|---|
| F16 | value-ending-in-key-equals-hides-next-name | accepted-risk | Rare forms, older versions have the same gap or it hides too much | akmamun |
| F17 | any-pass-misses-value-ending-in-backslash | accepted-risk | Rare forms, older versions have the same gap or it hides too much | akmamun |

## Change note

[changes/2026-12-29-audit-fixes.md](changes/2026-12-29-audit-fixes.md)
