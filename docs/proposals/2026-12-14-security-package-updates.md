# Proposal: safer package updates in `/specone:security`

- Date: 2026-12-14
- Status: shipped in v0.28.0 (major-version flag and the CI recipe in
  `docs/security.md`: AUDIT-MAJOR, #121; transitive dependencies:
  AUDIT-TRANSITIVE, #127, #131)

## Today

`specone audit` checks every dependency against OSV and gives, per advisory,
`upgrade_to`: the lowest fixed version above the installed one
(`plugin/cli/src/specone/audit.py:296`). `/specone:security` asks which
advisories to fix, proposes `upgrade_to`, and after the owner's yes runs the
project's own manager (`npm install`, `pnpm add`, `go get` then
`go mod tidy`, ...) on a branch with a regression test and a SARIF report. A
14-day release-age rule skips brand-new versions unless the owner accepts the
exception. This matches the standard approach (Dependabot security updates,
Renovate with `minimumReleaseAge`, `npm audit fix`, `pip-audit --fix`).

## Gaps against the standard

1. **Major-version jumps.** When the lowest fixed version is a new major, it
   is proposed like a patch. Standard tools flag it as breaking.
   Proposal: `specone audit` marks `upgrade_to` as `major: true`; the skill
   asks it separately, with a "check the breaking changes" note.
2. **Transitive dependencies.** A vulnerable package pulled in by another
   package is proposed as a direct install. Standard tools upgrade the
   direct parent first, or pin it with the manager's override
   (`overrides`, `resolutions`, `replace`).
   Proposal: the audit names the direct dependency that pulls it in; the
   skill offers the parent upgrade first, the override second.
3. **Ongoing checks.** The audit runs only on request.
   Proposal: document a CI recipe that runs `specone audit --sarif` on each
   pull request and uploads the SARIF; no new code.

## Not proposed

Routine (non-security) version updates: leave them to Dependabot or
Renovate, which do this well; specone should not reimplement them.
