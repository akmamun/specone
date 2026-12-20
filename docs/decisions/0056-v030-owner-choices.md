# 0056: v0.30.0 choices: simpler human commands, leaner context, cheaper reviews

- Status: accepted
- Date: 2026-12-20
- Decided by: product owner ("do those standard": the recommended answer to
  each of the six v0.30.0 audit questions)
- Changes: D0034 item 2 and the SKILL-REVIEW constraint "recorded only when
  a second independent pass reproduces it" (the second pass, item 3 below);
  CLI-CONTEXT-AC04 (data fixtures, item 2 below); STEP-KNOWLEDGE-AC02 and
  STEP-KNOWLEDGE-AC04 (role bundles and the main session's calls, item 4
  below); HUMAN-ONLY-AC05 (the shown waive command, item 1 below);
  COST-NOISE-AC05 (the cached prefix) and COST-NOISE-AC04 for
  `llm-provider: openai` (the budget is an estimate there), item 5 below;
  the rest of each stays

## Context

The v0.30.0 release audit (six read-only audits: CLI core, CLI modules, the
review Action and skills, token use, unneeded code, docs consistency and
gaps) found six items that change approved behavior or add small new
behavior. The owner took the recommended answer for each.

## Decision

1. **Human commands.** `specone findings waive` and `specone findings
   accept` take `--by` from `git config user.name` when it is left out, as
   `specone approve` already does. Skills show only the `cli_command` from
   `specone next` (HUMAN-NEXT-STEP-AC02), never a full CLI path.
2. **Task context lists only used data files.** A task bundle lists a data
   fixture under `tests/` only when one of the task's test files names it;
   `conftest.py` and code helpers stay listed (changes CLI-CONTEXT-AC04).
3. **Second review pass only where it pays.** In both lanes, only blocker
   and major findings go to the second (verify-mode) pass; minor and nit
   findings are recorded as found, as the quick lane already does (changes
   D0034 item 2 "by default a second independent pass must find it too").
4. **Main-session token cuts.** The main session reads state, lane, question
   and `verify_rounds` from a short CLI output, not the full context bundle;
   the full bundle goes only to agents. Role bundles drop what the role does
   not read (the last run's output outside implement and verify, test line
   numbers in the plan role, the design twice). No proof, guard or
   workflow step changes.
5. **Review Action cost.** The diff moves into the cached prompt prefix; the
   findings store keeps the state of at most 100 pull requests (the current
   one and the 99 highest-numbered others; no extra GitHub calls, and a
   pruned pull request is reviewed in full again); large repositories are
   read in blob batches. With `llm-provider: openai` input tokens are an
   estimate (bytes / 3), so its budget may pass by at most one call.
6. **Small new behavior.** `specone validate` warns when a spec names two or
   more apps and sets no spec-level `test` (only the first app's tests run);
   the `cancelled` refusal and `specone next` name the next step (start a new
   spec); `.specone/reports/` is generated output and is ignored in
   `.specone/.gitignore`.

## Consequences

- Each item is built as an approved spec with tests, in the v0.30.0 batch.
- The specs and decisions named under Changes are not edited; each gets a
  History line pointing here, and this decision overrides only the parts
  named above.
