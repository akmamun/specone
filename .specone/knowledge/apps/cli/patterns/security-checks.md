# Patterns (cli): SECURITY-CHECKS

## How we add a deterministic audit check

<!-- source: plugin/cli/src/specone/audit_checks.py:511, updated: 2026-12-26 -->
- Use: `plugin/cli/src/specone/audit_checks.py:511` (`run_checks`: one `list_project` listing, secret names never opened, one bounded read per file shared by the value scan and the workflow rules, findings unique by check ID)
- Helper: `finding()` builds each item; `audit.run` (`plugin/cli/src/specone/audit.py:2948`) runs it in a worker thread during the OSV lookup, sorts with `LEVELS`, and `check_finding` / `mark_checks_waived` give SARIF and waivers. Check IDs match `CHECK_ID_RE`
- Paths: `plugin/cli/src/specone/audit_checks.py`, `plugin/cli/src/specone/audit.py`

## How we search for secret values fast

<!-- source: plugin/cli/src/specone/audit_checks.py:206, updated: 2026-12-26 -->
- Use: `plugin/cli/src/specone/audit_checks.py:206` (`find_values`: each `secrets.SECRET_VALUE_KINDS` pattern searched on its own, leading `\b` and class checked by hand, leftmost non-overlapping, as the joined `SECRET_VALUE_RE` would)
- Helper: add a new secret format to `SECRET_VALUE_KINDS` (`plugin/cli/src/specone/secrets.py:160`) only; masking and the scan both read it. Never run the joined regex over whole files (19 s on this repo)
- Paths: `plugin/cli/src/specone/audit_checks.py`, `plugin/cli/src/specone/secrets.py`

## How tests keep "never opened" checks next to the value scan

<!-- source: plugin/cli/tests/test_audit_safe_install.py:182, updated: 2026-12-26 -->
- Use: `plugin/cli/tests/test_audit_safe_install.py:182` (`SCAN_CAP` patched to 0 inside `open_spy`)
- Helper: the value scan reads every listed file; a test that proves the lockfile code never opens a file leaves the scan out this way
- Paths: `plugin/cli/tests/test_audit_safe_install.py`, `plugin/cli/tests/test_more_lockfiles.py`
