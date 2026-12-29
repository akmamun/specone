# Three small guard and agent fixes for v0.35

Status: accepted (owner, 2026-12-28); built in v0.34: items 1 and 2 as
GUARD-GAPS-THREE, item 3 as SECRET-RULE-ONE. Found in the v0.34 delta batch
review and the v0.34 dist audit. None of them blocks v0.34.0.

## 1. `grep 'process.env\.'` is refused

**Problem.** GUARD-SHELL-AC06 lets a command word through when it is secret
only because it ends in a code name such as `process.env`
(`_code_name_word`, `plugin/cli/src/specone/guard.py:718`). A regex form
that ends in `\.`, such as `grep -rn 'process.env\.' src`, does not end in
the code name, so the guard refuses it ("process.env matches the secret
list"). v0.33 allowed it. The other 11 forms from the first review are
allowed now, and the Grep tool is not affected.

**Change.** Strip a trailing `\.` from the word before the code-name test,
with one test. Forms that v0.33 also refused (`rg "process\.env"`,
`grep '\.env' README.md`) stay out of scope.

**Impact.** Needs an amendment to GUARD-SHELL-AC06 (D0034). A word that
names a real file is still refused.

## 2. Git pathspec magic in a rollback

**Problem.** GUARD-SELF-AC03 refuses `git checkout HEAD~1 -- .` and
`-- specs`, but `-- ':/'`, `-- ':/specs'` and `-- ':(top)specs'` are let
through (`_restore_paths` and the checkout path reader in
`plugin/cli/src/specone/guard.py`). An agent rarely types these. For
v0.34 it is listed as a known gap in `docs/security.md`.

**Change.** Read a restore path that starts with `:` as matching every
guarded file (fail closed), with one test.

**Impact.** Needs an amendment to GUARD-SELF-AC03. A rollback of a
non-proof path written with pathspec magic would then be refused too; the
owner runs it in a terminal.

## 3. One source for the secret-rule block in the agents

**Problem.** The "Never read secret files" block (about 1 KB, the full
secret list) is hand-copied into each of the 7 agents in `plugin/agents/`
and into each rendered `references/` copy in the portable skills (14
copies in all). Each new secret pattern means editing every copy, and a
missed copy drifts. The dist audit (item F) puts the saving at about 10 to
14 KB, but drift is the better reason.

**Change.** Keep the block in one shared file, or render it into the
agents at build time from the CLI's secret list, and test that every
agent carries the same text.

**Impact.** Changes agent prompts and the portable skill hashes. If the
block moves to a shared file, an agent might not read it, so rendering at
build time is the safer form. Needs a spec.
