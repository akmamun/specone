feat(SECURITY-CHECKS): Deterministic security checks in specone audit

## What changed

`specone audit` now runs four deterministic checks, written with the standard library only, while it waits for OSV. It lists secret-named files by path only and never opens them (`secret-file`, `high` when git tracks the file). It scans text files for known secret values and reports the kind, file and line, never the value (`secret-value/<kind>`). It checks GitHub workflows for unpinned `uses:` steps, `pull_request_target` checkouts of pull request code and untrusted event fields in `run:` scripts (`workflow/...`). It warns about Maven, Gradle, Cargo, RubyGems, Composer and NuGet manifests that it does not check (`ecosystem_unchecked`). Check findings go in a new `checks` list in the JSON, a text line each and the SARIF report. The owner can waive one by its check ID, like an advisory. The value scan stops after reading 50 MB in all and reports `secret_scan_capped`. OSV `MAL-` (malicious package) advisories are now `critical`. The docs, the JSON schema, the security skill and the waive skill describe the checks. On this repository (3,300 files, about 25 MB) the checks take about 0.35 s of CPU and 1.1 to 2 s of wall time on a loaded machine, and that time overlaps the OSV lookup.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| SECURITY-CHECKS-AC01 | Secret-named files are listed by path only | plugin/cli/tests/test_secret_list.py, plugin/cli/tests/test_security_checks.py |
| SECURITY-CHECKS-AC02 | Secret values in text files are found and hidden | plugin/cli/tests/test_audit_safe_install.py, plugin/cli/tests/test_more_lockfiles.py, plugin/cli/tests/test_secret_list.py, plugin/cli/tests/test_security_checks.py |
| SECURITY-CHECKS-AC03 | GitHub workflow risks are found by text rules | plugin/cli/tests/test_security_checks.py |
| SECURITY-CHECKS-AC04 | Unchecked ecosystems are named | plugin/cli/tests/test_security_checks.py |
| SECURITY-CHECKS-AC05 | Check findings are reported, waived and capped | plugin/cli/tests/test_audit.py, plugin/cli/tests/test_security_checks.py |
| SECURITY-CHECKS-AC06 | Malicious package advisories are critical | plugin/cli/tests/test_security_checks.py |
| SECURITY-CHECKS-AC07 | Docs and the security skill show the checks | plugin/cli/tests/test_security_checks.py |

## Red and green

| Phase | Command | Exit | Time (UTC) |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=SECURITY-CHECKS` (in `plugin/cli`) | 2 | 2026-12-25T14:58:48Z |
| green | `make -C ../.. test-spec SPEC=SECURITY-CHECKS` (in `plugin/cli`) | 0 | 2026-12-25T15:18:01Z |
| red | `make -C ../.. test-spec SPEC=SECURITY-CHECKS` (in `plugin/cli`) | 2 | 2026-12-25T17:05:14Z |
| green | `make -C ../.. test-spec SPEC=SECURITY-CHECKS` (in `plugin/cli`) | 0 | 2026-12-25T17:12:14Z |
| red | `make -C ../.. test-spec SPEC=SECURITY-CHECKS` (in `plugin/cli`) | 2 | 2026-12-25T17:13:31Z |
| green | `make -C ../.. test-spec SPEC=SECURITY-CHECKS` (in `plugin/cli`) | 0 | 2026-12-25T17:15:36Z |
| red | `make -C ../.. test-spec SPEC=SECURITY-CHECKS` (in `plugin/cli`) | 2 | 2026-12-25T17:17:01Z |
| green | `make -C ../.. test-spec SPEC=SECURITY-CHECKS` (in `plugin/cli`) | 0 | 2026-12-25T17:17:56Z |
| verify | `make -C ../.. check` (in `plugin/cli`) | 2 | 2026-12-25T17:19:07Z |
| green | `make -C ../.. test-spec SPEC=SECURITY-CHECKS` (in `plugin/cli`) | 0 | 2026-12-25T17:57:46Z |
| red | `make -C ../.. test-spec SPEC=SECURITY-CHECKS` (in `plugin/cli`) | 2 | 2026-12-25T17:59:10Z |
| green | `make -C ../.. test-spec SPEC=SECURITY-CHECKS` (in `plugin/cli`) | 0 | 2026-12-25T17:59:37Z |
| verify | `make -C ../.. check` (in `plugin/cli`) | 0 | 2026-12-25T18:00:18Z |

## Review

Review: 11 findings; by severity: blocker 0, major 2, minor 6, nit 3; by lens: security 4, spec-compliance 7; open 0, fixed 11, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-26-security-checks.md](changes/2026-12-26-security-checks.md)
