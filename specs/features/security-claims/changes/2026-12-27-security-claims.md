# Change note: Security claims say exactly what each tool enforces (SECURITY-CLAIMS)

- Type: feature
- Date: 2026-12-27
- Spec: `specs/features/security-claims/spec.md`
- Commit range: a156a05a..HEAD
- Review: 7 findings; by severity: blocker 0, major 1, minor 3, nit 3; by lens: security 3, spec-compliance 4; open 0, fixed 7, waived 0.

## What changed

README and `SECURITY.md` no longer make absolute claims. Each control now
names the tool that enforces it: the hook refuses the usual approval forms
and secret-file calls in Claude Code (and in Codex, Copilot CLI and Gemini
CLI once their hook is active). The pull request diff of `state.json`,
`review.sarif` and `.specone/audit-waivers.toml` is the control everywhere.
The reviewer is read-only by tool limits in Claude Code and by instruction in
Codex.

The `AGENTS.md` that init writes has two new rules: never read, search or
name secret files (the built-in list), and never edit the launcher, hook
files or proof files. New files and sections that init appends get them; an
existing specone section is not rewritten.

The security and fix skills install Python packages from wheels only where
pip and uv allow it (`--only-binary :all:`, `--no-build`). Poetry, PDM and
Pipenv installs say first that they can run build code. A failed wheels-only
install runs nothing else and leaves the item open with the command that
would allow a source build.

The check and audit workflows init writes install the hash-pinned build
backend first, then specone with `--no-build-isolation --no-deps`. Workflows
written earlier keep their text until the owner deletes them and runs init
again.

`docs/security.md` has a "Known gaps" section, a ready Claude Code sandbox
snippet that covers the built-in secret list, a release-check recipe
(`gh attestation verify`, then `git archive`), and a "Skill scanners" note.
A draft rescan request for the skills directory is in
`docs/proposals/2026-12-27-skills-directory-rescan.md`, marked "DRAFT, not
sent".

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| SECURITY-CLAIMS-AC01 | new | `plugin/cli/tests/test_security_claims.py` |
| SECURITY-CLAIMS-AC02 | new | `plugin/cli/tests/test_security_claims.py` |
| SECURITY-CLAIMS-AC03 | new | `plugin/cli/tests/test_security_claims.py`, `plugin/cli/tests/test_audit_safe_install.py` |
| SECURITY-CLAIMS-AC04 | new | `plugin/cli/tests/test_security_claims.py`, `plugin/cli/tests/test_scheduled_audit.py` |
| SECURITY-CLAIMS-AC05 | new | `plugin/cli/tests/test_security_claims.py` |
| SECURITY-CLAIMS-AC06 | new | `plugin/cli/tests/test_security_claims.py` |

## Decisions made during the work

- Waivers: none. Every review finding was fixed.
- Amended by History lines only (D0034): README-SECURITY-AC02,
  AUDIT-SAFE-INSTALL-AC04, FLOW-SHIP-AC03, SCHEDULED-AUDIT-AC02 and the
  SCHEDULED-AUDIT tag constraint. The pinned tests name the amending AC.
- AUDIT-TRANSITIVE-AC03 pins "`uv lock`": the uv override line says
  "then `uv lock --no-build` (never a plain `uv lock`)", so no other AC
  changes.
- The README stays within DOCS-PLAIN's 2,500-word limit: one v0.32
  What's-new bullet was removed and a few lines were shortened.
- Review finding F1 (drift from SMOKE-DOCS-AC04) was resolved by restoring
  the "Why spec-driven" bullet, not by amending that AC. The build chose
  this without asking the owner, because it keeps the frozen AC true.
- The verify spec sync flagged a new SECURITY.md line ("told to stop and
  ask ... (an instruction, not a check)") that no AC describes. The build
  reverted it to the old text without asking the owner; the same gap is
  listed in `docs/security.md` "Known gaps" (AC05).
- Poetry has an `installer.only-binary` setting (2.0+), but it is config
  only and not used for locking, so the skills give Poetry the build-code
  line, as AC03 says.

## Follow-ups

- SECRET-MASK adds names to the built-in secret list. On merge, rule 8 of
  `templates/AGENTS.md` and the sandbox snippet in `docs/security.md` must
  list them too; `test_security_claims.py` fails until they do.
- The spec's front matter `tests:` stays empty (the approval covers it):
  `test_security_claims.py`, `test_scheduled_audit.py` and
  `test_audit_safe_install.py` can be added only with a new approval.
- The owner sends the skills directory rescan request after the release.
- The README is at exactly 2,500 words; any later README addition needs a
  matching cut.
