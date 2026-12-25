feat(SECURITY-HARDEN): close the guard's shell gaps, widen the secret list and make the security check stronger

## What changed

- The guard hook now checks the Monitor and PowerShell tools as well as
  Bash. A PowerShell command that writes a proof file or changes
  `.specone/config.toml` is refused with the same reason as the same Bash
  command (cmdlets and aliases in any case, `-Destination` forms,
  `-Flag:value`, parameter prefixes and aliases, folder changes, `\`
  paths).
- The secret list adds 11 patterns (45 in all), and every printed copy has
  the same list.
- `docs/security.md` and `SECURITY.md` say what the guard and the sandbox
  do not stop and show how to check a release with `gh attestation verify`.
- Each release uploads `specone-dist-<tag>.tar.gz` with a build-provenance
  attestation (`actions/attest-build-provenance`, pinned by SHA, with
  permissions on the publish job only).
- Dependabot also watches the review Action's build tools.
- The security check leads with the top fix, and the security reviewer
  checks more.
- A second seeded app (`SET=more`) measures the new checks.
- Measured: guard speed has about 0% change (median 122.35 µs per call at
  both base and HEAD); the five route skills total 53,322 bytes, under the
  53,531-byte limit.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| SECURITY-HARDEN-AC01 | The guard checks Monitor and PowerShell commands | `plugin/cli/tests/test_guard.py`, `plugin/cli/tests/test_security_harden_guard.py` |
| SECURITY-HARDEN-AC02 | PowerShell writes to proof files are refused | `plugin/cli/tests/test_security_harden_guard.py` |
| SECURITY-HARDEN-AC03 | The secret list adds 11 key and token patterns | `plugin/cli/tests/test_init.py`, `plugin/cli/tests/test_secret_list.py`, `plugin/cli/tests/test_secret_list_more.py`, `plugin/cli/tests/test_security_harden_secrets.py` |
| SECURITY-HARDEN-AC04 | Every printed copy of the list stays in sync | `plugin/cli/tests/test_secret_list.py`, `plugin/cli/tests/test_security_harden_secrets.py`, `plugin/cli/tests/test_waive_one.py` |
| SECURITY-HARDEN-AC05 | The docs say what the guard and the sandbox do not stop | `plugin/cli/tests/test_security_harden_text.py` |
| SECURITY-HARDEN-AC06 | Dependabot watches the review build tools | `plugin/cli/tests/test_security_harden_text.py` |
| SECURITY-HARDEN-AC07 | The security check leads with the top fix and checks more | `plugin/cli/tests/test_security_clarity.py`, `plugin/cli/tests/test_security_harden_text.py` |
| SECURITY-HARDEN-AC08 | A second seeded app measures the new checks | `plugin/cli/tests/test_security_harden_bench.py` |
| SECURITY-HARDEN-AC09 | Each release has a build-provenance attestation | `plugin/cli/tests/test_security_harden_text.py` |

## Red and green

Command: `make -C ../.. test-spec SPEC=SECURITY-HARDEN`

| Phase | Commit | Exit | Time (UTC) |
|---|---|---|---|
| red | a5414a4f | 2 | 2026-12-24 20:01 |
| green | e891e548 | 0 | 2026-12-24 22:11 |
| red | 3b292739 (fix undone, dirty) | 2 | 2026-12-25 04:56 |
| green | 15ece5f3 | 0 | 2026-12-25 04:57 |

The review-fix rounds in between each have their own red and green runs
(`specone state get SECURITY-HARDEN --json`).

## Review

19 findings; by severity: blocker 0, major 11, minor 7, nit 1; by lens: security 13, spec-compliance 3, task 3; open 0, fixed 19, waived 0.

## Waivers

Waivers: none.

## Change note

[changes/2026-12-25-security-harden.md](changes/2026-12-25-security-harden.md)
