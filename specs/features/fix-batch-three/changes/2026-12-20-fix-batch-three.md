# Change note: Fixes for the open findings of older specs (v0.29.0) (FIX-BATCH-THREE)

- Type: fix
- Date: 2026-12-20
- Spec: `specs/features/fix-batch-three/spec.md`
- Commit range: ba3fa86..HEAD

## What changed

- Findings close only when their code was really checked. An older finding stays open with `baseline unknown` when its path leaves the project, when a git lookup fails or times out, or when the path is a folder, a non-regular file, unreadable (also a permission error), a symlink loop or holds a NUL byte. A repository with no commit, no git program, or nothing at the path closes it as before.
- The AC hash reads fences the way the spec parser does (a fence closes only with its own marker; an unclosed fence runs to the end), and the H2 heading pattern is linear.
- Secret-copy detection hashes rename candidates one by one when the batch fails, so a copied secret is still found.
- A NUL byte in a git argument (such as the approval time) no longer ends in an internal error.
- Stack drift ignores dependencies named `package-manager` or `python`.
- `--role plan`, `test` and `implement` keep only the app's own `modules/` files; review and the plain output are unchanged.
- On Windows the launcher never starts a `specone.bat` or `specone.cmd`; it uses a `specone.exe` (in the same or a later PATH folder), then `python -m specone`.
- No-behavior cleanups: tests start the CLI through Python on every OS; one state path per spec in `validate`; shared `secrets.in_git_tree` and hash helpers; doc and spec wording for CI-FAST, PROOF-INPUTS, RELEASE-GUARD, CLI-WINDOWS and `docs/cli-json.md`.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| FIX-BATCH-THREE-AC01 | new | `plugin/cli/tests/test_fix_batch_three.py` |
| FIX-BATCH-THREE-AC02 | new | `plugin/cli/tests/test_fix_batch_three.py` |
| FIX-BATCH-THREE-AC03 | new | `plugin/cli/tests/test_fix_batch_three.py` |
| FIX-BATCH-THREE-AC04 | new | `plugin/cli/tests/test_fix_batch_three.py` |
| FIX-BATCH-THREE-AC05 | new | `plugin/cli/tests/test_fix_batch_three.py` |
| FIX-BATCH-THREE-AC06 | new | `plugin/cli/tests/test_fix_batch_three.py` |
| FIX-BATCH-THREE-AC07 | new | `plugin/cli/tests/test_fix_batch_three.py` |
| FIX-BATCH-THREE-AC08 | new | `plugin/cli/tests/test_fix_batch_three.py` |
| FIX-BATCH-THREE-AC09 | new | `plugin/cli/tests/test_fix_batch_three.py` |
| FIX-BATCH-THREE-AC10 | new | `plugin/cli/tests/test_fix_batch_three.py` |

## Decisions made during the work

- Owner (akmamun), 2026-12-20: fix every real open finding and release v0.29.0; STEP-KNOWLEDGE F1/F2 only for plan, test and implement; CLI-WINDOWS F4 by changing the tests; a repository with no commit closes as before; the owner closes the old findings with the script below.
- Review: 22 findings (2 major, 15 minor, 5 nit), all fixed in two rounds; no waivers and no forced moves.
- The AC10 tests that start the launcher run on Windows only; one test fakes Windows `shutil.which` and runs on every OS.

## Close-out script (owner)

Run after the merge. It accepts the 55 findings this batch and earlier work fixed and waives the 6 triaged as not defects.

```sh
S=specone  # or the full CLI path
$S findings accept FINDINGS-CLOSE F30 F31 F32 F33 F34 F35 F36 --by akmamun --json
$S findings accept HARDENING F6 F19 F21 F22 --by akmamun --json
$S findings accept PROOF-INPUTS F30 F32 --by akmamun --json
$S findings accept CI-FAST F1 F2 --by akmamun --json
$S findings accept RELEASE-GUARD F1 --by akmamun --json
$S findings accept CLI-KNOWLEDGE F2 --by akmamun --json
$S findings accept DEPENDABOT-PIP F1 --by akmamun --json
$S findings accept FULL-DIFF F5 --by akmamun --json
$S findings accept HUMAN-ONLY F30 --by akmamun --json
$S findings accept STACK-DRIFT F5 F6 F7 F13 F14 F15 F16 F17 F18 --by akmamun --json
$S findings accept STEP-KNOWLEDGE F1 F2 F3 F4 --by akmamun --json
$S findings accept CODEX-SIMPLE F1 --by akmamun --json
$S findings accept LEGACY-SPECS F7 --by akmamun --json
$S findings accept REQ-WORDING F3 F6 --by akmamun --json
$S findings accept INIT-NUDGE F9 F10 --by akmamun --json
$S findings accept CLI-WINDOWS F1 F2 F3 F4 F5 F6 F7 --by akmamun --json
$S findings accept CLI-WORKFLOW F1 F2 F3 F4 --by akmamun --json
$S findings accept FIX-BATCH-TWO F1 --by akmamun --json
$S findings accept NO-BEHAVIOR-CHANGE F18 F19 F21 F25 --by akmamun --json
$S findings waive PROOF-INPUTS F29 --by akmamun --reason "not a defect (FIX-BATCH-THREE triage)" --json
$S findings waive PROOF-INPUTS F31 --by akmamun --reason "not a defect (FIX-BATCH-THREE triage)" --json
$S findings waive RELEASE-GUARD F2 --by akmamun --reason "not a defect (FIX-BATCH-THREE triage)" --json
$S findings waive REVIEW-BASE F1 --by akmamun --reason "not a defect; non-goal of FIX-BATCH-THREE" --json
$S findings waive NO-BEHAVIOR-CHANGE F23 --by akmamun --reason "not a defect (FIX-BATCH-THREE triage)" --json
$S findings waive NO-BEHAVIOR-CHANGE F24 --by akmamun --reason "not a defect (FIX-BATCH-THREE triage)" --json
```
