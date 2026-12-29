---
id: DOCS-PLAIN
title: Plain, consistent user docs, checked in make check
status: active
owner: akmamun
app: cli
code: [CONTRIBUTING.md, README.md, SECURITY.md, review/README.md, CHANGELOG.md, docs/README.md, docs/index.md, docs/install.md, docs/guide.md, docs/USE_CASES.md, docs/spec-format.md, docs/contract.md, docs/security.md, docs/troubleshooting.md, docs/quickstart.md, docs/concepts.md, docs/commands.md, docs/faq.md, docs/comparison.md, docs/cli-json.md, docs/decisions/0061-plain-us-english-docs.md, docs/decisions/README.md]
tests: [plugin/cli/tests/]
test: make -C ../.. test-spec SPEC=DOCS-PLAIN
depends_on: [INSTALL-DIST, DOCS-SITE-MORE, REMOVE-UNUSED, E2E-FIXES, DIST-SIZE, SECURITY-HARDEN, AGENT-LOOP, NEXT-SUGGEST, ARCH-DOCS]
last_reviewed: 2026-12-29
---

# Plain, consistent user docs, checked in make check

## Purpose

The owner asked on 2026-12-25 for the README and the other docs to agree
with each other and to read as plain English a person would write. Today
the user docs hold almost no AI-style filler words, but many sentences are
long and packed: in the pages to rewrite, 72 prose sentences run over 30
words and 12 run over 40, and the README is 3,674 words (baseline
63d99f2c). The same facts (the install
line, Python and Claude Code versions, the tool list, the spec states) are
written out in several pages, so one change can leave another page wrong.
Nothing tells a contributor how to write a doc, and nothing stops filler or
British spelling from coming back.

This change adds a short writing guide, a doc check in `make check`, one
home for each repeated fact, and a rewrite of the user docs in that style
without changing what they say. A fresh reviewer then reads each changed
page against the code, and a final review reads the whole set before the
spec is done.

## Expected outcome

| Measure | Before (baseline 63d99f2c) | After |
|---|---|---|
| Filler phrases and British spellings (AC02 list) in the checked files | 5 (`behaviour` 2, `labelled` 1, `customise` 1, `recognised` 1); 0 filler phrases outside spec IDs; 0 em dashes | 0, by test |
| Prose sentences over 40 words in the rewritten pages | 12 | 0, except text pinned by an approved AC (AC04 list), by test |
| Prose sentences over 30 words in the rewritten pages | 72 | at most 30 |
| Average prose sentence length in the rewritten pages | 13.9 words | 15 words or fewer |
| README.md word count | 3,674 | 2,500 or fewer |
| Repeated facts written out in more than one page | 7 facts in 30 places (AC03 table, counted before baseline 63d99f2c; DOCS-SITE-MORE then added concepts.md and commands.md) | 7 facts, each written out once in its home; the copies AC03 names are kept equal by test |

How measured: the AC04 test's own extractor over the 18 rewritten pages
at baseline commit 63d99f2c, after INSTALL-DIST, DOCS-SITE-MORE and
ARCH-DOCS landed; `wc -w` for the README; the AC02 check for the phrase
count. History (2026-12-25) records these before numbers and the after
numbers.

Not checked by a script: whether a page reads naturally and says the same
as before. The reviews of AC05 check that by reading.

## Users and scenarios

- A new user reads the README on GitHub: it says what specone is, how to
  install it and where to go next, in short sentences, and links the docs
  site for detail.
- A user looks up the Python version or the install line: they find it in
  one place, and every other page links there.
- A contributor edits a doc and writes "behaviour" or "leverage": `make
  check` fails and names the file, the line and the word to change.
- A contributor wants to know how to write a doc: CONTRIBUTING's
  "Writing docs" section gives the rules and links the two style guides.

## Requirements

- When `make check` runs, the system shall fail on any AC02 phrase or em
  dash in the prose of a checked file, and name each file, line and phrase.
