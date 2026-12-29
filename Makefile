# Development commands. Python 3.11+ is the only requirement for `make test`.
PY ?= python3
VENV := .venv
CLI := plugin/cli
# The spec-aware PR review Action (D0038): its own package, tests and floors.
REVIEW := review
# Where the dev tools live. CI installs them on PATH and runs `make ... BIN=`.
BIN ?= $(CURDIR)/$(VENV)/bin/

.PHONY: help setup test test-spec evals lint format typecheck coverage check validate-specs no-space dist skills skill-releases release plugin-check mass bench tool-check release-check release-eval dist-test tool-live install-check security-bench security-bench-audit

# DEV-PORTABLE-AC01: the tool paths and the tests' `#!` lines cannot hold a space, and a
# character that the shell reads as code would run. `make` checks the path itself, so the
# path never becomes shell text: a target whose commands hold it depends on `no-space`.
# GNU Make 3.81 needs the variables: it cannot take these characters as function text.
EMPTY :=
SPACE := $(EMPTY) $(EMPTY)
TAB := $(EMPTY)	$(EMPTY)
define NEWLINE


endef
DOLLAR := $$
HASH := \#
OPEN := (
CLOSE := )
SEMICOLON := ;
BACKSLASH := \$(EMPTY)
SHELL_CODE = $(DOLLAR) $(HASH) $(OPEN) $(CLOSE) $(SEMICOLON) $(BACKSLASH) ` " ' & | < > * ? [ ] { } !
in_path = $(if $(findstring $1,$(CURDIR)),yes)
BAD_PATH = $(strip $(call in_path,$(TAB))$(call in_path,$(NEWLINE))$(foreach c,$(SHELL_CODE),$(call in_path,$c)))
no-space:
	@$(if $(findstring $(SPACE),$(CURDIR)),echo "the repository path has a space; move the repository to a path without spaces" >&2; exit 2,$(if $(BAD_PATH),echo "the repository path has a character that the shell can read as code; move the repository" >&2; exit 2,:))

help:             ## List the make targets with one line each
	@grep -E '^[a-z][a-z-]*:.*## ' Makefile | sed 's/:[^#]*## /\t/' | expand -t 22

setup: no-space   ## Create .venv with the approved dev tools
	$(PY) -m venv $(VENV)
	$(VENV)/bin/pip install --quiet --require-hashes -r requirements-dev.txt
	$(PY) scripts/install_hook.py

# Both suites run through scripts/par_tests.py (TEST-FAST): one worker process per test
# file, each through scripts/strict_tests.py, so a leaked resource fails its test (TEST-HYGIENE-AC04).
test: no-space    ## Run the CLI and review unit tests in parallel (stdlib unittest)
	$(PY) scripts/par_tests.py $(CLI) $(REVIEW)

test-spec:        ## Run only the test files (CLI, review and evals/*/tests) that name one spec's ACs: make test-spec SPEC=<ID>
	@test -n "$(SPEC)" || { echo "usage: make test-spec SPEC=<ID>" >&2; exit 2; }
	$(PY) scripts/test_spec.py "$(SPEC)"

# TEST-SPEC-EVALS-AC02: the agent and A/B eval tests, strict and without coverage; a
# `make check` job. A missing folder or one with no test file fails (par_tests).
evals:            ## The agent and A/B eval tests (evals/agent, evals/ab), strict, no coverage
	PYTHONDONTWRITEBYTECODE=1 $(PY) scripts/par_tests.py evals/agent evals/ab

# scripts/ (dev tooling, not shipped) uses the CLI's ruff settings.
RUFF_SCRIPTS := --config $(CLI)/pyproject.toml scripts
# evals/ (eval tools, not shipped): CLI settings, errors only (E,F); seeds and fixtures are test data.
RUFF_EVALS := --config $(CLI)/pyproject.toml --extend-exclude evals/seeds,evals/mass/fixtures evals

lint: no-space    ## Lint and check formatting
	$(BIN)ruff check $(CLI) $(REVIEW)
	$(BIN)ruff format --check $(CLI) $(REVIEW)
	$(BIN)ruff check $(RUFF_SCRIPTS)
	$(BIN)ruff format --check $(RUFF_SCRIPTS)
	$(BIN)ruff check --select E,F $(RUFF_EVALS)
	$(BIN)ruff format --check $(RUFF_EVALS)
	$(PY) scripts/dup_check.py plugin/cli/src review/src scripts

format: no-space  ## Apply formatting
	$(BIN)ruff format $(CLI) $(REVIEW)
	$(BIN)ruff check --fix $(CLI) $(REVIEW)
	$(BIN)ruff format $(RUFF_SCRIPTS)
	$(BIN)ruff check --fix $(RUFF_SCRIPTS)
	$(BIN)ruff format $(RUFF_EVALS)
	$(BIN)ruff check --fix --select E,F $(RUFF_EVALS)

typecheck: no-space ## Strict type check
	cd $(CLI) && $(BIN)mypy
	cd $(REVIEW) && $(BIN)mypy

# PARALLEL-CHECK: one shell command. Each run keeps its coverage data in its own
# `mktemp -d` folder, which the trap deletes on every exit (INT and TERM included),
# so two runs in one folder do not touch each other. The `&&` chain stops at the
# first failing step, whose status is the target's. CHECK-SPEED-BACK: one par_tests
# call runs both suites in one queue; `--coverage-dir` gives each worker its
# project's data file ($$dir/<folder name>/.coverage) and absolute pyproject.toml,
# so a test failure in either suite skips every report. GUARD-COVERAGE: the CLI run
# also measures child `specone` processes (patch = ["subprocess"]); they find the
# config and data file through those absolute paths, `combine` merges (and deletes)
# their .coverage.* files, and guard.py has its own floor. The data folders are
# named after the project folders, as par_tests names them (PARALLEL-CHECK review F3).
CLI_DIR = $(notdir $(abspath $(CLI)))
REVIEW_DIR = $(notdir $(abspath $(REVIEW)))
CLI_COV = COVERAGE_RCFILE=$(abspath $(CLI))/pyproject.toml COVERAGE_FILE="$$dir/$(CLI_DIR)/.coverage"
REVIEW_COV = COVERAGE_FILE="$$dir/$(REVIEW_DIR)/.coverage"

coverage: no-space ## Tests with branch coverage; a 90% floor in each pyproject.toml (D0025)
	@dir=$$(mktemp -d "$${TMPDIR:-/tmp}/specone-coverage.XXXXXX") || exit 1; \
	trap 'rm -rf "$$dir"' EXIT; trap 'rm -rf "$$dir"; exit 130' INT; trap 'rm -rf "$$dir"; exit 143' TERM; \
	mkdir "$$dir/$(CLI_DIR)" "$$dir/$(REVIEW_DIR)" && \
	cd $(abspath $(CLI)) && \
	$(CLI_COV) $(BIN)coverage erase && \
	cd $(abspath $(REVIEW)) && \
	$(REVIEW_COV) $(BIN)coverage erase && \
	cd $(CURDIR) && \
	$(BIN)python $(CURDIR)/scripts/par_tests.py --coverage --coverage-dir "$$dir" $(abspath $(CLI)) $(abspath $(REVIEW)) && \
	cd $(abspath $(CLI)) && \
	$(CLI_COV) $(BIN)coverage combine -q && \
	$(CLI_COV) $(BIN)coverage report && \
	$(CLI_COV) $(BIN)coverage report --include=*/guard.py --fail-under=90 && \
	cd $(abspath $(REVIEW)) && \
	$(REVIEW_COV) $(BIN)coverage combine -q && \
	$(REVIEW_COV) $(BIN)coverage report

# TEST-FAST-AC02: lint, type checks, the tests and the spec check run at the same time.
# AGENT-LOOP-AC01: scripts/check_jobs.py runs them, prints the failing logs last and ends
# with `FAILED: <job>...`; a missing dev tool stops it before any job starts.
# TEST-SPEC-EVALS-AC02: the fifth job, evals, runs the agent and A/B eval tests.
check: no-space   ## Everything CI runs (lint, typecheck, coverage, validate-specs and evals, the agent and A/B eval tests, at the same time)
	@$(PY) scripts/check_jobs.py --bin "$(BIN)" \
		lint="$(MAKE) --no-print-directory lint" \
		typecheck="$(MAKE) --no-print-directory typecheck" \
		coverage="$(MAKE) --no-print-directory coverage" \
		validate-specs="$(MAKE) --no-print-directory validate-specs" \
		evals="$(MAKE) --no-print-directory evals"

validate-specs:   ## This repo's own specs, as docs/install.md tells users to check theirs in CI
	PYTHONDONTWRITEBYTECODE=1 $(CLI)/bin/specone validate --require-tests --from-state implementing

dist:             ## Build build/dist/ and the slim dist branch from HEAD (D0029; never pushes)
	PYTHONPATH=$(CLI)/src $(PY) scripts/dist.py releases --check --repo .
	PYTHONPATH=$(CLI)/src $(PY) scripts/dist.py build --repo .

dist-test:        ## Run the CLI tests on the Python that dist ships, in a copy of the repo at HEAD: make dist-test
	PYTHONPATH=$(CLI)/src $(PY) scripts/dist_test.py --repo .

skills:           ## Regenerate the portable specone-* skills from plugin/skills (INSTALL-ANY-TOOL-AC06, D0028)
	PYTHONPATH=$(CLI)/src $(PY) scripts/dist.py skills --repo .

skill-releases:   ## Write the skill release hashes from the earlier v* tags (SKILL-UPGRADE)
	PYTHONPATH=$(CLI)/src $(PY) scripts/dist.py releases --repo .

release:          ## Prepare a release: make release VERSION=X.Y.Z (no commit, tag or push)
	$(PY) scripts/release.py "$(VERSION)"

plugin-check:     ## Claude Code's own plugin validation (needs `claude`; not in CI)
	claude plugin validate ./plugin --strict
	claude plugin validate . --strict

# QA-MASS (D0022): no network, no model. CI job `mass` runs these.
mass:             ## Fixture matrix, spec fuzz and the eval tools' own tests
	PYTHONDONTWRITEBYTECODE=1 $(PY) evals/mass/runner.py
	PYTHONDONTWRITEBYTECODE=1 $(PY) evals/mass/fuzz.py
	for d in evals/mass/tests evals/agent/tests evals/corpus/tests evals/ab/tests; do \
		PYTHONDONTWRITEBYTECODE=1 $(PY) -m unittest discover -s $$d -t . -q || exit 1; done

bench:            ## Speed benchmark (QA-MASS-AC05); slow medians warn, never fail
	PYTHONDONTWRITEBYTECODE=1 $(PY) evals/mass/bench.py

tool-check:       ## init + hand-written spec + validate for each AI tool (no model)
	PYTHONDONTWRITEBYTECODE=1 $(PY) scripts/tool_check.py

# RELEASE-CHECK: before the release push, run every CI check that can run locally,
# one after another; scripts/release_check.py prints failed logs and a summary.
release-check: no-space ## check, mass, tool-check, the two stale checks, the dist size budget, the CLI tests on the shipped Python, the changelog, the open findings and the eval table: make release-check
	$(PY) scripts/release_check.py --bin "$(BIN)" --py "$(PY)"

# RELEASE-EVAL: owner only, after the release commit (a live run costs money; no CI
# job, other target or skill runs it). Builds the dist from HEAD and writes the
# eval table into the version's CHANGELOG.md section.
release-eval:     ## Six eval scenarios on the built dist, 3 at once; a failed one runs once more, its transcripts kept in build/release-eval; table into CHANGELOG.md (owner)
	$(PY) scripts/release_eval.py --py "$(PY)"

# TOOL-LIVE: owner only, once per release (a live run costs money; no CI job, other
# target, release check or skill runs it). Result rows go into docs/install.md.
tool-live:        ## Live scenario in Gemini CLI, OpenCode, Codex, Antigravity and Copilot CLI; table into docs/install.md (owner)
	PYTHONDONTWRITEBYTECODE=1 $(PY) scripts/tool_live.py

# INSTALL-DIST: maintainer, before each release (uses `claude` and the network; no CI
# job runs it). Each documented install path runs with an empty temporary HOME only.
install-check:    ## Every documented install path on fresh temporary HOMEs; one row each (maintainer)
	PYTHONDONTWRITEBYTECODE=1 $(PY) scripts/install_check.py

# SECURITY-BENCH: owner only (a live run costs money; no CI job, other target or skill
# runs it) and uses the main model. DRY=1 prints the plan and the cost; MODEL=<name>
# names that main model in the result (a label only). SET=more runs the second seeded
# app (SECURITY-HARDEN-AC08), SET=clean the app with nothing planted
# (BENCH-DECOYS-AC03); no SET or SET=base runs the first.
security-bench:   ## Security audit once on the seeded app; recall and precision into docs/security.md (owner)
	$(PY) scripts/security_bench.py run --py "$(PY)" $(if $(MODEL),--model "$(MODEL)") $(if $(DRY),--dry-run) $(if $(SET),--set "$(SET)")

# The free part: specone audit on the seeded app, no model; needs the network for OSV.
security-bench-audit: ## Dependency part of the security benchmark (no model, needs OSV)
	$(PY) scripts/security_bench.py audit --py "$(PY)"
