---
id: CI-CACHE
title: Warm the pip cache on main
status: draft
owner: akmamun
app: cli
code:
  - .github/workflows/cache-warm.yml
  - specs/features/ci-fast/spec.md
tests: []
depends_on: [CI-FAST]
last_reviewed: 2026-12-19
---

# Warm the pip cache on main

## Purpose

CI-FAST turned on the pip cache, but CI no longer runs on `main`, so every cache is saved under a pull request or merge-queue ref that no other run can read. Each new pull request and each merge-queue entry starts cold. A small workflow on push to `main` installs the development tools once per platform, so the cache lives on `main`, where every pull request and merge-queue run can read it.

## Users and scenarios

- A contributor opens a pull request; its `check` and `os-tests` jobs restore pip downloads from the `main` cache instead of downloading them again.

## Requirements

- When a commit lands on `main`, the system shall fill the pip cache for every Python setup that `ci.yml` caches, and run no tests.

## Acceptance criteria

### CI-CACHE-AC01: A cache-only workflow on main

- **Given** `.github/workflows/cache-warm.yml`
- **When** it is read
- **Then** it runs only on push to `main` and on manual dispatch; it has `permissions: contents: read`; it has one job with a matrix of exactly the Python setups `ci.yml` caches (`ubuntu-latest` with 3.11 and 3.15, `macos-latest` and `windows-latest` with 3.11); each entry checks out with `persist-credentials: false`, runs the same SHA-pinned `actions/setup-python` with `cache: pip` and `cache-dependency-path: requirements-dev.txt`, and runs only `python -m pip install --require-hashes -r requirements-dev.txt`; it runs no tests and `ci.yml` is unchanged

### CI-CACHE-AC02: Cache reuse is shown on a pull request

- **Given** this change merged and the warm workflow run once on `main`
- **When** the next pull request's `check` and `os-tests` jobs run
- **Then** their setup-python step logs a pip cache hit, recorded with job times in the change note

## Constraints and non-goals

- Owner decision 2026-12-19: this replaces the part of CI-FAST-AC03 that meant "no workflow runs on push to main" for cache warming only; `ci.yml` itself keeps `on:` with only `pull_request` and `merge_group`.
- The warm job runs no tests, lint or builds, so it is not a duplicate CI run; each entry takes about a minute.
- The matrix must change whenever `ci.yml` caches another Python setup; the AC01 test compares the two files.
- No new dependency and no new action: the same pinned `actions/checkout` and `actions/setup-python` as `ci.yml`.

## Glossary

- **Cache scope:** GitHub Actions lets a run read caches saved on its own ref and on the base branch (`main`), not on other pull requests' refs.

## Open questions

## History

- 2026-12-19: Created.
