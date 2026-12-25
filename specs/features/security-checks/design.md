# Design: Deterministic security checks in specone audit (SECURITY-CHECKS)

## Host plan

None.

## Approach

A new shared module `audit_checks.py` (no `register`, imports only `secrets`) holds the four checks; `audit.run` runs it once in a worker thread while the OSV lookup waits on the network, and uses its result only after the lookup succeeds, so an OSV error still exits 1 with no checks (Constraints). `audit.py` sorts the findings and adds `checks` to the payload, the text lines, the SARIF results and the waiver hooks. The module is separate because `audit.py` is already 3,000 lines and the checks share nothing with OSV.

- File list (AC01): one `git ls-files -z -t --cached --others --exclude-standard` through the shared `secrets.git` runner gives every listed file and whether it is tracked (tag other than `?`). Outside git: `secrets.walk_folder` (hidden and ignored folders skipped), `tracked` null. Only regular files (`secrets.is_regular_file`, `lstat`, never opened). `secrets.secret_match` with the active rules (`[secrets] files` and its `!` entries) splits secret-named files from the rest; the secret ones become `secret-file` findings and are never opened, read or hashed.
- Value scan (AC02, AC05): the secret-value patterns move into `secrets.SECRET_VALUE_KINDS` (`(kind, pattern)` pairs); `SECRET_VALUE_RE` is built from them, so masking is unchanged and there is one source. Running the joined regex over a 25 MB repository takes seconds (measured: 19 s here), because a leading `\b` or a leading character class turns off the regex engine's literal-prefix search. The scan therefore compiles each pattern without its leading `\b` (a leading class such as `[sr]` is searched from its literal rest and checked one character back), checks the word boundary by hand, and keeps the first non-overlapping match by position, as the joined regex would. Each file: size from `lstat` (over 1,000,000 bytes: skipped unread), then read once with the shared `secrets.read_bounded` and checked for a NUL in its first 8,192 bytes; not UTF-8: skipped. Bytes read are counted; past 50,000,000 the remaining files are counted into one `secret_scan_capped` warning. A finding holds the kind, file and line only; the matched text is dropped at once.
- Workflows (AC03): direct `.yml`/`.yaml` children of `.github/workflows/` (from the list in git, from the folder outside git), read once with `secrets.read_bounded` (text kept from the value scan when it read them). Line rules: full-line comments skipped; `uses:` values checked for a 40-hex SHA (local `./` and `docker://...@sha256:<64 hex>` allowed; trailing `#` comment dropped); a `pull_request_target` line before `jobs:` turns on the checkout rule (a `ref:` line inside a step whose `uses:` is `actions/checkout`, or a `run:` line or `run:` block line naming `github.event.pull_request.head.`, `github.head_ref`, `refs/pull/` or `gh pr checkout`); `${{ ... }}` expressions in `run:` values (one line, or `|`/`>` block lines indented past the `run:` key) are matched against the Glossary's untrusted fields. One finding per check ID.
- Ecosystems (AC04): base names from the non-secret list mapped to Maven or Gradle, Cargo, RubyGems, Composer, NuGet; one `ecosystem_unchecked` warning each, files sorted. Never opened.
- Report (AC05): `checks` items `{id, rule, severity, file, line, tracked, message, waiver}`, sorted by `LEVELS` index, file, line (null first) and rule. `mark_waived`'s rule applies by check ID (`waiver` masked as for advisories). Text: one line per finding after the advisories. SARIF: one stored finding per check (lens `checks`, slug the rule, so `ruleId` is `checks/<rule>`; severity through `FINDING_SEVERITY`); input waivers may name a check ID (`_waiver_target` gets check IDs in its map); `report` counts `checks` apart. `audit waive` and `owner waive` accept `CHECK_ID_RE` besides `ADVISORY_ID_RE`.
- MAL- (AC06): `advisory()` sets `severity` to `{"level": "critical", "source": "malicious", "vectors": ...}` when the ID or an alias starts with `MAL-`.
- Docs and skill (AC07): `docs/cli-json.md`, the schema, a new "Deterministic checks" subsection of `docs/security.md`, step 4 and step 9 of the security skill, `make skills`.

