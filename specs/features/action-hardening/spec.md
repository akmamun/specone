---
id: ACTION-HARDENING
title: Review Action hardening from the v0.21.0 audit
status: active
owner: akmamun
app: action
code: [.github/workflows/ci.yml, CHANGELOG.md, Makefile, README.md, SECURITY.md, docs/PROJECT_BRIEF.md, docs/cli-json.md, docs/decisions/0027-bounded-agents-and-handoff.md, docs/install.md, docs/schemas/audit-1.schema.json, docs/schemas/context-1.schema.json, docs/schemas/handoff-1.schema.json, docs/schemas/init-1.schema.json, docs/schemas/metrics-1.schema.json, docs/schemas/metrics-summary-1.schema.json, docs/schemas/move-1.schema.json, docs/schemas/stack-1.schema.json, docs/schemas/state-1.schema.json, docs/schemas/state-list-1.schema.json, docs/schemas/testrun-1.schema.json, docs/spec-format.md, evals/ab/apps/library-django-py/catalog/forms.py, evals/ab/apps/library-django-py/manage.py, evals/ab/apps/library-django-py/minidjango/conf.py, evals/ab/apps/library-django-py/minidjango/db.py, evals/ab/apps/library-django-py/minidjango/http.py, evals/ab/apps/notes-api-py/notes_api/__main__.py, evals/ab/apps/notes-api-py/notes_api/errors.py, evals/ab/apps/notes-api-py/notes_api/server.py, evals/ab/apps/notes-api-py/notes_api/store.py, evals/ab/apps/notes-api-py/notes_api/validation.py, evals/ab/apps/notes-api-py/notes_api/web.py, evals/ab/apps/shop-api-fastapi-py/shop/__main__.py, evals/ab/apps/shop-api-fastapi-py/shop/framework.py, evals/ab/apps/shop-api-fastapi-py/shop/routers/cart.py, evals/ab/apps/shop-api-fastapi-py/shop/routers/orders.py, evals/ab/apps/shop-api-fastapi-py/shop/routers/products.py, evals/ab/runner.py, evals/ab/tasks/library-django-py/02-export-members-csv/reference/catalog/views.py, evals/ab/tasks/library-django-py/03-export-loans-csv/reference/catalog/views.py, evals/ab/tasks/library-django-py/03-export-loans-csv/setup/catalog/views.py, evals/ab/tasks/notes-api-py/02-search-notes/reference/notes_api/validation.py, evals/ab/tasks/notes-api-py/03-edit-note/reference/notes_api/models.py, evals/ab/tasks/notes-api-py/03-edit-note/reference/notes_api/server.py, evals/ab/tasks/notes-api-py/03-edit-note/reference/notes_api/store.py, evals/ab/tasks/notes-api-py/03-edit-note/reference/notes_api/validation.py, evals/ab/tasks/notes-api-py/04-tag-counts/reference/notes_api/server.py, evals/ab/tasks/notes-api-py/05-paginate-notes/reference/notes_api/handlers.py, evals/ab/tasks/notes-api-py/05-paginate-notes/reference/notes_api/validation.py, evals/ab/tasks/shop-api-fastapi-py/01-discount-codes/reference/shop/db.py, evals/ab/tasks/shop-api-fastapi-py/01-discount-codes/reference/shop/routers/discounts.py, evals/ab/tasks/shop-api-fastapi-py/01-discount-codes/reference/shop/routers/orders.py, evals/ab/tasks/shop-api-fastapi-py/03-order-access/reference/shop/routers/orders.py, evals/ab/tasks/shop-api-fastapi-py/04-find-products/reference/shop/routers/products.py, evals/ab/verify.py, evals/agent/runner.py, plugin/agents/architect.md, plugin/agents/implementer.md, plugin/agents/knowledge-curator.md, plugin/agents/reviewer-security.md, plugin/agents/reviewer-spec-compliance.md, plugin/agents/spec-reviewer.md, plugin/agents/test-writer.md, plugin/cli/ARCHITECTURE.md, plugin/cli/src/specone/approve.py, plugin/cli/src/specone/audit.py, plugin/cli/src/specone/branch.py, plugin/cli/src/specone/context.py, plugin/cli/src/specone/findings.py, plugin/cli/src/specone/map.py, plugin/cli/src/specone/metrics.py, plugin/cli/src/specone/modules.py, plugin/cli/src/specone/stack/apps.py, plugin/cli/src/specone/stack/detect.py, plugin/cli/src/specone/stack/go.py, plugin/cli/src/specone/stack/locks.py, plugin/cli/src/specone/stack/model.py, plugin/cli/src/specone/stack/stackmd.py, plugin/cli/src/specone/state.py, plugin/cli/src/specone/templates/skills/specone-done/SKILL.md, plugin/cli/src/specone/templates/skills/specone-done/references/knowledge-curator.md, plugin/cli/src/specone/templates/skills/specone-fix/SKILL.md, plugin/cli/src/specone/templates/skills/specone-fix/references/test-writer.md, plugin/cli/src/specone/templates/skills/specone-implement/SKILL.md, plugin/cli/src/specone/templates/skills/specone-implement/full-lane.md, plugin/cli/src/specone/templates/skills/specone-implement/references/implementer.md, plugin/cli/src/specone/templates/skills/specone-implement/references/test-writer.md, plugin/cli/src/specone/templates/skills/specone-implement/when-stuck.md, plugin/cli/src/specone/templates/skills/specone-init/SKILL.md, plugin/cli/src/specone/templates/skills/specone-init/references/knowledge-curator.md, plugin/cli/src/specone/templates/skills/specone-plan/SKILL.md, plugin/cli/src/specone/templates/skills/specone-plan/references/architect.md, plugin/cli/src/specone/templates/skills/specone-review/SKILL.md, plugin/cli/src/specone/templates/skills/specone-review/references/reviewer-security.md, plugin/cli/src/specone/templates/skills/specone-review/references/reviewer-spec-compliance.md, plugin/cli/src/specone/templates/skills/specone-security/SKILL.md, plugin/cli/src/specone/templates/skills/specone-security/references/reviewer-security.md, plugin/cli/src/specone/templates/skills/specone-spec/SKILL.md, plugin/cli/src/specone/templates/skills/specone-spec/references/spec-reviewer.md, plugin/cli/src/specone/templates/skills/specone-verify/SKILL.md, plugin/cli/src/specone/templates/skills/specone-verify/failures.md, plugin/cli/src/specone/templates/skills/specone-verify/references/reviewer-spec-compliance.md, plugin/cli/src/specone/tools.py, plugin/cli/src/specone/trace.py, plugin/cli/src/specone/workflow.py, plugin/skills/done/SKILL.md, plugin/skills/fix/SKILL.md, plugin/skills/implement/SKILL.md, plugin/skills/implement/full-lane.md, plugin/skills/implement/when-stuck.md, plugin/skills/init/SKILL.md, plugin/skills/plan/SKILL.md, plugin/skills/review/SKILL.md, plugin/skills/security/SKILL.md, plugin/skills/spec/SKILL.md, plugin/skills/verify/SKILL.md, plugin/skills/verify/failures.md, review/examples/specone-review-publish.yml, review/examples/specone-review.yml, review/src/specone_review/fork.py, review/src/specone_review/inputs.py, review/src/specone_review/mapping.py, review/src/specone_review/run.py, review/src/specone_review/store.py, review/src/specone_review/workspace.py, scripts/ci_changes.py, specs/features/ci-hygiene/changes/2026-12-12-ci-hygiene.md, specs/features/ci-hygiene/design.md, specs/features/ci-hygiene/pr.md, specs/features/ci-hygiene/spec.md, specs/features/cli-hardening/spec.md, specs/features/cli-metrics/spec.md, specs/features/cli-trace/spec.md, specs/features/cli-windows/spec.md, specs/features/cli-workflow/spec.md, specs/features/fork-security/design.md, specs/features/go-audit/changes/2026-12-13-go-audit.md, specs/features/go-audit/design.md, specs/features/go-audit/pr.md, specs/features/go-audit/spec.md, specs/features/go-stack/changes/2026-12-12-go-stack.md, specs/features/go-stack/design.md, specs/features/go-stack/pr.md, specs/features/go-stack/spec.md, specs/features/implementer-wording/changes/2026-12-12-implementer-wording.md, specs/features/implementer-wording/design.md, specs/features/implementer-wording/pr.md, specs/features/implementer-wording/spec.md, specs/features/metrics-baseline/changes/2026-12-12-metrics-baseline.md, specs/features/metrics-baseline/design.md, specs/features/metrics-baseline/pr.md, specs/features/metrics-baseline/spec.md, specs/features/minors-cleanup/changes/2026-12-12-minors-cleanup.md, specs/features/minors-cleanup/design.md, specs/features/minors-cleanup/pr.md, specs/features/minors-cleanup/spec.md, specs/features/no-behavior-change/spec.md, specs/features/replan-guard/changes/2026-12-12-replan-guard.md, specs/features/replan-guard/design.md, specs/features/replan-guard/pr.md, specs/features/replan-guard/spec.md, specs/features/run-hash/changes/2026-12-12-run-hash.md, specs/features/run-hash/design.md, specs/features/run-hash/pr.md, specs/features/run-hash/spec.md, specs/features/skill-done/spec.md, specs/features/skill-implement/spec.md, specs/features/skill-spec-review/spec.md, specs/features/skill-upgrade/design.md, specs/features/skill-wording/changes/2026-12-12-skill-wording.md, specs/features/skill-wording/design.md, specs/features/skill-wording/pr.md, specs/features/skill-wording/spec.md, specs/features/verify-check/spec.md]
tests: []
depends_on: [MINORS-CLEANUP]
last_reviewed: 2026-12-13
---

