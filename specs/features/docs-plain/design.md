# Design: Plain, consistent user docs, checked in make check (DOCS-PLAIN)

## Host plan

None.

## Approach

One new stdlib `unittest` file, `plugin/cli/tests/test_docs_plain.py`, which
`make test` runs, so it is part of `make check` (coverage job). It holds:
a prose extractor (AC02 rules), the filler and British word check, the
sentence rule (AC04), the fact-home checks (AC03) and the heading and
link-target check against a baseline commit (AC04). Then the docs are
rewritten page by page in the order of the Tasks list, keeping every pinned
phrase. Reuse the plain-text helpers already in the doc tests (`REPO`,
`read`, `nav`, `anchors`, `link_problems` in
`plugin/cli/tests/test_docs_site.py`; `FENCE`, `link_targets` in
`plugin/cli/tests/test_smoke_docs.py`), no Markdown library.

Rejected: Vale or write-good (new dependency, spec says no); a separate
`scripts/doc_check.py` make target (would need a new `check_jobs.py` job;
a test is enough and already fails `make check`); a readability score
library (dependency).

Risks: (1) about 96 test files read README/CONTRIBUTING/docs, 45 pin text:
a rewrite can break a pinned phrase; the skip list and a full `make test`
after each page catch it. (2) The baseline commit for the AC04 heading test
must be taken after NEXT-SUGGEST, ARCH-DOCS and E2E-FIXES merge into v033, or the
test compares with stale pages. (3) Sentence splitting on `e.g.`,
`v0.32.0`, `X.Y.Z` needs care (split only on `.!?` + space or paragraph end,
code spans counted as one word).

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/tests/test_docs_plain.py | new: prose extractor, AC02 word check + fixed-sample test, AC03 home and copy checks, AC04 sentence rule with pinned skip list, heading/link baseline check, README word count, review-round check | AC02, AC03, AC04, AC05 |
| CONTRIBUTING.md | add `## Writing docs` right after `## Code style (D0013)` (line 150); fold setup line 25 Python mention into line 10; rewrite prose | AC01, AC03, AC04 |
| README.md | shrink to 2,500 words or fewer; keep every heading; shrink "Optional settings", "Check every pull request", "Security and performance", "Privacy", "Commands" to summary + link; Requirements line stays as named copy | AC03, AC04 |
| SECURITY.md, review/README.md, docs/README.md | rewrite prose; review/README keeps its own run-time Python line (line 241) | AC04 |
| docs/index.md, install.md, quickstart.md, concepts.md, USE_CASES.md, guide.md, spec-format.md, commands.md, contract.md, security.md, troubleshooting.md, faq.md, comparison.md | rewrite prose; facts moved to their home with a relative link left behind | AC03, AC04 |
| docs/guide.md | word fixes: line 85 `behaviour` -> behavior, line 320 `labelled` -> labeled | AC02 |
| docs/troubleshooting.md | word fix: line 166 `customise` -> customize | AC02 |
| docs/cli-json.md | AC02 word fixes only; `recognised` / `unrecognised` at lines 407, 419 are CLI output: put them in code spans, no respelling | AC02 |
| CHANGELOG.md | `## [Unreleased]` section (line 10) only: AC02 word fixes if any | AC02 |
| specs/features/docs-plain/spec.md | History: re-measured before numbers, baseline commit, after numbers (no AC change) | AC04 |
| docs/build-a-feature.md, docs/fix-a-bug.md, docs/existing-project.md, docs/review-pull-requests.md, docs/knowledge.md | new menu pages: the text checks apply | AC02, AC03, AC04 |
| docs/decisions/0061-*.md | D0061 writing rules, at done (owner answer) | AC01 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib `unittest`, `re`, `pathlib`, `subprocess` (`git show <commit>:<file>` for the baseline) | 3.11+ (`requires-python = ">=3.11"`, plugin/cli/pyproject.toml:15) | read pyproject; existing doc tests use the same modules |
| `specone.state.STATES` | in repo | plugin/cli/src/specone/state.py:54 |

## New dependencies

None.

## The doc check (fails `make check`)

