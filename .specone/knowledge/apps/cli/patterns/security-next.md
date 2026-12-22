## SECURITY-NEXT: specone audit`'s `next` text

`specone audit`'s `next` text (last text line and `--json` `next`) comes from `next_step`: it names the security and fix skills with `skill_ref`, as `specone next` does, and uses the most severe advisory that has a fixed version (`fix_text`). With advisories but none fixed it gives `<security> reviews them; no fixed version yet`. With no advisory it is null (SECURITY-NEXT-AC02).

- Paths: `plugin/cli/src/specone/audit.py`
<!-- source: plugin/cli/src/specone/audit.py:1561, updated: 2026-12-22 -->

## SECURITY-NEXT: The `audit --issue` "How to fix" section uses fixed skill names

The `audit --issue` "How to fix" section uses fixed skill names (`/specone:security`, or the skill `specone-security` in other tools) and not `skill_ref`, because the issue is read on GitHub and not in a local tool. It lists one fix command for each advisory row that has a fixed version (SECURITY-NEXT-AC03).

- Paths: `plugin/cli/src/specone/audit.py`
<!-- source: plugin/cli/src/specone/audit.py:1627, updated: 2026-12-22 -->
