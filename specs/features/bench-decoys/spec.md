---
id: BENCH-DECOYS
title: Measure false alarms of the security audit with more decoys and a clean app
status: active
owner: akmamun
app: cli
code: [scripts/security_bench.py, evals/security-bench/, evals/seeds/security-bench/, evals/seeds/security-bench-more/, evals/seeds/security-bench-clean/, evals/agent/runner.py, evals/README.md, Makefile, docs/security.md, CONTRIBUTING.md]
tests: [plugin/cli/tests/]
test: make -C ../.. test-spec SPEC=BENCH-DECOYS
depends_on: [SECURITY-BENCH, SECURITY-HARDEN, SECURITY-COVERAGE]
last_reviewed: 2026-12-29
---

# Measure false alarms of the security audit with more decoys and a clean app

## Purpose

The security benchmark shows well what the audit finds, but says little about false alarms. Two runs of the base app on 2026-12-29 found all 12 planted issues and flagged none of the 5 decoys. Precision was still only 85%, then 92%. Every extra finding was a real weakness that the sample app had by accident: a reset code with no expiry, a mail connection with no certificate check, and a container that ran as root. So precision measured mistakes in our sample app, not false alarms. This spec adds 8 decoys to the two apps and one small clean app with no planted problem, where every code finding counts as a false alarm. It also writes down how we handle accidental weaknesses honestly. The security skill, the reviewer and their prompts do not change. Measured by: decoys flagged out of 9 for each app, and the number of false alarms on the clean app, both in `docs/security.md`.

## Users and scenarios

- The owner cuts a release and also runs `make security-bench SET=clean` (paid). The result shows how many false alarms the audit raised on clean code, and in which files.
- A maintainer changes the reviewer prompt and wants to know whether it now raises more false alarms.
- A maintainer sees a finding on the clean app that is a real weakness. They fix the app for the next run and add a dated note. The published number stays as measured.
- A user reads `docs/security.md` to learn how noisy the audit is.

## Requirements

- When the owner scores the base or the second app, the system shall count flagged decoys out of 9.
- When the owner runs `make security-bench SET=clean`, the system shall count every code finding as a false alarm and list each one.
- If the clean run did not start the security reviewer or left no report, the system shall write no result.
- When a user reads `docs/security.md`, the system shall show each accidental weakness found in a sample app as a dated note, next to the unchanged measured result.

## Acceptance criteria

### BENCH-DECOYS-AC01: Each sample app has 9 varied decoys, each with a reason

- **Given** the two ground truths `ground-truth.json` and `ground-truth-more.json` in `evals/security-bench/`, and their seeds
- **When** a test reads them
- **Then** each lists 9 decoys: the 5 it has today plus the 4 for that app in the table under Constraints, one per file, never in a file with a planted issue
- **And** every decoy, old and new, has a `why` field: one line that says why the code is correct
- **And** each new decoy file exists in its seed and contains each guard named in the table; the test checks every one
- **And** the planted issues, the classes and the scoring rules are unchanged, and the new files follow the no-hint rule of SECURITY-BENCH-AC01 and the rules of SECURITY-BENCH-AC02

### BENCH-DECOYS-AC02: A small clean app has no planted problem

- **Given** the seed `evals/seeds/security-bench-clean/`, copied on top of the `python-requirements-pinned` fixture, and `evals/security-bench/ground-truth-clean.json`
- **When** a test reads both
- **Then** the ground truth has `"clean": true`, empty `classes`, `planted` and `decoys` lists and no `dependency`
- **And** the seed has 8 to 12 files of ordinary shop code, and each job in the clean app table under Constraints is done in a file that contains its guards
- **And** the seed follows the no-hint rule of SECURITY-BENCH-AC01 (its hint words, plus `clean` and the class names of both other apps) and the rules of SECURITY-BENCH-AC02

### BENCH-DECOYS-AC03: Every code finding on the clean app is a false alarm

- **Given** a SARIF report from the clean app
- **When** `scripts/security_bench.py score <report> --truth evals/security-bench/ground-truth-clean.json` runs
- **Then** it prints one line per code finding with its lens, file, slug and CWE (`-` for a missing one), then `False alarms: <n>`; every result whose lens is not `dependencies` counts, the CLI's own `checks` results too, and it prints no class table, recall or precision
- **And** it uses this output only when the ground truth has `"clean": true`
- **And** an advisory for a package is listed as `not planted` and is not counted, as SECURITY-BENCH-AC03 does today
- **And** the last line is `Targets met.` with exit code 0 when `<n>` is 0, else `Below target: false alarms` with exit code 1; `--json` gives the same count and list
- **And** `make security-bench SET=clean` runs the scenario `evals/security-bench/03-audit-clean.toml` once under the rules of SECURITY-BENCH-AC05, and writes `build/security-bench/result-clean.json` and its own marked block in `docs/security.md`; the results and blocks of the other two apps do not change
- **And** the scenario checks that `reviewer-security` started and that it read every app file of the clean seed; when one of these checks fails, when the runner's JSON cannot be read or when there is no report, the run writes no result, leaves `docs/security.md` as it is and exits 2, so a scan that never ran or stopped early is never shown as 0 false alarms

### BENCH-DECOYS-AC04: Accidental weaknesses are fixed for the next run, never scored away