- Checked files (AC02): README.md, CONTRIBUTING.md, SECURITY.md,
  review/README.md, docs/README.md, every `nav` entry of mkdocs.yml that is
  a file in `docs/` (index, install, quickstart, concepts, USE_CASES, guide,
  spec-format, commands, cli-json, contract, security, troubleshooting, faq,
  comparison; the Changelog URL is skipped), and the `## [Unreleased]`
  section of CHANGELOG.md. The list is read from mkdocs.yml with the
  existing `nav` helper, so a new page is checked without a code change.
- Prose: drop fenced blocks, code spans, link targets, `>` lines, text in
  double quotes, HTML comments, and IDs matching
  `[A-Z][A-Z0-9]*(-[A-Z0-9]+)+`. Phrase match: whole word, case ignored.
- Failure line: `<file>:<line>: <phrase> -> <US or plain form>`, all
  failures in one assertion message.
- Fixed-sample test: one phrase in a code span, a fence, a blockquote,
  double quotes and next to `INPUT-ROBUST-AC02` passes; in plain prose fails.
- Sentence rule (AC04, rewritten pages only, not cli-json.md): table rows,
  headings and HTML comments also dropped; a code span counts as one word;
  a sentence ends at `.!?` + space or paragraph end; a list item is a
  paragraph; over 40 words fails unless in `PINNED` (a tuple of
  `(AC ID, sentence)` built by grepping tests for each rewritten file name).
- Heading and link test: compare `#` headings and link targets of each
  rewritten page with `git show <BASELINE>:<file>`; allow additions, the
  listed moves, and `What's new in v<version>`. If git or the commit is
  missing (a source tarball), skip with a reason.

## The 7 repeated facts and their homes

| # | Fact | Home (file:line today) | Named copies kept, checked by test |
|---|---|---|---|
| 1 | Plugin install line | docs/install.md:14 (`/plugin install specone --marketplace visieai/specone#dist`, under `## Quick install`, line 9) | README.md:49 (INSTALL-DIST-AC01); the troubleshooting fixes INSTALL-DIST-AC02 requires (troubleshooting.md:47, install.md upgrade line 157 lives in the home) |
| 2 | CLI install (`uv tool install`, `pipx install`) | docs/install.md:20 (uv), install.md:107 (pipx, same page) | README.md:71; troubleshooting.md:13 heading (names `uv tool install`) and the link-back at troubleshooting.md:234 |
| 3 | Python 3.11 or newer, and git | docs/install.md:3 (opening lines 3-4) | README badge line 5, README Requirements line 250, CONTRIBUTING.md:10 (line 31 `Python 3.11+` folds into it), quickstart.md:10 ("Before you start", DOCS-SITE-MORE-AC02), troubleshooting.md:6 heading, review/README.md:241; each equal to `requires-python` |
| 4 | Lowest Claude Code version (2.1.275 plugin, 2.1.292 shell) | docs/install.md:11 (2.1.275) and install.md:41 (2.1.292) | README.md:45 and README.md:255 equal to install.md (open question 1: both README lines?) |
| 5 | Supported AI tools table | docs/install.md:195 `## Supported AI tools` (table at line 201) | README `## Supported AI tools` heading at README.md:362 keeps REMOVE-UNUSED-AC04's text and the link; README intro "Agents:" line 18-21 links it; anchors at README.md:21, 30 and docs/contract.md:48 stay valid |
| 6 | Spec states and their order | docs/concepts.md:29 `## States` (list lines 35-44) | docs/guide.md:40 (DOCS-GAPS-AC01 list), docs/cli-json.md (reference, not rewritten); guide.md equal to `specone.state.STATES` |
| 7 | Command list | docs/commands.md:24 `## CLI commands` (skills at line 8) | README "Where you type what" (README.md:290) and the "you use" / "you decide" / "used by the skills" lines (COMMAND-CONSISTENCY-AC04, FINISH-TOUCHES-AC03); README `## Commands` (line 288) links commands.md |

Decisions (no AC change, recorded in History): the tools-link test checks
that every `#supported-ai-tools` link in the checked files resolves, not
fixed line numbers; both README copies of the lowest Claude Code version
stay, each checked equal to install.md; the before numbers are re-measured
with the AC04 test's own extractor at the baseline commit, which is the
v033 commit after NEXT-SUGGEST, ARCH-DOCS and E2E-FIXES merge.