- Where a fact is written in more than one checked page, the system shall
  keep one home for it and either link the home from the other pages or
  check the copies with a test.
- Where a rewritten page has a prose sentence over 40 words, the system
  shall fail the check, except for the text an approved AC pins.

## Acceptance criteria

### DOCS-PLAIN-AC01: CONTRIBUTING has a short writing guide

- **Given** CONTRIBUTING.md
- **When** a contributor looks up how to write docs
- **Then** a `## Writing docs` section, next to "Code style (D0013)",
  names the standards it follows, with links: the Google developer
  documentation style guide (https://developers.google.com/style) and the
  Microsoft Writing Style Guide
  (https://learn.microsoft.com/style-guide/welcome/)
- **And** it gives these rules in at most 25 lines: US English spelling;
  short sentences (aim for under 25 words, never over 40); active voice and
  second person ("you"); common words; one term for one thing, defined once
  in Concepts or the page's glossary; no filler words or stacked hedges; no
  em dashes; each fact in one home, linked from the others (AC03); code,
  commands and file names in code spans
- **And** it says `make check` runs the AC02 check and the AC04 sentence
  rule, and how to read their failure line

### DOCS-PLAIN-AC02: make check fails on filler and British spelling

- **Given** the checked files: README.md, CONTRIBUTING.md, SECURITY.md,
  review/README.md, docs/README.md, every page in the `nav` of mkdocs.yml
  that is a file in `docs/`, and the `## [Unreleased]` section of
  CHANGELOG.md (the v0.33 entries)
- **When** the test (stdlib `unittest`, run by `make test` and so by
  `make check`) reads their prose
- **Then** it fails when the prose holds, as a whole word with case
  ignored, any phrase of this list: `seamless`, `seamlessly`, `robust`,
  `leverage` (and `leverages`, `leveraged`, `leveraging`), `delve`,
  `comprehensive`, `ensure that`, `it's worth noting`, `it is worth noting`,
  `utilize`, `in order to`, `furthermore`, `moreover`, `streamline`,
  `empower`, `cutting-edge`, `effortless`, `myriad`, `plethora`,
  `please note`, `crucial`, `pivotal`, `holistic`; or any of these British
  spellings: `behaviour`, `colour`, `favour`, `honour`, `labour`,
  `labelled`, `modelling`, `travelling`, `judgement`, `centre`,
  `catalogue`, `whilst`, `amongst`, `defence`, `artefact`, `licence`, and
  the `-ise` forms `organise`, `recognise`, `realise`, `analyse`,
  `initialise`, `normalise`, `prioritise`, `summarise`, `optimise`,
  `customise`, `minimise`, `maximise`, `serialise`, `authorise` (each with
  `-s`, `-d` and `-ing` endings); or an em dash (`—`)
- **And** prose leaves out fenced code blocks, code spans, link targets,
  blockquote lines (`>`), text in double quotes (quoted messages and
  titles) and spec or AC IDs (an upper-case token matching
  `[A-Z][A-Z0-9]*(-[A-Z0-9]+)+`, such as `INPUT-ROBUST-AC02`); `cancelled`
  is not on the list, since it is the state name and GitHub's own word
- **And** text the CLI prints is quoted in a code span or double quotes,
  never respelled (for example `no recognised format`, which
  plugin/cli/src/specone/adopt.py prints)
- **And** each failure names `<file>:<line>: <phrase>` and the US or plain
  form to use, all failures in one message
- **And** a second test proves the rule on a fixed sample: a phrase in a
  code span, a fence, a blockquote, double quotes and the ID
  `INPUT-ROBUST-AC02` passes; the same phrase in plain prose fails

### DOCS-PLAIN-AC03: Each repeated fact has one home

- **Given** the facts written out in more than one checked page today:

  | Fact | Places today | Home |
  |---|---|---|
  | Plugin install line | README 1, install.md 4 | install.md (named copies: the README's one line INSTALL-DIST-AC01 checks, and the troubleshooting fixes INSTALL-DIST-AC02 requires) |
  | CLI install (`uv tool install`, `pipx install`) | README 1, install.md 1, troubleshooting 2 | install.md (the troubleshooting heading that names `uv tool install` stays) |
  | Python 3.11 or newer, and git | README 3 (badge, Quick start, Requirements), install.md 3, troubleshooting 2, CONTRIBUTING 2, review/README 1 | install.md opening lines; named copies: the README badge, the README Requirements line, the CONTRIBUTING setup line (line 25 folds into it), the quickstart.md "Before you start" line (DOCS-SITE-MORE-AC02), the troubleshooting heading that quotes the launcher message, and review/README.md's own run-time line for the Action |
  | Lowest Claude Code version (2.1.275, 2.1.292) | README 2, install.md 2 | install.md |
  | Supported AI tools table | README intro line, README Quick start line, README table, CONTRIBUTING 1, install.md table | install.md `## Supported AI tools` (moved by REMOVE-UNUSED-AC04; TOOL-LIVE-AC05 and CODEX-SPEC-WORKFLOW-AC02 pin it); the README section keeps REMOVE-UNUSED-AC04's text |
  | Spec states and their order | guide.md 1, cli-json.md 1 (concepts.md adds one) | concepts.md (DOCS-SITE-MORE-AC03); guide.md keeps the list DOCS-GAPS-AC01 pins as a checked copy |
  | Command list | README "Commands" (commands.md adds one) | commands.md (DOCS-SITE-MORE-AC05); the README keeps the "Where you type what" table and the lines COMMAND-CONSISTENCY-AC04 and FINISH-TOUCHES-AC03 pin, and links commands.md |

- **When** the docs are rewritten
- **Then** each fact is written out only in its home, and the other pages
  link the home with a relative link, except the copies named in the Home
  column
- **And** a link to a README anchor stays valid: the README keeps the
  `## Supported AI tools` heading over REMOVE-UNUSED-AC04's text, so the
  links at
  README.md lines 21, 30 and 106 and docs/contract.md line 48 still work
- **And** a test keeps each named copy equal to its source: the Python
  version in the README badge, the README, CONTRIBUTING and quickstart.md
  to `requires-python` in `plugin/cli/pyproject.toml`; the lowest Claude Code
  version in the README to install.md; the states in guide.md to
  `specone.state.STATES`
- **And** the test fails when a page outside the home writes the fact out
  again: a plugin install line (a code span or fenced line with
  `/plugin install` or `claude plugin install`) or a `uv tool install`
  command outside install.md, the README and the troubleshooting headings,
  fixes and link-back line named above; a second tools table
  outside install.md; the full state list outside concepts.md, guide.md and
  cli-json.md

### DOCS-PLAIN-AC04: The docs are rewritten in plain US English

- **Given** the rewritten pages: README.md, CONTRIBUTING.md, SECURITY.md,
  review/README.md, docs/README.md and the site pages except cli-json.md
- **When** they are rewritten
- **Then** every heading, link target, command, table, number and fact
  stays, or moves to the page that owns it (AC03, or a README section move
  listed below) with a link left behind; no page says more or less than
  before, counting the pages a fact moved to
- **And** a test compares the `#` headings and link targets of each
  rewritten page with the commit before the rewrite (recorded in History)
  and allows only additions and the listed moves (since 2026-12-29 also: the
  links of docs/install.md to the weekly dependency check and the pull
  request check go to `review-pull-requests.md`, which holds that text now);
  a heading that matches
  `What's new in v<version>` may follow the version, as
  `scripts/release.py` rewrites version strings
- **And** a test fails on a prose sentence over 40 words in a rewritten
  page, except the pinned text listed in Constraints; prose is the AC02
  prose without table rows, headings and HTML comments; a code span counts
  as one word; a sentence ends at `.`, `!` or `?` followed by a space or the
  end of the paragraph, and a list item is a paragraph
- **And** the README is 2,500 words or fewer. Every README heading stays,
  so its anchors keep working; these sections shrink to a short summary and
  a link: "Optional settings" (to guide.md's config table), "Check every
  pull request" (to review/README.md), "Security and performance" and
  "Privacy" (to security.md), "Commands" (to commands.md, keeping the lines
  COMMAND-CONSISTENCY-AC04 and FINISH-TOUCHES-AC03 pin). Text an approved
  AC pins in those sections stays.
- **And** the measures of the Expected outcome table are recorded after
  the rewrite in this spec's History, from the same script as the before
  numbers

### DOCS-PLAIN-AC05: A fresh review, then a final review

- **Given** the rewrite is done and `make check` passes
- **When** the spec moves to `reviewing`
- **Then** a fresh read-only reviewer reads each changed page and records
  each finding with `specone findings add`: a sentence that is hard to
  read, a claim that does not match the code (a command, flag, default,
  version, state or file name), a fact written outside its home, or a
  meaning changed from the page before the rewrite
- **And** every finding is fixed or answered before verify
- **And** a final reviewer, also fresh and read-only, then reads the whole
  set of checked files once for agreement between pages and with the code,
  and its findings are fixed before the spec moves to `done`

## Constraints and non-goals

- Order: built after every other v0.33 spec but KNOWLEDGE-FRESH (several
  change the same files), and before the final end-to-end sweep of v0.33.
  The "What's new" section is written at release (at most 5 bullets and a
  CHANGELOG link), so this spec does not shrink the v0.32 one.
- Pinned text stays verbatim. 45 test files pin README, CONTRIBUTING,
  CHANGELOG and docs text; the rewrite keeps every pinned phrase, heading,
  table header, section order and length limit, and changes no approved
  AC. They include: README-SECURITY-AC01 to AC04 (`## Security check` after
  Quick start and Commands, at most 30 lines, one example block of at most
  12 lines, about 25 phrases), SMOKE-DOCS-AC02 to AC04 (`## Why spec-driven`
  right before `## How specone fits with other spec tools`, at most 8
  bullets, the `**Why:**` line; `## The files` in guide.md), DOCS-GAPS-AC01
  and AC02 ("No AI tool?" block, `## Network use`, `## Everyday
  situations`, the state list and config rows in guide.md),
  COMMAND-CONSISTENCY-AC04 and FINISH-TOUCHES-AC03 (the "you use", "you
  decide", "used by the skills" lines), GO-FIXTURE-AC06 (the end-to-end
  sentence in Quick start, "six scenarios"), SECRET-LIST-AC09 ("Secrets stay
  out:", `## Secret files`), CODEX-SIMPLE-AC01, DOCS-SITE-AC02 and AC06
  (index.md at most 40 lines, no shared `##` heading with the README, the
  maintainer workflow text), TOOL-LIVE-AC05 and CODEX-SPEC-WORKFLOW-AC02
  (the install.md tables), SECURITY-BENCH-AC06, SEVERITY-ONE-AC01,
  AUDIT-MAJOR-AC03 and AC04, MORE-LOCKFILES-AC05 and AUDIT-PRIVATE-AC04
  (security.md), RELEASE-GUARD-AC03, SLOW-TESTS-AC04, RELEASE-CHECK-AC04,
  RELEASE-EVAL-AC06, SLIM-TAG-AC02 and AC04 as amended by INSTALL-DIST,
  CI-SPEED-AC05 (CONTRIBUTING
  and contract.md), CLI-VALIDATE-AC06 (spec-format.md),
  APPROVE-BY-DEFAULT-AC01 (`--by` and "another name" in README, guide.md,
  troubleshooting.md), WAIVE-ONE-AC05 ("removed" on any `findings accept`
  line), DOCS-SITE-AC03 (guide.md links `README.md#quick-start`),
  REMOVE-UNUSED-AC04 (the README tools section and install.md table),
  SECURITY-HARDEN-AC04, AC05, AC08 and AC09 (install.md "Secret files",
  security.md, SECURITY.md), and every AC of the v0.33 specs built before
  it that pins page text.
  Before the rewrite, the builder greps the tests for each rewritten file
  name and adds each pinned phrase to the AC04 skip list with its AC ID. `scripts/release.py`
  rewrites the README's `version X.Y.Z,` and the `vX.Y.Z` tags, and needs
  `## [Unreleased]` in CHANGELOG: those stay. The AC04 test keeps its list
  of pinned sentences, each with its AC ID, and skips them.
- Amended ACs: none. If the rewrite finds a pinned sentence that cannot
  stay, it stops and a proposal names that AC (D0034).
- Skill and agent prompt text (`plugin/skills/`, `plugin/agents/`, the
  portable skill copies) is out of scope: evals pin it. A user-visible
  message in them that is wrong is fixed in its own spec.
- `docs/cli-json.md` is a reference whose table rows the CLI tests pin
  (CLI-CORE-AC03): it gets the AC02 check and only the word fixes AC02
  needs (CLI output it quotes goes in a code span), but no rewrite and no
  sentence rule.
- The AC02 check reads only the `## [Unreleased]` CHANGELOG section; after
  the v0.33 release that text is released and stays as it is.
- The doc check fails `make check`; it does not only warn (owner decision,
  2026-12-25). The word list stays small and exact, and code spans and
  quotes are left out, so a failure is always a real fix.
- Internal docs keep their text: decisions, proposals, archive, history,
  research, PROGRESS.md, ROADMAP.md, pilot-notes.md and PROJECT_BRIEF.md
  (ARCH-DOCS owns its facts). CHANGELOG entries before v0.33 stay as
  released.
- No new dependency: the check is a stdlib `unittest` test. No external
  linter (Vale, write-good) and no readability score library.
- Tests check meaning, not layout: line wrapping is ignored.
- No change to what the CLI prints.

## Glossary

- **Prose:** the text of a doc a person reads as sentences, without code,
  link targets, quotes and tables (AC02, AC04).
- **Filler:** words that add length but no meaning, such as "seamless" or
  "it's worth noting"; often a sign of machine-written text.
- **Home:** the one page that writes a repeated fact out in full.
- **Checked files:** the files the AC02 check reads.
- **Rewritten pages:** the files AC04 rewrites and checks for sentence
  length.

## Open questions

- [x] README target size: 2,500 words or fewer (recommended: the README
  stays a GitHub overview, the site holds detail; Spec Kit's and OpenSpec's
  READMEs are in that range). Another number?
- [x] Writing guide home: a `## Writing docs` section in CONTRIBUTING.md
  (recommended: contributors already read it, next to Code style), or its
  own `docs/style.md`?
- [x] Record the writing rules as a decision (D0061) at done (recommended:
  yes, like D0013 for code), or keep them only in CONTRIBUTING?

## History

- 2026-12-25: Drafted from the owner's request for docs in sync and in
  plain, natural English, with a review and a final review.
- 2026-12-25: Owner decision: the doc check fails `make check`.
- 2026-12-25: Spec review applied: before count 5 with `recognised`; spec
  and AC IDs and CLI output left out of the AC02 check; troubleshooting
  headings and INSTALL-DIST fixes kept as named copies; Python copies in
  install.md, CONTRIBUTING, quickstart.md and review/README; README
  anchors kept; heading and link test with the listed README section
  moves; APPROVE-BY-DEFAULT-AC01, WAIVE-ONE-AC05, DOCS-SITE-AC03 and the
  dependency specs' pins added; cli-json word fixes allowed.
- 2026-12-25: Consistency review applied: the tools fact follows
  REMOVE-UNUSED-AC04; the "What's new" heading may follow the version and
  the v0.32 shrink is dropped; built after every other v0.33 spec but
  KNOWLEDGE-FRESH (depends_on widened); pinned list adds REMOVE-UNUSED-AC04,
  SECURITY-HARDEN-AC04/AC05/AC08/AC09 and every earlier v0.33 spec's text
  pins; SLIM-TAG-AC02/AC04 pinned as amended by INSTALL-DIST.
- 2026-12-25: Owner answered the open questions: README 2,500 words or fewer; guide in CONTRIBUTING; decision D0061 at done.
- 2026-12-25: Baseline for the AC04 heading and link test: v033 commit
  63d99f2c, after NEXT-SUGGEST, ARCH-DOCS and E2E-FIXES merged. Before
  numbers, re-measured at 63d99f2c with the AC04 test's own extractor over
  the 18 rewritten pages: AC02 phrases 3 (5 in the checked files, with
  cli-json.md); sentences over 40 words 12; over 30 words 72; average 13.9
  words (1,339 sentences); README 3,674 words (`wc -w`). The earlier table
  counted with a rougher splitter. After the rewrite and the task review
  fixes, same script: AC02 phrases 0; over 40 words 0; over 30 words 28;
  average 12.2 words (1,494 sentences); README 2,500 words. Repeated facts:
  7, each written out in its home; the named copies are checked by the
  AC03 tests.
- 2026-12-25: Build decisions (no AC change): (1) the tools-link test checks
  that every `#supported-ai-tools` link in the checked files resolves, not
  fixed line numbers; (2) both README copies of the lowest Claude Code
  version stay, each checked equal to install.md; (3) the before numbers are
  re-measured with the AC04 test's extractor at the baseline commit; (4) the
  baseline is the v033 commit after NEXT-SUGGEST, ARCH-DOCS and E2E-FIXES
  merged (63d99f2c). AC05's fresh review is the end review's
  spec-compliance lens and the final review is recorded as task 3.2; a test
  checks both from `verifying` on.
- 2026-12-26: Review sync fixes (no AC change): the README writes the
  lowest Claude Code version once, in Requirements (NEXT-SUGGEST-AC07 pins
  2.1.287 in the README and the AC03 test clause names a README copy);
  Quick start links it. troubleshooting.md names the Python version only in
  the heading that quotes the launcher message and links install.md for the
  rest. Its install lines are allowed only in headings, the sections with
  an INSTALL-DIST-AC02 fix and a paragraph that links install.md; tests
  check both rules.
- 2026-12-26: Review sync fixes (no AC change): the README "What's new"
  section is the v0.32 one again, as at the baseline (it is written at
  release). The README command table keeps only the `/specone:security`
  row, which README-SECURITY-AC01 pins, and links commands.md. The
  README's `uv tool install` line stays as a named copy: INSTALL-DIST-AC01
  pins it unchanged, and the AC03 test clause allows a README copy. The
  AC02 check now reads HTML comments (only AC04 drops them) and treats a
  hyphen as a word break, so `non-robust` fails.
- 2026-12-26: Done (full lane); change note changes/2026-12-26-docs-plain.md.
- 2026-12-27: Reopened (fix), no AC change: the AC05 test of this spec's own
  review state read the live `review.sarif` in every state, so an open
  DOCS-PLAIN finding failed every other spec's `make check`. The test now
  checks this spec's reviews only once the spec is `done`, when AC05 says
  both reviews are complete; the rule itself stays tested with fixtures.
- 2026-12-27: Done (full lane); change note changes/2026-12-27-docs-plain.md.
- 2026-12-27: Amended by DOCS-SITE-TIDY: DOCS-PLAIN-AC03, DOCS-PLAIN-AC04: the plugin install line gains one named copy, `docs/index.md` (DOCS-SITE-TIDY-AC06); the README headings DOCS-SITE-TIDY-AC01, AC02, AC04 and AC14 remove are gone, their links point to `#security-and-privacy` or `#learn-more` or are dropped, and each removed heading and link target is listed in `MOVES` as (page, item) -> (home page, phrase) (DOCS-SITE-TIDY-AC05). AC text unchanged.
- 2026-12-29: DOCS-PLAIN-AC04 amended: AC04: two links of docs/install.md go straight to review-pull-requests.md, which holds the text now
- 2026-12-29: Done (full lane); change note changes/2026-12-29-docs-plain.md.
