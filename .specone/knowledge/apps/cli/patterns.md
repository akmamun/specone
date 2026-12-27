# Patterns (cli)

## How we read git output as text

- Use: `plugin/cli/src/specone/secrets.py:1120` (`git_text`: decoded, stripped; None when there is no root, git is missing, fails, times out or prints nothing)
- Helper: add `or ""` where empty text is wanted; `-z` listings stay on raw `secrets.git`
- Paths: `plugin/cli/src/specone/secrets.py`

## How we pick a spec's base and diff

- Use: `plugin/cli/src/specone/branch.py:104` (`branch_start`: a valid recorded `branch_base`, else the merge base with `main`/`master`, or `origin/<name>` when the local one is a strict ancestor; refs are only read, never fetched)
- Helper: lane count, review scope, task commits and `map --fill` all call `branch_start`; `findings scope` (`plugin/cli/src/specone/findings.py:2188`) adds `--base`, the last review and `--full`; `secret_renames` (`context.py`) keeps secret renames out. Agents never build review diffs with `git diff`
- Paths: `plugin/cli/src/specone/branch.py`, `plugin/cli/src/specone/findings.py`

## How we find a spec's own commits and their files

- Use: `plugin/cli/src/specone/branch.py:63` (`commit_files`: one `git log -z --name-only --no-renames --relative` parse giving (is a merge, subject, files) per commit, or None when git fails)
- Helper: `scope_re` is the one Conventional Commits scope regex; `map._own_files` takes the non-merge commits scoped `(<id>)`, else the first-parent ones. Never parse `git log` or inline the regex again
- Paths: `plugin/cli/src/specone/branch.py`, `plugin/cli/src/specone/map.py`, `plugin/cli/src/specone/findings.py`

## How we check for uncommitted feature files

- Use: `plugin/cli/src/specone/workflow.py:1962` (`dirty_feature_files`)
- Helper: wraps `uncommitted_files`; returns `[DIRTY_UNKNOWN]` or `[DIRTY_OTHER_TREE]`, never an empty list, when git state cannot be read; None only outside git. Other specs' record files are left out (`_record_file`)
- Paths: `plugin/cli/src/specone/workflow.py`, `plugin/cli/src/specone/context.py`

## How we call an external program and fake it in tests

- Use: `plugin/cli/src/specone/approval.py:87` (`_Gh`: argv list, no shell; parses each `--paginate` page with `_json_values`, else refuses `gh_bad_output`)
- Helper: `find_program` (PATH only) and `run_quietly` in `secrets.py`; tests put `FakeGh` (`plugin/cli/tests/test_spec_pr_sync.py:99`, a `gh` wrapper, `gh.cmd` on Windows) first on PATH and use `route` and `calls`
- Paths: `plugin/cli/src/specone/approval.py`, `plugin/cli/src/specone/secrets.py`, `plugin/cli/tests/test_spec_pr_sync.py`

## How we read an app's check command

- Use: `plugin/cli/src/specone/workflow.py:447` (`app_check`)
- Helper: `spec_test_in_check` (`plugin/cli/src/specone/project.py:223`): true when `check` is set and the spec's `test` equals the app's `test` after trimming; then the done gate leaves the spec `test` out
- Paths: `plugin/cli/src/specone/workflow.py`, `plugin/cli/src/specone/project.py`

## How a validate check reads a spec's state

- Use: `plugin/cli/src/specone/validate.py:180` (`CheckContext` and its `ReadCache` read `state.json` once per call; a cached `SpeconeError` is raised again, so catch it as `load_state` callers do)
- Helper: pass `spec=` to `load_state`, `state_path` or `record_file` when the spec is loaded; never call `load_state` in a check
- Paths: `plugin/cli/src/specone/validate.py`, `plugin/cli/src/specone/state.py`

## How validate checks read each file once

- Use: `plugin/cli/src/specone/trace.py:679` (`context_scan`: one `scan_tests` per `check_syntax` flag, cached in `ctx.cache`)
- Helper: `ReadCache` holds `project_files` (`plugin/cli/src/specone/validate.py:140`), walked once; `file_tokens(..., text=)` counts text already read; `ReadCounter` in `test_fast_status.py` proves it. No `lru_cache` or module maps
- Paths: `plugin/cli/src/specone/trace.py`, `plugin/cli/src/specone/validate.py`, `plugin/cli/tests/test_fast_status.py`

## How we check that a path is inside a folder

- Use: `plugin/cli/src/specone/trace.py:641` (`any(parts[:n] in prefixes for n in lengths)`)
- Helper: build the `_not_tests_prefixes` set and lengths once, outside the file loop
- Paths: `plugin/cli/src/specone/trace.py`

