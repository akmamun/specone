# Change note: More secret values are masked and more secret files are known (SECRET-MASK)

- Type: feature
- Date: 2026-12-27
- Spec: `specs/features/secret-mask/spec.md`
- Commit range: a156a05a..HEAD
- Review: 9 findings; by severity: blocker 0, major 0, minor 7, nit 2; by lens: security 4, spec-compliance 3, task 2; open 3, fixed 6, waived 0.

## What changed

- Text that specone stores (`state.json`, `review.sarif`) or that the review
  Action sends to the model now masks more secret values with `***`: quoted
  JSON/YAML keys with secret names, XML elements, `Authorization: Bearer`/`Basic`
  headers (also quoted or written with `=`), passwords in URLs, a private key
  with no end line, and the values of secret-named environment variables.
- A test run masks the whole output before it keeps the last 4,000
  characters, so a key that starts before the cut is never stored.
- The built-in secret file list has 8 more patterns (53 in total, 104 deny
  rules): `*.env`, `.dev.vars`, `local.settings.json`,
  `application_default_credentials.json`, `.credentials.json`,
  `.codex/auth.json`, `composer/auth.json` and `.composer/auth.json`. A
  harmless `*.env` file can be allowed with `!<path>` in `[secrets] files`.
- `specone init` refuses to run when `.specone` or one of its folders is a
  link or not a folder, and skips any planned file that leads out of the
  project, with an `init_path_outside` warning.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| SECRET-MASK-AC01 | new | `plugin/cli/tests/test_secret_mask.py`, `review/tests/test_review_secrets.py` |
| SECRET-MASK-AC02 | new | `plugin/cli/tests/test_secret_mask.py` |
| SECRET-MASK-AC03 | new | `plugin/cli/tests/test_secret_mask.py`, `plugin/cli/tests/test_security_harden_secrets.py`, `plugin/cli/tests/test_guard_windows.py` |
| SECRET-MASK-AC04 | new | `plugin/cli/tests/test_secret_mask.py` |

## Decisions made during the work

- Independent re-verification (2026-12-27) dropped `--password`/`-p`/`*pass`
  name masking and the names `.htpasswd`, `service-account*.json`,
  `secrets.yml|yaml|json` and `kubeconfig` as too broad; recorded in the
  spec History.
- Spec sync (owner answer 2026-12-27, "change the spec"): AC01 names the
  quoted and `authorization=` header forms, the counts read 53 patterns and
  104 deny rules, and GUARD-WINDOWS-AC01 joins the amend list; code
  unchanged. Re-approved by the owner.
- Amended approved ACs (History lines, no AC text change): CLI-FINDINGS-AC04,
  CLI-WORKFLOW-AC04, SECURITY-HARDEN-AC03/AC04, SECRET-LIST-AC01/AC07/AC09,
  SECRET-LIST-MORE-AC01, CLI-PROJECT-AC03 and GUARD-WINDOWS-AC01.
- No waivers and no forced moves.

## Follow-ups

- Open review findings for the owner: F3 (minor: in the review Action, a
  lone private-key BEGIN line masks the rest of the hunk; AC01 requires
  this, so changing it needs an AC change), F6 (nit: init writes through a
  link that stays inside the project), F9 (minor: the review Action's
  masker runs its passes from a table while the CLI copy runs them inline;
  same output, checked by the equality test).
