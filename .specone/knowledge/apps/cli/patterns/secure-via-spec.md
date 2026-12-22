## SECURE-VIA-SPEC: /specone

`/specone:security` hands each picked code finding that a local test can reproduce (or that changes behavior) to the `specone:fix` flow on its own spec branch, one AC per finding; only untested direct fixes and dependency upgrades stay uncommitted on `fix/secure-<YYYYMMDD>`, and the report's `fix` text names the proof (`Fixed by <SPEC-ID>-ACnn`) (SECURE-VIA-SPEC).

- Paths: `plugin/skills/security/SKILL.md`
<!-- source: plugin/skills/security/SKILL.md:181, updated: 2026-12-22 -->
