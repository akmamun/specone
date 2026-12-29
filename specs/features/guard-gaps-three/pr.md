feat(GUARD-GAPS-THREE): Close the code-name regex, git pathspec, HTTP body file and service account key gaps

## What changed

The PreToolUse guard has four gaps closed. A Bash code search such as `grep -rn 'process.env\.' src` is allowed again, under every fail-closed condition of GUARD-SHELL-AC06 (PowerShell is unchanged). A rollback from a revision whose path uses git pathspec magic (`':/'`, `':(top)specs'`), or with `--icase-pathspecs` or `GIT_ICASE_PATHSPECS` set, is refused with the proof-file reason. A pull request approval that curl or wget sends from a body file inside the project (`curl -d @review.json`, `wget --post-file`) is refused; the guard reads at most 1 MB per hook call, and a call over 64,000 characters with a body file is refused unread. `service-account*.json` and `*-service-account*.json` are secret files (55 patterns, 108 init deny rules), in every copy of the list. `docs/security.md` no longer lists these gaps. To keep the route skills under the SKILL-TRIM-AC01 limit, some review and done skill text moved to their part files (owner choice, 2026-12-28).

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| GUARD-GAPS-THREE-AC01 | A code name with an escaped dot is not a secret file | plugin/cli/tests/test_guard_gaps_three.py |
| GUARD-GAPS-THREE-AC02 | A rollback path with pathspec magic is refused | plugin/cli/tests/test_guard_gaps_three.py |
| GUARD-GAPS-THREE-AC03 | The docs no longer list pathspec magic as a gap | plugin/cli/tests/test_guard_gaps_three.py |
| GUARD-GAPS-THREE-AC04 | An approval body read from a file is checked | plugin/cli/tests/test_docs_plain.py, plugin/cli/tests/test_guard_gaps_three.py |
| GUARD-GAPS-THREE-AC05 | Service account key files are secret files | plugin/cli/tests/test_guard_gaps_three.py, plugin/cli/tests/test_secret_mask.py, plugin/cli/tests/test_security_harden_secrets.py |

## Red and green

| Phase | Command | Exit | Time (UTC) |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=GUARD-GAPS-THREE` | 2 | 2026-12-28T13:53:26Z (1.8 s) |
| green | `make -C ../.. test-spec SPEC=GUARD-GAPS-THREE` | 0 | 2026-12-28T15:03:48Z (2.1 s) |
| red (spec sync fix) | `make -C ../.. test-spec SPEC=GUARD-GAPS-THREE` | 2 | 2026-12-28T16:16:10Z (1.9 s) |
| green (spec sync fix) | `make -C ../.. test-spec SPEC=GUARD-GAPS-THREE` | 0 | 2026-12-28T16:17:11Z (1.9 s) |
| verify | `make -C ../.. check` | 0 | 2026-12-28T16:18:06Z (540 s) |

## Review

Review: 12 findings; by severity: blocker 0, major 5, minor 5, nit 2; by lens: security 5, spec-compliance 5, task 2; open 2, fixed 10, waived 0.

Open (minor): F7, an earlier `export GIT_ICASE_PATHSPECS=1` in the same call is not seen; F10, AC04's text does not describe the long-call refusal.

## Waivers

Waivers: none

## Change note

[changes/2026-12-28-guard-gaps-three.md](changes/2026-12-28-guard-gaps-three.md)
