---
id: UPDATE-NOTICE
title: specone tells the user when a newer release is out
status: active
owner: akmamun
app: cli
code: [plugin/cli/src/specone/context.py, plugin/cli/src/specone/update.py, docs/cli-json.md, docs/install.md, docs/schemas/next-1.schema.json, plugin/cli/ARCHITECTURE.md]
tests: []
depends_on: [CLI-CONTEXT, COMMAND-CONSISTENCY]
last_reviewed: 2026-12-29
---

# specone tells the user when a newer release is out

## Purpose

Users stay on an old specone because nothing tells them a new release exists. `specone next` (and so status and the end of every spec run) should say so in one short line, with the update command that fits how specone was installed, without slowing down or breaking anything when offline.

## Requirements

- When a newer specone release is published, the system shall show one notice line with the new version and the update command for this install.
- When the network is slow or down, the system shall behave as before and show no newer release.
- When the check has failed on 3 or more days with no success in between, the system shall say so in one line, on at most one day a week.
- When the user or CI turns the check off, the system shall not contact the network.

## Glossary

- **Install type**: how the running specone was installed: the Claude Code plugin, a project copy run through `.specone/bin/specone`, or a uv/pipx tool.
- **Notice**: the one line that names the newer release and how to update.
- **Failed day**: a date (UTC) with at least one failed check. Days without a check do not count and do not reset the count.
- **Cause**: why the last check failed, as one of four fixed words (AC05).

## Acceptance criteria

### UPDATE-NOTICE-AC01: Check GitHub at most once a day, sooner after a failure

- **Given** the check is on (AC02) and `specone next` runs (text or `--json`)
- **When** the cache has an answer younger than 24 hours, or a failed check younger than 4 hours
- **Then** the cache is used and no request is made
- **And** otherwise, specone makes one request with a 2-second timeout that carries no project, user or path data, and stores the result and the time in the cache; a failed request (no network, timeout, HTTP error, bad JSON) also stores the time with no version, so the next request comes no sooner than 4 hours later
- **And** any failure, also an unwritable or unreadable cache, shows no notice, prints nothing extra (except the line of AC05) and changes no exit code and no other field

### UPDATE-NOTICE-AC02: The user or CI can turn it off

- **Given** `SPECONE_NO_UPDATE_CHECK` set to a non-empty value other than `0`, or `CI` set to a non-empty value other than `false`, or `[updates] check = false` in `.specone/config.toml` (any one turns it off)
- **When** `specone next` runs
- **Then** no request is made, no cache is read or written, and `update` is null
- **And** only `specone next` checks: the guard hook, `specone context` and every other command never make this request, except `specone upgrade`, which the user runs and which these settings do not stop (UPGRADE-CMD)

### UPDATE-NOTICE-AC03: One notice line; the next step is unchanged

- **Given** the latest release tag `vX.Y.Z` is a higher version than the running specone, both compared as three numbers
- **When** `specone next` runs
- **Then** its JSON has `update` = `{"current", "latest", "text"}`, and its text output shows `text` as one line directly above the next step, or directly above the `skills_outdated` line when that is set (SKILLS-STALE-AC01); `action`, `command`, `cli_command`, `owner_command` and `reason` are unchanged
- **And** apart from AC05, `update` is null when the latest tag is equal or lower, when either version is not three numbers (a `-rc` tag or a dev build), or when the cache is unreadable or dated in the future (such a cache counts as missing)
- **And** status and the spec skill's Finish show `update.text` as the line directly before the `Next:` line when it is set (directly before the `skills_outdated` line when that is set, SKILLS-STALE-AC01), and the `Next:` line stays the real next step; help lists commands only and does not run `specone next` (WAIVE-ONE-AC06)

### UPDATE-NOTICE-AC04: The notice names `specone upgrade`

- **Given** a newer release `<new>`
- **When** the notice is built
- **Then** `text` is `specone <new> is out (you have <current>). Update: <how>`, with `<how>` for the running install:
  - project copy, or a plugin (found the way `specone init` finds it) that the project's `.specone/bin/specone` runs: `` `.specone/bin/specone upgrade` ``;
  - plugin without such a launcher (no `specone` command to type): `` `claude plugin marketplace update specone`, then `claude plugin update specone@specone` (`--scope project` for a project install), restart, then `/specone:init` (docs/install.md) ``;
  - else (uv, pipx or any other): `` `specone upgrade` ``

### UPDATE-NOTICE-AC05: Repeated failures are shown

