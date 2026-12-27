# Change note: Close the guard's shell gaps, widen the secret list and make the security check stronger (SECURITY-HARDEN)

- Type: feature
- Date: 2026-12-25
- Spec: `specs/features/security-harden/spec.md`
- Commit range: 3eee5184..HEAD
- Review: 19 findings; by severity: blocker 0, major 11, minor 7, nit 1; by lens: security 13, spec-compliance 3, task 3; open 0, fixed 19, waived 0.

## What changed

- The guard hook now checks the Monitor and PowerShell tools as well as
  Bash. A PowerShell command that writes a proof file (`state.json`,
  `review.sarif`) or changes `.specone/config.toml` is refused with the
  same reason as the same Bash command. That covers cmdlets and aliases in
  any letter case, `-Destination` and its short forms, `-Flag:value`,
  parameter prefixes and aliases, folder changes, and Windows `\` paths.
- The secret list adds 11 patterns (45 in all): more SSH and signing keys
  (`id_ecdsa*`, `id_dsa*`, `*.ppk`, `*.p8`), `_netrc`, `.envrc`,
  `.vault-token`, the GitHub CLI token file, and the `.gnupg/` and
  `.azure/` folders. Every printed copy (skills, agents, install docs, init
  deny rules, the review Action) has the same list.
- `docs/security.md` and `SECURITY.md` now say plainly what the guard and
  the sandbox do not stop: the person who reviews the pull request is the
  real control. They also show how to check a release with
  `gh attestation verify`.
- Each release now uploads `specone-dist-<tag>.tar.gz` with a
  build-provenance attestation (`actions/attest-build-provenance`, pinned
  by full commit SHA, with permissions on the publish job only).
- Dependabot also watches the review Action's Python build tools.
- The security check leads with the single top fix and its next step, and
  the security reviewer checks more (CI workflows, containers, tokens).
- A second seeded app (`SET=more`) measures the new checks against a
  ground truth, with decoys.

Measured:
- Guard speed: the median per call is 122.35 µs at both the base and HEAD
  (six runs each, 25 payloads x 400), so about 0% change; the budget is 5%.
- Route skill size: 53,322 bytes for the five route `SKILL.md` files, under
  the 53,531-byte limit (SKILL-TRIM-AC01), after moving the done skill's
  PR-text list to `change-note-rules.md`.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| SECURITY-HARDEN-AC01 | new | `plugin/cli/tests/test_guard.py`, `plugin/cli/tests/test_security_harden_guard.py` |
| SECURITY-HARDEN-AC02 | new | `plugin/cli/tests/test_security_harden_guard.py` |
| SECURITY-HARDEN-AC03 | new | `plugin/cli/tests/test_init.py`, `plugin/cli/tests/test_secret_list.py`, `plugin/cli/tests/test_secret_list_more.py`, `plugin/cli/tests/test_security_harden_secrets.py` |
| SECURITY-HARDEN-AC04 | new | `plugin/cli/tests/test_secret_list.py`, `plugin/cli/tests/test_security_harden_secrets.py`, `plugin/cli/tests/test_waive_one.py` |
| SECURITY-HARDEN-AC05 | new | `plugin/cli/tests/test_security_harden_text.py` |
| SECURITY-HARDEN-AC06 | new | `plugin/cli/tests/test_security_harden_text.py` |
| SECURITY-HARDEN-AC07 | new | `plugin/cli/tests/test_security_clarity.py`, `plugin/cli/tests/test_security_harden_text.py` |
| SECURITY-HARDEN-AC08 | new | `plugin/cli/tests/test_security_harden_bench.py` |
| SECURITY-HARDEN-AC09 | new | `plugin/cli/tests/test_security_harden_text.py` |

## Decisions made during the work

- Waivers: none. Every review finding was fixed.
- Dependency: `actions/attest-build-provenance` pinned at
  `4d101475d8b20a2381f78447822ac1eab6504dd8` (v4.2.2), approved by akmamun
  on 2026-12-25.
- Spec sync (owner answers, 2026-12-25): the PowerShell guard keeps the
  config-move refusal and the `-Dest` forms, plus all the extra PowerShell
  checks that refuse more than AC02 spells out. Both are History lines; no
  AC changed.
- Review round limit: after three end-review fix rounds, akmamun moved the
  spec back to implementing for one more round (F19, `-StackName`). That
  round's red run was recorded with the one-line fix undone in the working
  tree (marked dirty), because the committed red run came before the
  owner's move.
- Amended by SECURITY-HARDEN (History lines on those specs, no AC text
  changed): SECRET-GUARD-AC05 (by AC01); SECRET-LIST-AC01, AC04, AC05,
  AC07 and AC09; SECRET-LIST-MORE-AC01; CLI-PROJECT-AC03 (by AC03/AC04);
  SECURITY-CLARITY-AC01 (by AC07).
- The work stayed on branch `build/v033-sec`, not `feat/security-harden`.

## Follow-ups

- Owner: run the paid bench on the new seeded app with
  `make security-bench SET=more` and record the score.
- Owner: CodeQL may flag the planted bugs in
  `evals/seeds/security-bench-more/`; they are there on purpose (the seed
  app is a test fixture).
