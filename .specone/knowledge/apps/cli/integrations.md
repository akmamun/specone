# Integrations: cli

<!-- source: specone init, updated: 2026-12-11 -->

External services and APIs that `cli` talks to, and how.

## Services

- `specone init --tools codex` installs the spec skill under `.agents/skills/`; users invoke it as `$specone-spec` or select it from `/skills`. <!-- source: docs/install.md:141, updated: 2026-12-15 -->
- In Codex a plain feature request needs no command: the generated `AGENTS.md` routes it to `specone-spec`, answers questions and reviews without starting a feature, and sends bug reports to `specone-fix`. Routing relies on Codex following project instructions (CODEX-SIMPLE). <!-- source: plugin/cli/src/specone/templates/AGENTS.md:34, updated: 2026-12-18 -->
- The docs site `https://visieai.github.io/specone/` is built from `docs/` by `.github/workflows/docs.yml` (MkDocs Material, pinned with hashes in `docs/requirements.txt`): strict build on pull requests that touch the docs, deploy to GitHub Pages from `main`. Menu and exclusions live in `mkdocs.yml`; a link from a menu page out of `docs/` must be an absolute GitHub URL (DOCS-SITE). <!-- source: mkdocs.yml:1, updated: 2026-12-24 -->
- `make release-eval` (owner only, paid) runs `evals/agent/runner.py` with `--jobs 3 --keep-failed build/release-eval`. It removes `build/release-eval` after the dist build first (missing is fine; any other OSError exits 2 naming it), so the folder holds only this run's failed transcripts. The `### Evals` table is read by header name, so an added column (`Failed checks`) keeps old tables and `make release-check` working (RELEASE-EVAL-DEBUG). <!-- source: scripts/release_eval.py:342, updated: 2026-12-25 -->
