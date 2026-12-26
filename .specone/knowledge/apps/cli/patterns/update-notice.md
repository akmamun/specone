# Patterns (cli): UPDATE-NOTICE

## How a network call keeps a hard time limit

- Use: `plugin/cli/src/specone/update.py:132` (`_fetch_within`: run the request in a daemon thread and `join(seconds)`; a socket timeout alone bounds each read, not DNS or a slow-drip body)
- Helper: tests patch `update.DEADLINE_S` small; a late answer is dropped and counts as a failed request (silent)
- Paths: `plugin/cli/src/specone/update.py`, `plugin/cli/tests/test_update_notice.py`
<!-- source: plugin/cli/src/specone/update.py:140, updated: 2026-12-26 -->
