feat(RUN-HASH): Match recorded runs by the raw command's hash

## What changed

Every `specone testrun` now records `command_sha256`, the SHA-256 of the exact command that ran (only surrounding spaces, tabs and newlines removed). `command` stays masked. Every guard that decides whether a run is real proof (red-to-green, the `--no-behavior-change` green check, the done guard, the `check` rule and the `testrun` note) compares hashes, not masked text. So a forged command that masks to the same text as the configured one (for example `TOKEN=x;true;# pytest` against `TOKEN=abcdefgh123 pytest`) no longer counts. A refusal may add the best-effort hint "a run with the same masked text used a different command". Runs recorded by an older CLI (no hash) keep matching by masked text, and a malformed hash never matches. The six schemas that carry a run record gain the optional `command_sha256` string, and `docs/cli-json.md` lists it. The `cli` app gets a configured `test` command (`make -C ../.. test`).

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| RUN-HASH-AC01 | Runs record the raw command's hash | plugin/cli/tests/test_run_hash.py |
| RUN-HASH-AC02 | Every comparison uses the hash | plugin/cli/tests/test_run_hash.py |
| RUN-HASH-AC03 | Runs recorded before this change | plugin/cli/tests/test_run_hash.py |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red (first) | `make -C ../.. test-spec SPEC=RUN-HASH` | 2 | 2026-12-12T08:43:32Z |
| green (last) | `make -C ../.. test` | 0 | 2026-12-12T10:25:42Z |

Verify: `make -C ../.. check` passed (exit 0).

## Review

- By severity: 0 blocker, 3 major, 11 minor, 9 nit.
- By lens: task 6, security 3, spec-compliance 14.
- 17 fixed, 6 open (nits, plus one minor covered by a test whose code line did not change), 0 waived.

## Waivers

Waivers: none

## Change note

[changes/2026-12-12-run-hash.md](changes/2026-12-12-run-hash.md)
