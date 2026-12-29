# Design: UPDATE-NOTICE

## Host plan

None.

## Approach

Amendment of 2026-12-29 (AC01, AC02, AC04 changed, AC05 new); the first
build's design is in git history.

- `update.py` keeps its one request. `fetch_latest(seconds)` now returns the
  tag or one of four fixed causes, never the error text, so `specone upgrade`
  uses it too. `_cause` reads the exception type only.
- The cache file gets four optional fields: `failed_days`, `failed_on`,
  `cause`, `shown_on`. Each is checked on its own when read; a bad one counts
  as not set. `checked_at` and `latest` stay, so an older specone reads it.
- A failed check (`latest` null) is fresh for 4 hours, an answer for 24.
- The line is shown only after its day is stored.
- `notice_text` names `specone upgrade`; it reads the project's launcher
  (`MODE_RE` of `init.py`) to know whether it runs the plugin.
- Rejected: storing each failed date (grows, and only the count is needed).

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/src/specone/update.py | causes, failed days, retry, texts | UPDATE-NOTICE-AC01, UPDATE-NOTICE-AC04, UPDATE-NOTICE-AC05 |
| docs/schemas/next-1.schema.json | optional `check_failed` | UPDATE-NOTICE-AC05 |
| docs/cli-json.md | `check_failed`, retry | UPDATE-NOTICE-AC05 |
| docs/install.md | "Update check fails" | UPDATE-NOTICE-AC05 |
| plugin/cli/ARCHITECTURE.md | the `update.py` row | UPDATE-NOTICE-AC05 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| `urllib.request`, `urllib.error`, `ssl` (stdlib) | Python 3.11+ | `ssl.SSLCertVerificationError` is the `reason` of a `URLError`; used in update.py today |

## New dependencies

None.

## Tasks

- [x] 1.1 Write failing tests for the retry, the causes, the failed days and the texts (covers: UPDATE-NOTICE-AC01, UPDATE-NOTICE-AC02, UPDATE-NOTICE-AC03, UPDATE-NOTICE-AC04, UPDATE-NOTICE-AC05)
- [x] 1.2 Causes, cache fields and the failure line (covers: UPDATE-NOTICE-AC01, UPDATE-NOTICE-AC02, UPDATE-NOTICE-AC03, UPDATE-NOTICE-AC05; reuse: latest_release (plugin/cli/src/specone/update.py:123))
- [x] 1.3 Notice names `specone upgrade` (covers: UPDATE-NOTICE-AC04; reuse: in_plugin (plugin/cli/src/specone/update.py:158))
- [x] 1.4 Schema and docs (covers: UPDATE-NOTICE-AC05; reuse: the `update` text (docs/cli-json.md:979))