- **Given** the check is on and the latest check failed
- **When** `specone next` runs, the check has failed on 3 or more days with no success in between, and this line was not shown on one of the 6 days before today (UTC)
- **Then** `update` is `{"current", "latest", "text", "check_failed"}`: `latest` is the running version, `check_failed` is the cause, and `text` is `specone could not check for updates (<words>). Fix it: https://visieai.github.io/specone/install/#update-check-fails or turn it off: SPECONE_NO_UPDATE_CHECK=1`
- **And** it takes the place of the update line (AC03), in the text output and in the skills that show `update.text`; the day it is first shown, every `specone next` shows it
- **And** the cause and its words are one of: `certificate` (`certificate problem`: the server's certificate could not be checked), `network` (`network problem`: no connection, no name lookup or a timeout), `github-limit` (`GitHub limit`: HTTP 403 or 429), `other` (`other problem`: anything else); no raw error text is shown or stored
- **And** a successful check sets the failed days to 0, and the line is gone
- **And** a cache file from an older specone is still read, with 0 failed days; a failure field that is missing, malformed or dated in the future counts as not set

## Constraints and non-goals

- The request is `GET https://api.github.com/repos/visieai/specone/releases/latest` with only the header `User-Agent: specone/<version>`.
- The cache is `specone/latest-release.json` in the user cache folder (`$XDG_CACHE_HOME`, else `~/.cache`; `%LOCALAPPDATA%` on Windows), written atomically (temp file, then rename); a partial file counts as missing.
- `update` is always present in `specone.next/1` (an object or null) and is added to docs/schemas/next-1.schema.json; docs/cli-json.md, docs/install.md and README name the notice and how to turn it off.
- AC05 adds only the optional field `check_failed` to `update` in that schema; `latest` stays a required string. So a reader that compares `latest` with `current` sees no newer release.
- No skill text changes: status and the spec skill's Finish already show `update.text` when `update` is set.
- The line shows for one whole day, not once: a skill calls `specone next` several times in one run, and only the last call's line reaches the user. If that day cannot be stored, the line is not shown.
- The cache keeps `checked_at` and `latest` as they are, so an older specone still reads it. New fields hold the number of failed days, the last failed day, the cause and the day the line was last shown.
- docs/install.md gets a section "Update check fails" (anchor `update-check-fails`). For macOS with Python from python.org it says to run `Install Certificates.command` in the `/Applications/Python 3.x` folder. It also covers a company proxy, no network and the off switch.
- AC04 reads only the project's launcher to choose, never Claude Code's settings. The commands per install type move to UPGRADE-CMD; the plugin and the submodule are found as today, and `specone upgrade` uses the same code. Both specs ship in the same release.
- Amends INSTALL-DIST-AC03: the plugin notice names `specone upgrade`, and the pinned-install commands move to `specone upgrade` and docs/install.md.
- Standard library only (`urllib.request`, `json`); no new dependency.
- Non-goal: updating anything automatically.
- Non-goal: keeping the last known newer release after a failed check.
- Non-goal: other skills (implement, fix, review, done) do not show the notice.
- Non-goal: checking in hooks or on every command.

## History

- 2026-12-22: Created (owner: check GitHub once a day, show in next and help, per-install command; in v0.31).
- 2026-12-22: AC04 amended (final check): plugin found as init finds it, `#dist` installs update with `claude plugin update`, the submodule path comes from .gitmodules and init runs through the launcher.
- 2026-12-22: Done (full lane); change note changes/2026-12-22-update-notice.md.
- 2026-12-23: UPDATE-NOTICE-AC03 amended: help no longer shows the notice, since it lists commands only (WAIVE-ONE-AC06).
- 2026-12-23: UPDATE-NOTICE-AC03 amended: v0.32 next-step check (2026-12-23): AC follows WAIVE-ONE; owner re-approval
- 2026-12-24: Done (full lane); change note changes/2026-12-24-update-notice.md.
- 2026-12-25: Amended by INSTALL-DIST: UPDATE-NOTICE-AC04 amended: INSTALL-DIST: the plugin update notice gives `claude plugin marketplace update specone`, then `claude plugin update specone@specone` (`--scope project` for a project install), with the way off a pinned `#dist-v...` install (INSTALL-DIST-AC03, approved by the owner)
- 2026-12-25: Done (full lane), amended AC04 (INSTALL-DIST); change note changes/2026-12-25-update-notice.md.
- 2026-12-25: Amended by SKILLS-STALE: UPDATE-NOTICE-AC03: when `skills_outdated` is set, its line goes between the notice line and the next step (text output) or the `Next:` line (status, spec Finish). AC text unchanged.
- 2026-12-26: Amended by SKILLS-STALE: UPDATE-NOTICE-AC03 amended: review fix F3: AC03 names where the update line goes when the skills_outdated line (SKILLS-STALE-AC01) is also shown; the code already does this
- 2026-12-26: Done (full lane); change note changes/2026-12-26-update-notice.md.
- 2026-12-29: UPDATE-NOTICE-AC01, UPDATE-NOTICE-AC02, UPDATE-NOTICE-AC03, UPDATE-NOTICE-AC04, UPDATE-NOTICE-AC05 amended: v0.34: a check that fails on 3 days is shown in one line with its cause (new AC05), a failed check is retried after 4 hours, and the notice names specone upgrade (UPGRADE-CMD)
- 2026-12-29: Done (full lane); change note changes/2026-12-29-update-notice.md.
