# Change note: Flag major-version security upgrades (AUDIT-MAJOR)

- Type: feature
- Date: 2026-12-19
- Spec: `specs/features/audit-major/spec.md`
- Commit range: 24394cbc489ca107c0b7964c1486809572afdd04..HEAD

## What changed

AUDIT-MAJOR-AC01: `specone audit --json` sets `upgrade_major` on every advisory and every `packages[]` row: `true` when the first version number changes, or when both versions start with `0` and the second number changes; `false` otherwise; `null` when there is no `upgrade_to` or the versions cannot be compared. A row works it out from its own `version` and `upgrade_to`. The text output adds `(major)` to such upgrade lines. `docs/schemas/audit-1.schema.json` requires the field (boolean or null), the schema name stays `specone.audit/1`, and `docs/cli-json.md` describes it. SARIF is unchanged.

AUDIT-MAJOR-AC02: `/specone:security` (and its portable copy) asks about an upgrade with `upgrade_major: true` in its own message, after the other upgrade questions, never batched, with no suggested answer. The question says it is a major-version upgrade that may break the project, asks the owner to check the release notes or changelog first, and still names the advisory and the 14-day release-age exception. The skill reads the flag from the CLI and never works it out itself; the upgrade stays in the "Which should I fix?" suggested set.

AUDIT-MAJOR-AC03: new `docs/security.md`, linked from `docs/README.md`: what the audit checks (direct dependencies for Python and npm, every `go.mod` `require` line for Go, against OSV), what `upgrade_major` means, and a GitHub Actions recipe that installs specone from a release tag, runs `specone audit --sarif <path> --input -` with `[]` on stdin on every pull request and uploads the SARIF report. It says the job does not fail on advisories (exit 0) and fails when OSV cannot be reached (exit 1).

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| AUDIT-MAJOR-AC01 | new | `plugin/cli/tests/test_audit.py` |
| AUDIT-MAJOR-AC02 | new | `plugin/cli/tests/test_skill_secure.py`, `plugin/cli/tests/test_skill_contract.py` |
| AUDIT-MAJOR-AC03 | new | `plugin/cli/tests/test_audit.py` |

## Decisions made during the work

- Owner: scope is items 1 and 3 of the security package-updates proposal; transitive dependencies (item 2) are a later proposal. A `0.x` minor bump counts as major. The CI recipe lives in a new `docs/security.md`.
- Owner: a major upgrade stays in the suggested set but its own question has no suggested answer; the recipe is documentation only and never fails a pull request on advisories.
- Spec review: 11 findings fixed before approval (the recipe needed `--input -`; Go checks `// indirect` modules; testable AC02 wording; schema and row rules).
- Review: F1, F2 (major, duplicated test helpers: `_affected` and `copies(name)` are reused), F3 (a vacuous AC03 assertion), F4 (the major question kept the advisory and release-age sentence), F5 (`persist-credentials: false`), F6 (SHA-pinning note), F7 (fork pull requests skip the upload; never `pull_request_target`): all fixed.
- Owner (re-review and spec sync): the recipe hardening (no git token kept, fork skip, actions pinned to a commit SHA, install-SHA note, `pull_request_target` warning) is written into the Constraints.
- The `github/codeql-action/upload-sarif` pin `536ab0cf61cdc964bbc218ac93b5274e7c297b2c` (v4.39.7) was looked up read-only with `gh api` and confirmed as a real commit.
- No waivers, no forced moves.

## Follow-ups

- Pull requests opened by Dependabot get a read-only token, so the recipe's upload step would fail there (security re-review note; availability, not a risk).
- The test files are not in the spec's `tests:` list (an approved spec's `tests:` changes only with a new approval); their tests cite the ACs, so trace covers them.