## How checks and guards load, and only their modules

- Use: `plugin/cli/src/specone/command.py:179` (`modules_calling` finds providers by source search; `import_command_modules` imports all in name order)
- Helper: never rely on the CLI having imported a provider; `check_command` in `plugin/cli/tests/test_fast_start.py` compares lazy and eager loads
- Paths: `plugin/cli/src/specone/command.py`, `plugin/cli/src/specone/validate.py`, `plugin/cli/tests/test_fast_start.py`

## How validate quotes spec text and finds codes

- Use: `plugin/cli/src/specone/validate.py:585` (`quote`: `escape` plus a 200-character cut)
- Helper: docs tests read codes with `ast` from `Refusal`, `_refuse`, `Issue` and friends (`plugin/cli/tests/test_cli_core.py:442`), never a hand list
- Paths: `plugin/cli/src/specone/validate.py`, `plugin/cli/tests/test_cli_core.py`

## How a multi-step state move stays all or nothing

- Use: `plugin/cli/src/specone/amend.py:113` (each step checked with `allowed_moves` on a copy, then `review_ready_guard`, before any `apply_move`)
- Helper: amend passes the raw note to every move, so a `fix:` note keeps `is_fix` and the `fix/` branch
- Paths: `plugin/cli/src/specone/amend.py`, `plugin/cli/src/specone/state.py`

## How a state guard refuses

- Use: `plugin/cli/src/specone/approval.py:32` (`PrRefusedError` carries a `Refusal`; the command returns it, exit 1, never `specone.error/1`)
- Helper: `review_ready_guard` (`plugin/cli/src/specone/workflow.py:1144`) refuses on spec text errors, never on `_STATE_ERRORS`
- Paths: `plugin/cli/src/specone/approval.py`, `plugin/cli/src/specone/approve.py`, `plugin/cli/src/specone/workflow.py`

## What the approval covers

- Use: `plugin/cli/src/specone/approve.py:344` (`test_field_hashes` of the `test`/`tests` front matter)
- Helper: `not_proof_file` makes `config.toml` a feature file; `implementing_start` keeps the round across `LANE_SWITCH_NOTE`; state-file commits are checked with `COMMIT_RE`; releases tag only commits on main (`dist.py check-main`)
- Paths: `plugin/cli/src/specone/approve.py`, `plugin/cli/src/specone/tools.py`, `plugin/cli/src/specone/workflow.py`

## How to show the approve command

- Use: `plugin/cli/src/specone/state.py:202` (`approve_hint`: the command plus the `--by` note)
- Helper: `reapprove_hint` in `approve.py`; never hand-write `specone approve <ID>` text. Skills show the slash command in the plugin, `! <launcher> ...` with copied Claude Code skills, and the bare command in other tools
- Paths: `plugin/cli/src/specone/state.py`, `plugin/cli/src/specone/approve.py`

## How runs are matched to a command

- Use: `plugin/cli/src/specone/workflow.py:2876` (`command_sha256` of the raw command, stored beside the masked text)
- Helper: `same_command`, `same_run`, `run_key`, `green_runs`, `configured_tests`; a bad hash never matches; `masked_mismatch` only adds a hint. Never compare `run["command"]` strings
- Paths: `plugin/cli/src/specone/workflow.py`

## How a test run is recorded and counted

- Use: `plugin/cli/src/specone/workflow.py:2786` (`_run_lock_path`: one OS lock per commit, command and folder via `locked`, held until the run record is written)
- Helper: a shell "not found" counts only with a non-zero exit and no `RUNNER_SUMMARY_RE` line; `failed_verify_stays` counts verify rounds; `Claims.move` follows `specone branch`; `ignored_loaders` lists git-ignored files a test runner loads
- Paths: `plugin/cli/src/specone/workflow.py`, `plugin/cli/src/specone/state.py`, `plugin/cli/src/specone/claims.py`

## How testrun times out and stops a whole run

- Use: `plugin/cli/src/specone/workflow.py:2150` (`_execute` starts a session marked `SPECONE_TESTRUN_<hex>`; at the timeout `_kill_group` kills it and what `_run_processes` finds)
- Helper: time runs with `_run_clock` (counts sleep), never `time.monotonic`; keep `KILL_BUDGET_S` plus `OUTPUT_GRACE_S` under 10 s
- Paths: `plugin/cli/src/specone/workflow.py`, `plugin/cli/tests/test_testrun_timeout.py`