# Review Action hardening from the v0.21.0 audit

## Purpose

The final audit found two gaps in the review Action. It reads the project's
`.specone/config.toml` from the pull request checkout through a symlinked
`.specone` folder, and a spec or config file that is not UTF-8 stops the
Action with a Python traceback instead of a one-line error. This spec fixes
both, using the existing `head_file` helper.

## Users and scenarios

- A pull request in a repository that uses the review Action.

## Requirements

- When the Action reads `.specone/config.toml`, it shall read only a regular
  file inside the checkout.
- When a spec or config file is not UTF-8, the Action shall fail with a
  one-line error naming the file.

## Acceptance criteria

### ACTION-HARDENING-AC01: The config is read only from inside the checkout

- **Given** a checkout whose `.specone` folder, or `.specone/config.toml`, is
  a symlink leading outside the checkout
- **When** the Action reads the configured specs folder
- **Then** it ignores that file and uses the default, as when the file is
  missing; a regular file inside the checkout is read as before
- **And** a `config.toml` that is itself a symlink, or is larger than
  `MAX_CONFIG_BYTES`, is still ignored as today; a symlinked `.specone`
  folder is ignored even when it resolves inside the checkout

### ACTION-HARDENING-AC02: A non-UTF-8 file gives a one-line error

- **Given** a pull request where a `spec.md` (in the head or base tree), any
  other file the spec map reads as text, or `.specone/config.toml` holds
  bytes that are not UTF-8
- **When** the Action builds its spec map or reads the config
- **Then** it stops with the `ReviewError` exit code (1) and one
  `specone-review: error:` line naming the file's repo-relative path, and
  prints no Python traceback

## Constraints and non-goals

- No new dependency; reuse `head_file` (`review/src/specone_review/workspace.py`).
- Windows `..\` paths in `specs-path` are fixed by ACTION-IO (PR #88), not
  here.

## Glossary

- **Checkout:** the pull request's files as the Action's runner checked them
  out (`GITHUB_WORKSPACE`).
- **Spec map:** the Action's list of specs and the files each one names.
- **`head_file`:** the Action helper that returns a regular file inside the
  head tree, or None.

## Open questions

## History

- 2026-12-13: Created from the v0.21.0 final audit (owner: two fix specs in
  v0.21).
- 2026-12-13: Spec review applied (symlinked folder ignored; base tree and other mapped files covered).
- 2026-12-13: Done (full lane); change note changes/2026-12-13-action-hardening.md.