Older ACs amended (History lines, AC text unchanged): SECRET-LIST-AC07's "result without them" leaves out the `secret-file` findings that name them, and AUDIT-SAFE-INSTALL-AC01's and MORE-LOCKFILES-AC02/AC03's unread lockfiles are still never opened by the lockfile code but are read by the value scan like every listed file.

Review fixes: the scan reads with `secrets.read_bounded`; `audit` sorts the findings with its own `LEVELS`; no CWE is invented for check findings; an empty `run:` value (`defaults: run:`) is no script; the private-key search ends at the last complete END marker (no quadratic scan of headers with no end); `${{ ... }}` expressions are found with `str.find` in one pass; outside git a linked `.github` or `.github/workflows` folder is not followed; the waive skill names check IDs.

Rejected: a YAML parser (stdlib has none; text rules, Constraints); one joined regex (19 s on this repository); scanning before or after the OSV call (the scan time would add to the network time); a second `git ls-files` call for tracked files (`-t` gives both in one call).

Risks: false positives from the text workflow rules (waivable); a moved line changes the check ID (Constraints accept this).

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/src/specone/audit_checks.py | New: the four checks | SECURITY-CHECKS-AC01, SECURITY-CHECKS-AC02, SECURITY-CHECKS-AC03, SECURITY-CHECKS-AC04, SECURITY-CHECKS-AC05 |
| plugin/cli/src/specone/secrets.py | `SECRET_VALUE_KINDS`; `SECRET_VALUE_RE` built from it | SECURITY-CHECKS-AC02 |
| plugin/cli/src/specone/audit.py | payload `checks`, warnings, text, SARIF, waivers, `audit waive` check IDs, MAL- severity | SECURITY-CHECKS-AC05, SECURITY-CHECKS-AC06 |
| plugin/cli/src/specone/owner.py | `/specone:waive` takes a check ID | SECURITY-CHECKS-AC05 |
| plugin/cli/ARCHITECTURE.md | `audit_checks` in the module map and table | SECURITY-CHECKS-AC01 |
| docs/schemas/audit-1.schema.json | `checks`, `report.checks`, source `malicious` | SECURITY-CHECKS-AC06, SECURITY-CHECKS-AC07 |
| docs/cli-json.md | `checks`, check ID, rules, warnings, `audit waive` check ID | SECURITY-CHECKS-AC07 |
| docs/security.md | New "Deterministic checks" subsection | SECURITY-CHECKS-AC07 |
| plugin/skills/security/SKILL.md | steps 4 and 9 show open check findings | SECURITY-CHECKS-AC07 |
| plugin/cli/src/specone/templates/skills/specone-security/ | rendered by `make skills` | SECURITY-CHECKS-AC07 |
| specs/features/{cli-audit,waiver-store,waiver-human}/spec.md | History amend lines | SECURITY-CHECKS-AC05, SECURITY-CHECKS-AC06 |
| specs/features/secret-list/spec.md | History amend line: the audit lists secret files as `secret-file` findings and reads `.env.example` | SECURITY-CHECKS-AC01, SECURITY-CHECKS-AC02 |
| plugin/cli/tests/test_secret_list.py | SECRET-LIST-AC07 comparisons leave `secret-file` findings out; `.env.example` may be read | SECURITY-CHECKS-AC01, SECURITY-CHECKS-AC02 |
| specs/features/audit-safe-install/spec.md | History amend line: the value scan reads the unread lockfiles | SECURITY-CHECKS-AC02 |
| plugin/cli/tests/test_audit_safe_install.py | the never-opened check runs with no scan budget | SECURITY-CHECKS-AC02 |
| plugin/skills/waive/SKILL.md | names check IDs | SECURITY-CHECKS-AC05 |
| specs/features/more-lockfiles/spec.md | History amend line: the value scan reads the lockfiles the lockfile code never opens | SECURITY-CHECKS-AC02 |
| plugin/cli/tests/test_more_lockfiles.py | the never-opened checks run with no scan budget | SECURITY-CHECKS-AC02 |
| plugin/cli/tests/test_audit.py | `report.checks` in the CLI-AUDIT-AC02 report dict | SECURITY-CHECKS-AC05 |
| plugin/cli/tests/test_security_checks.py | New: AC tests | SECURITY-CHECKS-AC01, SECURITY-CHECKS-AC02, SECURITY-CHECKS-AC03, SECURITY-CHECKS-AC04, SECURITY-CHECKS-AC05, SECURITY-CHECKS-AC06, SECURITY-CHECKS-AC07 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib `re`, `os.lstat`, `stat` | python >=3.11 | already used in plugin/cli/src/specone/secrets.py:1225 |
| `git ls-files -t` | git (any supported) | `git ls-files -z -t --cached --others --exclude-standard` run in this repository: `H ` tracked, `? ` untracked |