## Order

Sections owned by NEXT-SUGGEST (troubleshooting.md, guide.md and install.md
links, CONTRIBUTING release steps, cli-json `next` rows), ARCH-DOCS
(cli-json refusals, mkdocs.yml) and E2E-FIXES (quickstart.md examples,
cli-json status line) are rewritten last, after v033 holds those specs.
Until then: tests, the writing guide, README and the untouched pages.

## Tasks

- [x] 1.1 Write failing tests for the prose extractor and fixed sample, the AC02 word check over the checked files (covers: DOCS-PLAIN-AC02; reuse: `FENCE`, `link_targets` (plugin/cli/tests/test_smoke_docs.py:146), `nav`, `read` (plugin/cli/tests/test_docs_site.py:84))
- [x] 1.2 Write failing test for `## Writing docs` (covers: DOCS-PLAIN-AC01; reuse: `read` (plugin/cli/tests/test_docs_site.py:55))
- [x] 1.3 Write failing AC03 tests: named copies equal to source, no fact outside its home, every `#supported-ai-tools` link resolves (covers: DOCS-PLAIN-AC03; reuse: `anchors`, `link_problems` (plugin/cli/tests/test_docs_site.py:120))
- [x] 1.4 Write failing AC04 tests: sentence rule with `PINNED` list, README <= 2,500 words, headings and link targets vs the baseline commit (covers: DOCS-PLAIN-AC04; new pattern: no existing test compares a page with a git commit)
- [x] 1.5 Write tests for the two review rounds: plan tasks 3.1 and 3.2, and from `verifying` on, review.sarif holds the spec-compliance lens and a task 3.2 round with no open finding (covers: DOCS-PLAIN-AC05; reuse: `read` (plugin/cli/tests/test_docs_site.py:55))
- [x] 2.1 Word fixes for AC02 (guide.md, troubleshooting.md, cli-json.md code spans, CHANGELOG [Unreleased]) (covers: DOCS-PLAIN-AC02; new pattern: doc text edits, no code helper)
- [x] 2.2 Add `## Writing docs` to CONTRIBUTING.md (covers: DOCS-PLAIN-AC01; new pattern: doc text edit, no code helper)
- [x] 2.3 Move each fact to its home, leave relative links (covers: DOCS-PLAIN-AC03; new pattern: doc text edits, no code helper)
- [x] 2.4 Rewrite README.md and the pages no other v0.33 spec touches (covers: DOCS-PLAIN-AC04; new pattern: doc text edits, no code helper)
- [x] 2.5 After v033 holds NEXT-SUGGEST, ARCH-DOCS, E2E-FIXES: merge v033, record the baseline commit and re-measured before numbers in History, rewrite the remaining sections, record after numbers (covers: DOCS-PLAIN-AC04; new pattern: doc text edits, no code helper)
- [x] 3.1 Fresh read-only review of each changed page (the end review's spec-compliance lens), findings via `specone findings add`; fix or answer all (covers: DOCS-PLAIN-AC05; new pattern: review step, no code helper)
- [ ] 3.2 Final fresh review of the whole checked set for plain US English and sync, recorded with `--lens task --task 3.2`; fix before done; D0061 at done (covers: DOCS-PLAIN-AC05, DOCS-PLAIN-AC01; new pattern: review step, no code helper)
- [x] 4.1 Fix: the AC05 self-check on this spec's own review.sarif runs only when the spec is done; otherwise it skips with a reason naming DOCS-PLAIN-AC05. Factor the check into a helper taking state and sarif; test it with a reviewing state plus an open finding (covers: DOCS-PLAIN-AC05; reuse: `review_problems` (plugin/cli/tests/test_docs_plain.py:399))
- [x] 5.1 Write the failing test for the two install.md links and add their `MOVES` entries (covers: DOCS-PLAIN-AC04; reuse: `targets` (plugin/cli/tests/test_docs_plain.py:379))
- [x] 5.2 Point both install.md links to review-pull-requests.md; fix what the text checks find in the five new menu pages (covers: DOCS-PLAIN-AC02, DOCS-PLAIN-AC03, DOCS-PLAIN-AC04; new pattern: doc text edits, no code helper)
