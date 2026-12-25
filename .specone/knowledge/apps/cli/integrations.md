# Integrations: cli

<!-- source: specone init, updated: 2026-12-11 -->

External services and APIs that `cli` talks to, and how.

## Services

- `specone init --tools codex` installs the spec skill under `.agents/skills/`; users invoke it as `$specone-spec` or select it from `/skills`. <!-- source: docs/install.md:141, updated: 2026-12-15 -->
- In Codex a plain feature request needs no command: the generated `AGENTS.md` routes it to `specone-spec`, answers questions and reviews without starting a feature, and sends bug reports to `specone-fix`. Routing relies on Codex following project instructions (CODEX-SIMPLE). <!-- source: plugin/cli/src/specone/templates/AGENTS.md:34, updated: 2026-12-18 -->
- The docs site `https://visieai.github.io/specone/` is built from `docs/` by `.github/workflows/docs.yml` (MkDocs Material, pinned with hashes in `docs/requirements.txt`): strict build on pull requests that touch the docs, deploy to GitHub Pages from `main`. Menu and exclusions live in `mkdocs.yml`; a link from a menu page out of `docs/` must be an absolute GitHub URL (DOCS-SITE). <!-- source: mkdocs.yml:1, updated: 2026-12-24 -->
- The team submodule is shallow in 3 steps (DIST-SIZE-AC05): `git clone --depth 1 -b dist <url> tools/specone`, then `git submodule add -b dist <url> tools/specone` on that clone, then `git config -f .gitmodules submodule.tools/specone.shallow true`. A single `git submodule add --depth 1 -b dist` exits 128 when the remote's default branch is `main`. A local folder needs a `file:///` URL and `-c protocol.file.allow=always`; tests build it with `Path.as_uri()`. <!-- source: docs/install.md:87, updated: 2026-12-25 -->
- `make dist` leaves `DROP_FILES` off `dist` (`plugin/cli/ARCHITECTURE.md`, `plugin/README.md`). `dist.py size` checks the dist tree against `DIST_MAX_FILES` = 185 and `DIST_MAX_KB` = 2250 and prints the change since the local `dist-v<prev>` tag, never fetching; `make release-check` runs it as `dist-size` (DIST-SIZE). <!-- source: scripts/dist.py:105, updated: 2026-12-25 -->