## New dependencies

None.

## Tasks

### 1. Failing tests (plugin/cli/tests/test_security_checks.py)

- [x] 1.1 Write failing tests for secret-named files (covers: SECURITY-CHECKS-AC01; reuse: AuditTestCase (plugin/cli/tests/test_audit.py:120))
- [x] 1.2 Write failing tests for the value scan and hidden values (covers: SECURITY-CHECKS-AC02; reuse: FakeOsv (plugin/cli/tests/osv_records.py:110))
- [x] 1.3 Write failing tests for the workflow rules (covers: SECURITY-CHECKS-AC03; new pattern: text rules for workflow YAML, no YAML library in stdlib)
- [x] 1.4 Write failing tests for unchecked ecosystems (covers: SECURITY-CHECKS-AC04; reuse: AuditTestCase (plugin/cli/tests/test_audit.py:120))
- [x] 1.5 Write failing tests for shape, sort, waivers, text, SARIF and the cap (covers: SECURITY-CHECKS-AC05; reuse: store (plugin/cli/tests/test_waiver_store.py:52))
- [x] 1.6 Write failing tests for MAL- advisories (covers: SECURITY-CHECKS-AC06; reuse: FakeOsv (plugin/cli/tests/osv_records.py:110))
- [x] 1.7 Write failing tests for docs, schema and skill text (covers: SECURITY-CHECKS-AC07; reuse: portable_skill_text (plugin/cli/tests/flow_support.py:270))

### 2. Code

- [x] 2.1 `secrets.SECRET_VALUE_KINDS` and the checks module (covers: SECURITY-CHECKS-AC01, SECURITY-CHECKS-AC02, SECURITY-CHECKS-AC03, SECURITY-CHECKS-AC04; reuse: git (plugin/cli/src/specone/secrets.py:1094), walk_folder (plugin/cli/src/specone/secrets.py:1205), read_bounded (plugin/cli/src/specone/secrets.py:1317))
- [x] 2.2 Audit payload, text, SARIF, waivers and the cap warning (covers: SECURITY-CHECKS-AC05; reuse: mark_waived (plugin/cli/src/specone/audit.py:2033), report (plugin/cli/src/specone/audit.py:2255))
- [x] 2.3 `audit waive` and `owner waive` take a check ID (covers: SECURITY-CHECKS-AC05; reuse: waive_argv (plugin/cli/src/specone/owner.py:109))
- [x] 2.4 MAL- severity (covers: SECURITY-CHECKS-AC06; reuse: advisory (plugin/cli/src/specone/audit.py:1676))
- [x] 2.5 Schema, cli-json, security docs, skill, ARCHITECTURE.md, amend lines (covers: SECURITY-CHECKS-AC07; reuse: the WAIVER-HUMAN doc layout (docs/cli-json.md:79))
