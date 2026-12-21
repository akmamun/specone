# Patterns from SLIM-TAG

## How a release-workflow step stays testable

- Use: put the step's logic in a small script under `scripts/` (`scripts/slim_tag.sh`) that the workflow calls with env values only; the test runs the script for real in a temp clone whose `origin` is a local bare repository, and checks the workflow text only for the call. Auth reaches git through `GIT_CONFIG_COUNT`/`GIT_CONFIG_KEY_0`/`GIT_CONFIG_VALUE_0`, never `.git/config`.
- Paths: `scripts/slim_tag.sh`, `.github/workflows/release.yml`, `plugin/cli/tests/test_slim_tag.py`

<!-- source: scripts/slim_tag.sh:1, updated: 2026-12-21 -->