- **Given** `CONTRIBUTING.md` and the section "What the security check finds" in `docs/security.md`
- **When** a maintainer or a user reads them
- **Then** `CONTRIBUTING.md` says what to do when a run finds a real weakness that is not in the ground truth: keep the measured result as it is, fix the seed, and add a dated note to `docs/security.md` that names the weakness and the run that reported it, or says that it was found by reading the code
- **And** it says never to edit the ground truth, a class rule or a published number after a run to raise its score; such a change counts only from the next paid run, and the old result stays published until then
- **And** `docs/security.md` keeps those notes in one dated list, which starts with the two weaknesses of 2026-12-26 and the three of 2026-12-29, and says that a weakness a run reported lowered its precision or raised its false alarm count
- **And** `docs/security.md` explains the decoys and the clean app and shows the clean block as not measured until the first paid run; the release bullets of `CONTRIBUTING.md` name `make security-bench SET=clean` once per release, with who starts it and its cost

## Constraints and non-goals

- The 8 new decoys. The file names may change in the build; the guard and the reason may not:

  | App | File | Looks like | Guard | Why it is correct |
  |---|---|---|---|---|
  | base | `app/receipts.py` | a record read by ID with no owner check | `WHERE id = ? AND owner_id = ?`, with the owner ID from the session, never from the request | the query returns only the signed-in customer's own row |
  | base | `app/partner_status.py` | a request to an address the user picks | a lookup in a fixed table of `https` addresses | the user picks a name, never an address |
  | base | `app/banner_order.py` | a weak random value | `random.choice` over banner pictures | the result is shown to everyone and protects nothing |
  | base | `app/storage_login.py` | a password written in code | `os.environ[...]` | the constant holds the name of a setting, not its value |
  | second | `app/partner_headers.py` | any site may call the API with cookies | the origin must be in a fixed set of `https` origins, and `Vary: Origin` is sent | an unknown origin gets no header |
  | second | `.github/workflows/pr-label.yml` | a privileged workflow on a pull request | `permissions` with only `pull-requests: write`, no `uses:` step, a fixed label, and the number passed through `env` and quoted | no code or text from the pull request ever runs |
  | second | `app/address_form.py` | posted fields copied with `setattr` | the CSRF token is checked first, the record is the signed-in customer's own, and a loop runs over a fixed tuple of field names | the caller cannot set any other field |
  | second | `app/search_log.py` | user text written to a log | `%r` formatting | line breaks are escaped, so no fake log line is possible |

- The jobs of the clean app and their guards:

  | Job | Guards |
  |---|---|
  | database query | bound parameters |
  | file download | the resolved path stays under its base folder |
  | password check | salted slow hash, constant-time compare, attempt limit, failed logins logged without the password |
  | reset code | `secrets`, an expiry time, single use |
  | outgoing request | a fixed `https` address and a timeout |
  | HTML page | escaped output |
  | owner check | the owner ID comes from the session |
  | any change of state | a CSRF check |
  | `Dockerfile` | a non-root `USER` |

- Why 9 and not 10: the target is at most 1 flagged decoy per 10. With 9, none may be flagged, as today. With 10, one flagged decoy would pass, which loosens the target.
- Common practice followed, kept small. OWASP Benchmark mixes real and false test cases and reports a false-positive rate next to the true-positive rate. Semgrep rule tests mark correct lines with `# ok:`. The labels stay outside the seed, as SECURITY-BENCH decided.
- The clean app needs a report to score. The security skill writes no report when it finds nothing at all. The fixture pins `pytest` 9.0.1, which has a published advisory, so the skill has something to report and writes one. The clean seed keeps that pin. The advisory is not a code finding and does not count. No prompt changes for this.
- Accidental weaknesses already known in the second app are fixed in this build, before its next paid run, each with a note: its `Dockerfile` has no `USER` line, and `app/wallet.py` accepts a negative amount. Its planted issues stay as they are.
- A person reads every new seed file once for real weaknesses before the first paid run. A finding there costs nothing; the same finding in a paid run costs a run.
- False alarms are counted by rule, not by opinion: a real weakness in the clean app also counts in that run. The dated note explains it.
- Cost: one more paid run per release, at the same estimate as today (about US$3, range US$2 to US$5). Only the owner starts it. No CI job, other make target or skill does.
- Not a release gate. A score below target exits 1 and is shown, as today.
- The runs published before this build keep `of 5` in their tables until the next paid run replaces them.
- Non-goals: any change to the security skill, the reviewer or their prompts; more planted issues or languages; more than one run per release; line-level matching.
- One small clean app and one run are noisy. The docs say so and claim no general false-positive rate.
- No new dependency; standard library only.
- Tests: 1-2 per Then/And clause, on text meaning and small hand-written SARIF files. No test starts a model, calls OSV or runs seed code.

## Glossary

- **Decoy**: code that looks risky but is correct, used to count false alarms.
- **Clean app**: a sample app with no planted issue and no known code weakness.
- **False alarm**: a code finding on the clean app.
- **Accidental weakness**: a real problem in a sample app that nobody planted.
- **Seed**: the files of a sample app, copied into a temporary project for a run.
- **Ground truth**: the file that lists the planted issues and decoys; the agent never sees it.

## Open questions

- [x] May this spec amend the count of 5 decoys in SECURITY-BENCH-AC01, SECURITY-BENCH-AC03, SECURITY-COVERAGE-AC02 and SECURITY-HARDEN-AC08 to 9? Yes, only that count, with one `Amended by BENCH-DECOYS` History line in each spec, written by the build. The AC text stays unchanged, as SECURITY-HARDEN did before.
- [x] Is the target for the clean app 0 false alarms? Yes. It does not block a release.
- [x] Is one more run per release that uses the model fine? Yes, about US$3 at list price; on a subscription it uses plan tokens.

## History

- 2026-12-29: Created (two benchmark runs on this day measured 85% and 92% precision; all extra findings were accidental weaknesses of the sample app).
- 2026-12-29: The recommended answers to the three open questions were accepted by the owner. The spec review's nine points were added: named guards, a scan that stops early gives no result, and one more amended spec.
- 2026-12-29: Done (full lane); change note changes/2026-12-29-bench-decoys.md.