## How findings close and review rounds count

- Use: `plugin/cli/src/specone/findings.py:1714` (a finding closes only when its baseline changed; `baseline unknown` keeps it open; closure records `fixed_by`)
- Helper: the end review stores `ac_sha256`, so done's spec edits keep it current; the task-review guard counts task commits by committer date `%ct` (`plugin/cli/src/specone/workflow.py:381`), failing closed
- Paths: `plugin/cli/src/specone/findings.py`, `plugin/cli/src/specone/workflow.py`

## How a spec leaves implementing or is mapped

- Use: `plugin/cli/src/specone/state.py:954` (`no_behavior_change` waives only red/green and needs a green run; never `--force`)
- Helper: `map --fill` never writes an approved spec's `tests`; new files go to `tests_left_out` (`plugin/cli/src/specone/map.py:472`); `_safe_entry` turns a path with a character in `_UNSAFE_ENTRY` into its nearest safe folder
- Paths: `plugin/cli/src/specone/state.py`, `plugin/cli/src/specone/map.py`

## How JSON output carries fields and error codes

- Use: `plugin/cli/src/specone/findings.py:1750` (`_add` pops `same_as` before checks; `INPUT_FIELDS` leaves it out)
- Helper: a code goes first in the error text (`bad_same_as: ...`); a two-shape output uses `oneOf` (`schema_check.py`)
- Paths: `plugin/cli/src/specone/findings.py`, `plugin/cli/tests/schema_check.py`, `docs/schemas/testrun-1.schema.json`

## How a command over many specs reads records safely

- Use: `plugin/cli/src/specone/metrics.py:719` (a `SpeconeError` adds the spec to `unreadable`; the rest go on; exit 1)
- Helper: `read_text_bounded` (`secrets.py`) refuses links, FIFOs, secrets and files over 1 MB; name the file in each `SpeconeError`; `lost_state` tells a lost state file from a legacy spec
- Paths: `plugin/cli/src/specone/metrics.py`, `plugin/cli/src/specone/secrets.py`, `plugin/cli/src/specone/state.py`

## How a command picks its spec targets

- Use: `plugin/cli/src/specone/approve.py:883` (`_run_many`: usage checked once before any write, then each ID through the single-ID path; one bad ID never stops the rest)
- Helper: with no ID, `waiting_specs` picks one or refuses `no_spec_waiting`/`several_waiting`
- Paths: `plugin/cli/src/specone/approve.py`

## How the guard finds human-only commands

- Use: `plugin/cli/src/specone/guard.py:728` (`HUMAN_ONLY`; a new human-only command needs an entry)
- Helper: `_raw_human_only` (`RAW_KEYWORD`) and `_gh_review_approves` (skips `GH_VALUE_FLAGS` values) stay linear (CWE-407); the CLI sets `allow_abbrev` off
- Paths: `plugin/cli/src/specone/guard.py`, `plugin/cli/src/specone/cli.py`

## How the guard reads the CLI kept in a shell variable

- Use: `plugin/cli/src/specone/guard.py:1889` (`_human_only` reads the parts in order once; `_CliNames` keeps the CLI variables set so far, as a view over the outer call, never copied)
- Helper: each quoted substitution is checked against the names set by then; an unquoted heredoc body gets all the call's names (fail closed). A human-only word wins over `VARIABLE_CLI`. Keep it linear: test counted work, not wall time
- Paths: `plugin/cli/src/specone/guard.py`, `plugin/cli/tests/test_guard_gaps_two.py`

## How the guard tells prose heredocs from commands

- Use: `plugin/cli/src/specone/guard.py:479` (`_text_heredocs` drops a body only when every command is a `_text_reader`: bare `cat`, `tee`, `specone`, or `git`/`gh` with a `TEXT_SUBCOMMANDS` entry)
- Helper: a `$`, `!`, quoted program, path flag, CR or odd delimiter keeps the body checked; a secret name in a dropped body counts as a path (`PATH_NAME`). Before the git subcommand only `-C <dir>`, `GIT_PLAIN_FLAGS` and safe `--name=value` may come. Add a reader only with a bypass test
- Paths: `plugin/cli/src/specone/guard.py`, `plugin/cli/tests/test_e2e_fixes_guard.py`

## A refusal prints the step `specone next` text prints

- Use: `plugin/cli/src/specone/state.py:1424` (`refusal_step`: `you run: <owner_command>` only when it starts with `/`; else the plain `cli_command`, since `! <cmd>` is not a terminal command)
- Paths: `plugin/cli/src/specone/state.py`, `plugin/cli/tests/test_e2e_fixes_refusal.py`

