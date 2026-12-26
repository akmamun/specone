# Change note: Deterministic security checks in specone audit (SECURITY-CHECKS)

- Type: feature
- Date: 2026-12-26
- Spec: `specs/features/security-checks/spec.md`
- Commit range: 3eca7329..HEAD
- Review: 12 findings; by severity: blocker 0, major 2, minor 7, nit 3; by lens: security 4, spec-compliance 8; open 0, fixed 12, waived 0.

## What changed

`specone audit` now runs four deterministic checks, written with the standard library only, while it waits for OSV. It lists secret-named files by path only and never opens them (`secret-file`, `high` when git tracks the file). It scans text files for known secret values and reports the kind, file and line, never the value (`secret-value/<kind>`). It checks GitHub workflows for unpinned `uses:` steps, `pull_request_target` checkouts of pull request code and untrusted event fields in `run:` scripts (`workflow/...`). It warns about Maven, Gradle, Cargo, RubyGems, Composer and NuGet manifests that it does not check (`ecosystem_unchecked`). Check findings go in a new `checks` list in the JSON, a text line each and the SARIF report. The owner can waive one by its check ID, like an advisory. The value scan stops after reading 50 MB in all and reports `secret_scan_capped`. OSV `MAL-` (malicious package) advisories are now `critical`. The docs, the JSON schema, the security skill and the waive skill describe the checks. On this repository (3,300 files, about 25 MB) the checks take about 0.35 s of CPU and 1.1 to 2 s of wall time on a loaded machine, and that time overlaps the OSV lookup.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| SECURITY-CHECKS-AC01 | new | plugin/cli/tests/test_secret_list.py, plugin/cli/tests/test_security_checks.py |
| SECURITY-CHECKS-AC02 | new | plugin/cli/tests/test_audit_safe_install.py, plugin/cli/tests/test_more_lockfiles.py, plugin/cli/tests/test_secret_list.py, plugin/cli/tests/test_security_checks.py |
| SECURITY-CHECKS-AC03 | new | plugin/cli/tests/test_security_checks.py |
| SECURITY-CHECKS-AC04 | new | plugin/cli/tests/test_security_checks.py |
| SECURITY-CHECKS-AC05 | new | plugin/cli/tests/test_audit.py, plugin/cli/tests/test_security_checks.py |
| SECURITY-CHECKS-AC06 | new | plugin/cli/tests/test_security_checks.py |
| SECURITY-CHECKS-AC07 | new | plugin/cli/tests/test_security_checks.py |

## Decisions made during the work

- The secret-value patterns moved into `secrets.SECRET_VALUE_KINDS`; `SECRET_VALUE_RE` is built from them, so masking is unchanged. Each pattern is searched on its own, because the joined regex took 19 s on this repository.
- The checks run in a worker thread while the OSV lookup waits on the network. An OSV error still exits 1 and the check results are dropped.
- History amend lines (AC text unchanged) were added during the build for SECRET-LIST-AC07, AUDIT-SAFE-INSTALL-AC01, MORE-LOCKFILES-AC02 and MORE-LOCKFILES-AC03: the lockfile code still never opens the files those ACs name, but the value scan reads every listed file. Their tests leave the value scan out (scan budget 0). The amend lines for CLI-AUDIT, WAIVER-STORE and WAIVER-HUMAN came with the spec.
- Review F1 to F12 (major F2 quadratic private-key search, major F5 duplicate file reader) were all fixed, test-first where behavior changed. No waivers, no forced moves.
- After the first done, the spec sync and the final check led to two Constraints lines (AC text unchanged): the `--sarif` `report` object and the text line count check results, and the security skill drops a code finding at a `file:line` that `checks[]` already reports, so it is not listed or put in the SARIF report twice.

## Follow-ups

- The spec's `tests:` list is empty, and `map --fill` left the five test files out (the approval covers that list). The owner can add them with a new approval.
