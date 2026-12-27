feat(SECRET-MASK): More secret values are masked and more secret files are known

## What changed

- Stored and sent text masks more secret values with `***`: quoted keys
  and XML elements with secret names, `Authorization` Bearer/Basic headers
  (also quoted or `authorization=`), URL passwords, a private key with no
  end line, and the values of secret-named environment variables. The CLI
  and the review Action give the same result.
- `specone testrun` masks the whole output before it keeps the last 4,000
  characters.
- The built-in secret file list has 8 more patterns (53 in total, 104 deny
  rules), among them `*.env` and tool token files such as
  `.codex/auth.json`.
- `specone init` refuses a linked or non-folder `.specone` (or its
  folders) and skips planned files that lead out of the project
  (`init_path_outside`).

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| SECRET-MASK-AC01 | More secret value forms are masked | `plugin/cli/tests/test_secret_mask.py`, `review/tests/test_review_secrets.py` |
| SECRET-MASK-AC02 | A test run masks all output before cutting the tail | `plugin/cli/tests/test_secret_mask.py` |
| SECRET-MASK-AC03 | The built-in list knows more secret files | `plugin/cli/tests/test_secret_mask.py`, `plugin/cli/tests/test_security_harden_secrets.py`, `plugin/cli/tests/test_guard_windows.py` |
| SECRET-MASK-AC04 | init refuses a linked `.specone` folder | `plugin/cli/tests/test_secret_mask.py` |

## Red and green

- Red: `red`, `make -C ../.. test-spec SPEC=SECRET-MASK`, exit 2, 95.6 s (2026-12-27T14:14:57Z)
- Green: `green`, `make -C ../.. test-spec SPEC=SECRET-MASK`, exit 0, 3.9 s (2026-12-27T15:46:34Z)
- Verify: `make -C ../.. check`, exit 0, 603.2 s, clean checkout of 0d5b90f7; re-review at HEAD after the merges

## Review

9 findings; by severity: blocker 0, major 0, minor 7, nit 2; by lens: security 4, spec-compliance 3, task 2; open 3, fixed 6, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-27-secret-mask.md](changes/2026-12-27-secret-mask.md)