## How the guard reads word forms and drive paths

- Use: `plugin/cli/src/specone/guard.py:945` (`_expand_words` with one budget per command; past it a specone command is too complex)
- Helper: limits `MAX_BRACE_WORDS`, `MAX_BRACE_STEPS`, `MAX_BRACE_MARKS`; `_ansi_c` decodes `$'...'`; `_cli_name` matches any case and `.exe`/`.cmd`; `_absolute`, `_join`, `_colon_pieces` handle drive paths, never `posixpath.isabs`
- Paths: `plugin/cli/src/specone/guard.py`

## How the guard checks a long command for secrets

- Use: `plugin/cli/src/specone/guard.py:287` (over `MAX_COMMAND` characters, split on white space with quotes removed, not `shlex`)
- Helper: each distinct word is checked once, with backslashes dropped and as `/`
- Paths: `plugin/cli/src/specone/guard.py`

## How owner-only commands run

- Use: `plugin/skills/approve/SKILL.md:19` (a `!` block runs `owner approve --exit-zero` with words in a quoted heredoc)
- Helper: `owner_only` (`scripts/dist.py:508`) keeps such skills out of portable copies; `owner` hands off to `.specone/bin/specone`, setting `SPECONE_OWNER_DELEGATED`, and runs itself on Windows or with no launcher
- Paths: `plugin/skills/approve/SKILL.md`, `scripts/dist.py`, `plugin/cli/src/specone/owner.py`

## How we hash a skill folder

- Use: `plugin/cli/src/specone/tools.py:604` (`_release_hashes`: SHA-256 per file, POSIX paths, never follows links)
- Helper: `load_releases` returns `{}` on bad input
- Paths: `plugin/cli/src/specone/tools.py`

## How we replace an installed folder and undo a failed swap

- Use: `plugin/cli/src/specone/tools.py:1174` (`_update`: stage in `tempfile.mkdtemp`, re-check hashes, `os.replace`, put the old copy back on failure)
- Helper: when the undo fails too, `_leftover_staging` makes it a conflict next run; build messages with `_restore_how`
- Paths: `plugin/cli/src/specone/tools.py`

## How we tell that skill copies are older than the CLI

- Use: `plugin/cli/src/specone/tools.py:1023` (`outdated_copies`: init's own `plan_tools` plan without `--replace-skills`; counts `update`/`remove`, and `copy`/`link` only where a `specone-*` entry already is)
- Helper: `skills_outdated` (`plugin/cli/src/specone/context.py:1924`) wraps it for `specone next` (None on a read error); add no version stamp, the release hash list knows each release
- Paths: `plugin/cli/src/specone/tools.py`, `plugin/cli/src/specone/context.py`, `plugin/cli/tests/test_skills_stale.py`

## How we check a tool's skill folders

- Use: `scripts/tool_check.py:47` (`DOCUMENTED`: per tool, its documented skill folders and docs URL)
- Helper: a tool added to `TOOL_NAMES` needs a `DOCUMENTED` entry; CI runs `make tool-check`
- Paths: `scripts/tool_check.py`, `plugin/cli/src/specone/tools.py`

## How a release and its skill list are built

- Use: `scripts/release.py:73` (`plan` builds every file in memory first, so a refusal writes nothing; never commits, tags or pushes)
- Helper: new places naming the tag go in `DOC_FILES`; `make skill-releases` regenerates `skill-releases.json`; release steps live in scripts like `slim_tag.sh`
- Paths: `scripts/release.py`, `scripts/slim_tag.sh`, `Makefile`

## How a maintainer check runs tools without the real HOME

- Use: `scripts/install_check.py:75` (`KEEP_ENV` allowlist; `Box` gives each path a fresh empty `HOME`)
- Helper: refuses when the temp folder is under the real `HOME`; tests patch `run` with `mock.patch.object`
- Paths: `scripts/install_check.py`, `plugin/cli/tests/test_install_check.py`

## How the update check stays off in tests

- Use: `plugin/cli/tests/__init__.py:25` (sets `SPECONE_NO_UPDATE_CHECK` by default)
- Helper: `update.py` also skips with `CI` or `[updates] check = false`; only `specone next` asks GitHub; `_fetch_within` (`plugin/cli/src/specone/update.py:132`) joins a daemon thread with `DEADLINE_S` (tests patch it)
- Paths: `plugin/cli/tests/__init__.py`, `plugin/cli/src/specone/update.py`

## How init detects apps and ecosystems

- Use: `plugin/cli/src/specone/stack/detect.py:288` (`detect_app` merges one `detect_<lang>` per ecosystem, such as `detect_go`)
- Helper: `find_apps` names apps; a new ecosystem also needs `is_marker` and its schema enum; report bad manifests, never raise
- Paths: `plugin/cli/src/specone/stack/detect.py`, `plugin/cli/src/specone/stack/apps.py`, `plugin/cli/src/specone/stack/go.py`

## How init writes into user files and workflows

- Use: `plugin/cli/src/specone/init.py:1482` (`_workflow_file`: renders a template, never changes an existing file, warns `_exists` or `_outdated`)
- Helper: `write_claude_md` uses `O_EXCL` or `os.replace`; `PROMPT_SUGGESTION_KEY` is added only when absent; tests read workflows with `blocks`. A workflow that installs specone first installs the hash-pinned build backend, written by a quoted heredoc copied from `review/build-requirements.txt`, then specone with `--no-build-isolation --no-deps`; a test keeps the copy equal (SECURITY-CLAIMS-AC04)
- Paths: `plugin/cli/src/specone/init.py`, `plugin/cli/tests/test_scheduled_audit.py`, `plugin/cli/tests/test_security_claims.py`

## How init warns about unread settings

- Use: `plugin/cli/src/specone/init.py:547` (`_UNREAD_SETTINGS` table; add a row to flag a key)
- Helper: `_unread_settings` skips init's own `DEFAULT_CODE_REVIEWER`; configs are warned, never rewritten
- Paths: `plugin/cli/src/specone/init.py`

## How init shows per-tool guidance

- Use: `plugin/cli/src/specone/init.py:1963` (`_prompt_guidance`: one entry per selected tool, in JSON and text, also with `--dry-run`)
- Helper: it only informs; no tool setting is written
- Paths: `plugin/cli/src/specone/init.py`

## How we walk a lockfile's tree

- Use: `plugin/cli/src/specone/stack/locks.py:631` (`_walk`: one bounded walk, stops at `LOCK_TREE_MAX_EDGES`)
- Helper: a new format adds a children/key pair to `transitive_packages`; `_trees` turns errors into `lock_tree_unreadable`; Go uses `go_graph_via` with `GO_GRAPH_ENV`
- Paths: `plugin/cli/src/specone/stack/locks.py`, `plugin/cli/src/specone/audit.py`

## How the audit keeps private packages out of OSV

- Use: `plugin/cli/src/specone/stack/locks.py:426` (`private_entries` gives walk and direct keys to skip)
- Helper: `public_hosts` and `go_private` refuse a bad config before detection
- Paths: `plugin/cli/src/specone/stack/locks.py`, `plugin/cli/src/specone/audit.py`

## How we add a deterministic audit check

- Use: `plugin/cli/src/specone/audit_checks.py:511` (`run_checks`: one `list_project` listing, secret names never opened, one bounded read per file shared by the value scan and the workflow rules, findings unique by check ID)
- Helper: `finding()` builds each item; `audit.run` (`plugin/cli/src/specone/audit.py:2948`) runs it in a worker thread during the OSV lookup, sorts with `LEVELS`, and `check_finding` / `mark_checks_waived` give SARIF and waivers. Check IDs match `CHECK_ID_RE`
- Paths: `plugin/cli/src/specone/audit_checks.py`, `plugin/cli/src/specone/audit.py`

## How we search for secret values fast

- Use: `plugin/cli/src/specone/audit_checks.py:206` (`find_values`: each `secrets.SECRET_VALUE_KINDS` pattern searched on its own, leading `\b` and class checked by hand, leftmost non-overlapping, as the joined `SECRET_VALUE_RE` would)
- Helper: add a new secret format to `SECRET_VALUE_KINDS` (`plugin/cli/src/specone/secrets.py:160`) only; never run the joined regex over whole files (19 s on this repo). `open_spy` (`plugin/cli/tests/test_audit_safe_install.py:184`) patches `SCAN_CAP` to 0 to prove a file is never opened
- Paths: `plugin/cli/src/specone/audit_checks.py`, `plugin/cli/src/specone/secrets.py`, `plugin/cli/tests/test_audit_safe_install.py`, `plugin/cli/tests/test_more_lockfiles.py`

## How we add a security problem class

- Use: `scripts/security_bench.py:142` (`class_of`: maps a finding by CWE first, then by the first class whose `slug` regex matches, so a broad slug regex such as `log` goes after narrower ones)
- Helper: a class needs a checklist line in `plugin/agents/reviewer-security.md` (then `make skills`), an entry in `evals/security-bench/ground-truth-more.json` and one seed under `evals/seeds/security-bench-more/app/` listed in `planted`
- Paths: `plugin/agents/reviewer-security.md`, `evals/security-bench/ground-truth-more.json`, `scripts/security_bench.py`

## How audit text names skills

- Use: `plugin/cli/src/specone/audit.py:2737` (`next_step` names skills with `skill_ref` and the worst fixable advisory)
- Helper: the `--issue` "How to fix" section uses fixed skill names; `/specone:security` sends testable findings to the fix flow, and the report says `Fixed by <SPEC-ID>-ACnn`
- Paths: `plugin/cli/src/specone/audit.py`, `plugin/skills/security/SKILL.md`

## How we write skill text

- Use: `plugin/cli/tests/test_fix_batch_two.py:191` (`split_spans` fails a code span split across lines)
- Helper: rare text goes in part files read by `with_parts`; name agent files as `${CLAUDE_PLUGIN_ROOT}/agents/<file>` so `render_portable` ships them
- Paths: `plugin/cli/tests/test_fix_batch_two.py`, `plugin/cli/tests/flow_support.py`, `plugin/cli/src/specone/tools.py`

## How a skill ends with one command

- Use: `plugin/skills/spec/SKILL.md:241` (end every reply with exactly one `Next:` line)
- Helper: `closing_rule` checks all copies; `PORTABLE_RULE` rewrites skill names per tool; `human_step` decides `run:`
- Paths: `plugin/skills/spec/SKILL.md`, `plugin/cli/tests/test_next_hint.py`, `plugin/cli/src/specone/tools.py`

## How we test a text rule in every skill copy

- Use: `plugin/cli/tests/test_skill_review.py:1252` (`SKILL_COPIES` and `REVIEWER_COPIES`; one subTest per copy)
- Helper: `review_step` takes the step text
- Paths: `plugin/cli/tests/test_skill_review.py`

## How a step gets only its knowledge and patterns

- Use: `plugin/cli/src/specone/context.py:97` (`ROLE_KNOWLEDGE`: role to files kept; `--role` choices)
- Helper: `is_patterns_file` keeps pattern files out of knowledge rows; a new role also needs its schema enum
- Paths: `plugin/cli/src/specone/context.py`, `plugin/cli/src/specone/knowledge.py`

## How doc examples come from a recorded run

- Use: `plugin/cli/tests/test_docs_site_more.py:154` (`fenced_blocks`: a CLI output block's first line names a `docs/examples/` file; every other line must be in it, so docs never show made-up output)
- Helper: `link_problems` in `test_docs_site.py` checks links and anchors
- Paths: `plugin/cli/tests/test_docs_site_more.py`, `plugin/cli/tests/test_docs_site.py`

## How the architecture docs are checked against the code

- Use: `plugin/cli/tests/test_arch_docs.py:141` (`imports` reads imports with `ast`; an in-function import that points up the module table must be listed)
- Helper: `refusal_codes`, `commands`, `callers` and `StateMachineTest.moves` read the code, never a hand list; a new module, command, refusal or move updates `ARCHITECTURE.md` and `docs/cli-json.md` in the same change
- Paths: `plugin/cli/tests/test_arch_docs.py`, `plugin/cli/ARCHITECTURE.md`, `review/ARCHITECTURE.md`

## How we update the vendored mermaid script

- Use: `docs/assets/mermaid-SOURCE.txt:13` (download the tarball, check its dist.integrity, copy, rename)
- Helper: update version and SHA-256 in `mermaid-SOURCE.txt`, `mkdocs.yml` and `test_arch_docs.py`
- Paths: `docs/assets/mermaid-SOURCE.txt`, `mkdocs.yml`, `plugin/cli/tests/test_arch_docs.py`

## How we test a plugin mod's JavaScript without a JS dependency

- Use: `plugin/cli/tests/test_next_suggest_mod.py:36` (`LINE` reads the mod's `NEXT_LINE` regex source; the test compiles it with Python `re`)
- Helper: each regex is one `const NAME = /<source>/` line, no flags, valid in both; the mod uses only the mods API, each hook catches its errors, and `plugin/hooks/hooks.json` lists it under `modules`
- Paths: `plugin/hooks/next-suggest.js`, `plugin/cli/tests/test_next_suggest_mod.py`

## How code runs on Windows and macOS

- Use: `plugin/cli/src/specone/workflow.py:1714` (`newline="\n"` on text writes)
- Helper: read each pipe in a thread, not `selectors`; kill a test's tree with `taskkill /T`; never `os.execv` on Windows
- Paths: `plugin/cli/src/specone/workflow.py`

## How a frontend app without a test runner is handled

- Use: `plugin/cli/src/specone/stack/detect.py:350` (`ui_test_runner_missing` for a `frontend-web` app)
- Helper: init and spec ask once and install nothing without a yes
- Paths: `plugin/cli/src/specone/stack/detect.py`

## How a CI job skips on a pull request and fails closed

- Use: `.github/workflows/ci.yml:157` (no job-level `if:`; each step has `github.event_name != 'pull_request'`, so the required check still reports)
- Helper: `os-tests` macOS steps skip on PRs and the queue, so wait for the main push run before a tag; tests use `RUNS_ON` and `OS_STEP_IF`
- Paths: `.github/workflows/ci.yml`, `plugin/cli/tests/test_ci_queue_macos.py`, `plugin/cli/tests/test_ci_hygiene.py`

## How CI stays fast

- Use: `scripts/par_tests.py:141` (`work_list`: one queue, biggest module first, across projects)
- Helper: Windows shards add `--jobs 8`; `cache-warm.yml` fills the pip cache on main, matching `ci.yml`
- Paths: `scripts/par_tests.py`, `.github/workflows/ci.yml`, `.github/workflows/cache-warm.yml`

## How a test loads a repo script or CI job

- Use: `plugin/cli/tests/test_test_fast.py:58` (`load` imports `scripts/<name>.py` by file)
- Helper: `job_block` and `steps` in `test_ci_tool_check.py` read YAML as text, no dependency
- Paths: `plugin/cli/tests/test_test_fast.py`, `plugin/cli/tests/test_ci_tool_check.py`

## How tests share helpers, fixtures and status rows

- Use: `plugin/cli/tests/test_hardening_batch.py:211` (`ReviewHelpers`: helpers, no `test_` methods)
- Helper: slow classes build once in `setUpClass`; `status_rows` reads `status --json`; spec helpers such as `app_for` live in `project.py`
- Paths: `plugin/cli/tests/test_hardening_batch.py`, `plugin/cli/tests/flow_support.py`, `plugin/cli/src/specone/project.py`

## How tests stay free of leaks and unknown ACs

- Use: `plugin/cli/tests/test_audit.py:51` (`SAMPLE_AC` built from parts)
- Helper: `strict_tests.py` fails a test on a `ResourceWarning`; `scan_tests` drops a repeated AC inside one test
- Paths: `plugin/cli/tests/test_audit.py`, `scripts/strict_tests.py`, `plugin/cli/src/specone/trace.py`

## How a test runs coverage in a subprocess

- Use: `plugin/cli/tests/test_guard_coverage.py:310` (drop inherited `COVERAGE_` vars; set `COVERAGE_RCFILE` and `COVERAGE_FILE` absolute)
- Helper: run `coverage run`, then `combine -q`; no `.coverage.*` file may be left
- Paths: `plugin/cli/tests/test_guard_coverage.py`

## How make check and the commit hook run

- Use: `Makefile:92` (`check_jobs.py` runs jobs at once, failing logs last)
- Helper: `make setup` runs `install_hook.py` (rerun after a hook change; keeps another `core.hooksPath`); `dup_check.py` only warns
- Paths: `Makefile`, `scripts/check_jobs.py`, `scripts/install_hook.py`, `scripts/dup_check.py`

## How CLI output shows repo names and values

- Use: `plugin/cli/src/specone/validate.py:610` (`shell_arg`: an app name as is, else quoted and escaped)
- Helper: `escape` each item, never a joined list with `quote`
- Paths: `plugin/cli/src/specone/validate.py`, `plugin/cli/src/specone/stack/cmd.py`

## How the doc check reads user docs

<!-- source: plugin/cli/tests/test_docs_plain.py:184, updated: 2026-12-26 -->
- Use: `plugin/cli/tests/test_docs_plain.py:184` (`phrase_problems`: filler words, British spelling and em dashes, one `<file>:<line>: <phrase> -> <form to use>` line each)
- Helper: it checks `ROOT_FILES` plus the mkdocs nav (`checked_files`); a sentence over 40 words fails unless `pinned`
- Paths: `plugin/cli/tests/test_docs_plain.py`, `CONTRIBUTING.md`

## How a clean run holds and frees its checkout lock

- Use: `plugin/cli/src/specone/checkout.py:116` (`_own_lock`: the run's OS lock on `<git common dir>/specone/clean-runs/<name>.lock` via `state.locked(wait=False)`; a lock it cannot take falls back at once, no retry)
- Helper: `_drop_lock` deletes the file while locked (Windows: release first); `_remove_killed` sweeps free `specone-run-*` checkouts; an unremoved checkout keeps its lock in `_KEPT_LOCKS`. Never use a pid file
- Paths: `plugin/cli/src/specone/checkout.py`, `plugin/cli/src/specone/state.py`

## How a test stays portable to Windows

<!-- source: plugin/cli/tests/test_agent_loop_lock.py:58, updated: 2026-12-27 -->
- Use: `plugin/cli/tests/test_agent_loop_lock.py:58` (a multi-line program goes to a file, run as `python <file>`, since `cmd.exe` cannot carry a multi-line `python -c`)
- Helper: a fake home sets both `HOME` and `USERPROFILE` (`plugin/cli/tests/test_install_check.py:164`); release an in-process lock in `addCleanup` before the temp folder goes (`plugin/cli/tests/test_clean_run.py:338`)
- Paths: `plugin/cli/tests/test_agent_loop_lock.py`, `plugin/cli/tests/test_install_check.py`, `plugin/cli/tests/test_clean_run.py`

## How a test drives a red or green run

<!-- source: plugin/cli/src/specone/workflow.py:2674, updated: 2026-12-27 -->
- Use: `plugin/cli/src/specone/workflow.py:2674` (`testrun --phase red|green` refuses outside `implementing`, E2E-FIXES-AC07; the payload then has no `run`)
- Helper: put the sample spec in `implementing` first: `write_state` (`plugin/cli/tests/flow_support.py:157`); a test outside the CLI test package writes the same default state file itself (`evals/mass/tests/test_go_fixture.py:190`)
- Paths: `plugin/cli/src/specone/workflow.py`, `plugin/cli/tests/flow_support.py`, `evals/mass/tests/test_go_fixture.py`

## How skills share one file across a skill tree

<!-- source: plugin/cli/src/specone/tools.py:562, updated: 2026-12-27 -->
- Use: `plugin/cli/src/specone/tools.py:562` (`_sibling_links`: `SKILL_FILE_RE` turns `${CLAUDE_PLUGIN_ROOT}/skills/<skill>/<f>` into `../specone-<skill>/<f>`; `SIBLING_CODE_RE` makes a code-span mention a Markdown link)
- Helper: keep one copy (the question rules: `plugin/skills/spec/questions.md`) and name it in code form, never as a `]( ... )` link; the copies resolve because init writes every `specone-*` copy side by side. `refs`/`resolve` (`plugin/cli/tests/test_questions_once.py:78`) check that every reference in both trees resolves
- Paths: `plugin/cli/src/specone/tools.py`, `plugin/skills/spec/questions.md`, `plugin/cli/tests/test_questions_once.py`

## How init plans and writes Codex roles

<!-- source: plugin/cli/src/specone/codex_agents.py:91, updated: 2026-12-27 -->
- Use: `plugin/cli/src/specone/codex_agents.py:91` (`plan`: seven `.codex/agents/specone-<role>.toml` files from the portable `references/<role>.md`; a differing file, a taken name or a missing reference is `not_added`)
- Helper: `unsafe_directory` (`plugin/cli/src/specone/codex_agents.py:74`) is the one real-folder check, also for hook folders (`_unsafe_hook_folder`, `plugin/cli/src/specone/init.py:1156`); `apply_plan` checks again (`plugin/cli/src/specone/init.py:1793`)
- Paths: `plugin/cli/src/specone/codex_agents.py`, `plugin/cli/src/specone/init.py`, `plugin/cli/tests/test_codex_agents.py`

## How the guard hooks into Codex, Copilot CLI and Gemini CLI

<!-- source: plugin/cli/src/specone/guard.py:3055, updated: 2026-12-27 -->
- Use: `plugin/cli/src/specone/guard.py:3055` (`host_payload` maps the payload through `HOST_SHELLS` to Claude Code's shape, so every check runs unchanged; `host_deny` (`plugin/cli/src/specone/guard.py:3081`) writes the tool's deny form; `cli.py` calls `hook_main` before the parser)
- Helper: `guard_hook_file` (`plugin/cli/src/specone/init.py:1164`) adds one entry, keeps other hooks, and on bad JSON or a linked folder warns `guard_hook_not_added` instead of writing. A new host needs `HOSTS`, `HOST_SHELLS`, a `host_deny` branch and a hook entry
- Paths: `plugin/cli/src/specone/guard.py`, `plugin/cli/src/specone/init.py`, `plugin/cli/tests/test_owner_input_guard.py`
