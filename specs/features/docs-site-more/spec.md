---
id: DOCS-SITE-MORE
title: More docs site pages for new users
status: active
owner: akmamun
app: cli
code: [mkdocs.yml, docs/index.md, docs/quickstart.md, docs/concepts.md, docs/commands.md, docs/faq.md, docs/comparison.md, docs/USE_CASES.md, docs/README.md, docs/examples/, README.md, specs/features/docs-site/spec.md]
tests: [plugin/cli/tests/]
test: make -C ../.. test-spec SPEC=DOCS-SITE-MORE
depends_on: [DOCS-SITE, INSTALL-DIST]
last_reviewed: 2026-12-25
---

# More docs site pages for new users

## Purpose

The docs site `https://visieai.github.io/specone/` (DOCS-SITE) has nine
pages. A new user lands on a short index that sends them to the README on
GitHub for the overview, the quick start and the commands. There is no
walkthrough on the site, no page that explains the words specone uses
(spec, AC, state, lane, finding), no list of every command, no FAQ and no
fair comparison with other spec tools. The standard spec-driven tools all
have these pages: GitHub Spec Kit has Installation, Quick start, process
guides, command references (generated from code) and Upgrade; OpenSpec has
Getting started, Concepts, Workflows, Commands, CLI, Supported tools, FAQ
and a comparison; Kiro has an overview, one page per spec type, and Best
practices (an FAQ). This spec adds five pages to the site, in the same
shape: Quick start, Concepts, Commands, FAQ and Comparison. The jobs page
stays `docs/USE_CASES.md`, which gets one shape per job (When, Steps,
Command, More) instead of a new Workflows page. The Commands page is
checked against the CLI and the skills by a test, so it cannot go stale.
Install, per-tool setup, upgrading and removing stay on the Install page
(owned by INSTALL-DIST); the new pages link to it and show no install
command of their own.

## Expected outcome

| Measure | Before (v0.32) | After |
|---|---|---|
| Site pages in the menu | 9 (Home, Install, 3 Guide, 2 Reference, Security, Troubleshooting) | 14: the 9, plus Quick start, Concepts, Commands, FAQ, Comparison |
| Jobs on `USE_CASES.md` in one shape (When, Steps, Command, More) | 0 of 7 | all, 9 with See status and Approve in a team |
| CLI subcommands and user skills listed on one site page | 0 (the README lists 5 CLI commands and 8 skills) | all: every subcommand `specone --help` lists and every user-invocable skill in `plugin/skills/` |
| A commands page that a test checks against the code | no | yes: adding a CLI subcommand or a user skill without a line fails `make check` |
| Steps a new user follows on the site from install to a done spec | none on the site | one page (Quick start) |
| Install commands shown outside `install.md` and `README.md` | not checked | 0 on the five new pages and `USE_CASES.md` |

How measured: the stdlib tests of AC01 to AC07 in `make check`, and
`mkdocs build --strict` in the docs workflow on the pull request.

## Users and scenarios

- **New user** opens the site, reads Quick start, follows the link to the
  Install page, runs one spec to done, and knows what each step was.
- **Evaluator** compares specone with Spec Kit, OpenSpec and Kiro on the
  Comparison page before trying it.
- **Existing user** forgets a command name and finds it on the Commands
  page, and finds where to type it through the README table it links.
- **User with a question** ("Do I need Claude Code?", "Does it send my
  code anywhere?") finds a short answer and a link on the FAQ page.
- **Contributor** adds a CLI subcommand or a user skill. The Commands
  page test fails until the page has a line for it.

## Requirements

- When the docs site is built, the system shall show Quick start,
  Concepts, Commands, FAQ and Comparison in the menu, and the index shall
  send new users to Quick start first and link to each menu page
  (DOCS-SITE-MORE-AC01).
- When a new user reads Quick start, the system shall take them from
  "installed" to a done spec in ordered steps, with one command per step
  and example output copied from a recorded run in the repo, and link to
  the Install page for install (DOCS-SITE-MORE-AC02).
- When a user reads Concepts, the system shall define every term the CLI
  shows: each spec state and lane read from the CLI source, AC, approval,
  red and green runs, findings and each severity, review, verify,
  knowledge and the review Action (DOCS-SITE-MORE-AC03).
- When a user reads Use cases, the system shall describe each job (the
  seven of today, plus See status and Approve in a team) with the same
  labels: when to use it, the steps, the command and a link to the detail
  page (DOCS-SITE-MORE-AC04).
- When a CLI subcommand or a user-invocable skill exists, the system shall
  list it on the Commands page with one line, and the test suite shall
  fail when one is missing (DOCS-SITE-MORE-AC05).
- When a user reads FAQ or Comparison, the system shall answer the common
  questions with links, and compare specone with Spec Kit, OpenSpec and
  Kiro fairly, with a source for each fact about another tool
  (DOCS-SITE-MORE-AC06).
- When any new page or `USE_CASES.md` shows a command or a link, the
  system shall only show commands and skills that exist and links that
  resolve, and shall show no install command, so install stays on one page
  (DOCS-SITE-MORE-AC07).

## Acceptance criteria

### DOCS-SITE-MORE-AC01: The menu and the index show the five new pages

- **Given** `mkdocs.yml` and `docs/index.md`
- **When** a test reads the `nav:` and the index
- **Then** the menu is, in this order: Home (`index.md`), Install
  (`install.md`), Get started (`quickstart.md`, `concepts.md`,
  `USE_CASES.md`), Guide (`guide.md`, `spec-format.md`), Reference
  (`commands.md`, `cli-json.md`, `contract.md`), Security
  (`security.md`), Troubleshooting (`troubleshooting.md`), FAQ (`faq.md`),
  Comparison (`comparison.md`) and Changelog (the absolute GitHub URL of
  DOCS-SITE-AC02)
- **And** every relative `nav` path names a file under `docs/`, and
  `docs/index.md` links to every menu page, still in at most 40 non-empty
  lines and with no `##` heading of the README (DOCS-SITE-AC02 rules)
- **And** the index sends new users to `quickstart.md` first (its first
  link after the opening paragraph), and links the README on GitHub only
  for the overview, no longer for the quick start or the commands
- **And** `docs/README.md`, the GitHub index of the docs folder, links to
  the five new pages
- **And** this amends DOCS-SITE-AC02, whose menu list is replaced by the
  one above; its other clauses (`exclude_docs`, index length, no README
  heading) stay as approved

### DOCS-SITE-MORE-AC02: Quick start goes from installed to a done spec

- **Given** `docs/quickstart.md`
- **When** a test reads its headings and text
- **Then** it has, in this order, the sections "Before you start",
  "1. Install", "2. Start a feature", "3. Answer and approve",
  "4. Let it build", "5. Check the result" and "Next steps"
- **And** "Before you start" names Python 3.11 or newer and git, and
  "1. Install" links to `install.md` and shows no install command (AC07)
- **And** "2. Start a feature" shows `/specone:spec` (Claude Code),
  `$specone-spec` (Codex) and the skill `specone-spec` (other tools), and
  says the first `/specone:spec` run sets the project up, with no separate
  init step
- **And** "3. Answer and approve" shows `/specone:approve` for Claude Code
  and the terminal command `specone approve` for other tools, and says
  only a person runs it
- **And** "4. Let it build" shows no command (output only), and
  "5. Check the result" shows `/specone:status` and `specone status`
- **And** steps 2 to 5 each have one fenced example output block whose
  first line is a comment naming a recorded file in the repo, and the test
  checks that every other line of the block appears in that file; the
  recorded file is a free CLI run (no paid eval) committed under
  `docs/examples/`, which the build step records when none exists
- **And** "5. Check the result" names the files a done spec leaves
  (`spec.md`, `state.json`, `pr.md`)
- **And** "Next steps" links to `concepts.md`, `USE_CASES.md` and
  `commands.md`

### DOCS-SITE-MORE-AC03: Concepts define every term the CLI shows

- **Given** `docs/concepts.md` and the CLI source
- **When** a test reads the page and `specone.state.STATES`,
  `specone.state.LANES` and `specone.findings.SEVERITIES`
- **Then** the page has one `##` section each for: Spec, Acceptance
  criterion (AC), Approval, States, Lanes, Red and green runs, Findings,
  Review, Verify, Knowledge, and The review Action
- **And** the States section names every state in `STATES`, the Lanes
  section every lane in `LANES`, and the Findings section every severity in
  `SEVERITIES`, each with a one-line meaning; the lists are read from the
  source, so a new state, lane or severity fails the test until it is named
- **And** each section is at most 12 non-empty lines, not counting the
  list of states, lanes or severities, and links to the page with the
  detail (such as `spec-format.md`, `guide.md`, `security.md`, or the
  review Action's README on GitHub), so the page explains and does not
  repeat those pages

### DOCS-SITE-MORE-AC04: Use cases describe each job in the same shape

- **Given** `docs/USE_CASES.md`
- **When** a test reads its job sections (the `##` sections before
  "Not for")
- **Then** it has a section each for the seven jobs of today and for
  "See status" and "Approve in a team", added where they are missing
- **And** each job section has the same four labels, "When", "Steps",
  "Command" and "More", and "More" links to one detail page on the site or
  on GitHub (such as `guide.md`, `security.md`, the review Action's
  README, or `install.md#ci`)
- **And** each "Steps" list has 3 to 7 items, and no section repeats a
  fenced block from `guide.md` word for word
- **And** the use-case-3 wording that HOST-SPECKIT cites
  (`specone validate --require-tests` after `specone adopt`) stays

### DOCS-SITE-MORE-AC05: The Commands page lists every command, checked against the code

- **Given** `docs/commands.md`, the CLI's registered subcommands (as
  `specone --help` lists them), the skills in `plugin/skills/*/SKILL.md`
  and the Codex skills in `plugin/cli/src/specone/templates/skills/`
- **When** the test suite runs
- **Then** the page has a "Skills" section and a "CLI commands" section,
  and links the README's "Where you type what" table
  (`https://github.com/visieai/specone#where-you-type-what`) instead of
  copying it
- **And** "Skills" has one line for each skill whose front matter does
  not set `user-invocable: false`, with its `/specone:<name>` form, and its
  `$specone-<name>` form only when
  `plugin/cli/src/specone/templates/skills/specone-<name>/` exists
- **And** the lines for `approve` and `waive`, which have no Codex skill,
  give the terminal command instead (`specone approve`;
  `specone findings waive` or `specone audit waive`) and say only a
  person starts it
- **And** "CLI commands" has three groups titled "You use", "You decide"
  and "Used by the skills" (the `specone --help` labels, capitalized), in
  that order, and one line for each registered subcommand in its group;
  the commands per group are read from `specone.cli.help_groups`, not from
  a hand-kept list
- **And** the test fails naming the command when a subcommand or user
  skill has no line
- **And** the page links to `cli-json.md` for flags and JSON output, and
  does not list flags itself (DOCS-MATCH-CLI keeps flags there)

### DOCS-SITE-MORE-AC06: FAQ answers common questions; Comparison is fair and sourced

- **Given** `docs/faq.md` and `docs/comparison.md`
- **When** a test reads them
- **Then** `faq.md` has at least these questions as `##` headings, each
  answered in at most 6 non-empty lines with at least one link: "Do I need
  Claude Code?", "Which AI tools work?", "Does specone send my code
  anywhere?", "How do I upgrade?", "Can I use it on an existing project?",
  "Can I use it with Spec Kit or Superpowers?", "What if I disagree with a
  review finding?" and "How do I remove specone?"
- **And** "Which AI tools work?" links to the matching section of
  `install.md`, "How do I upgrade?" links to `install.md#upgrade` and
  "How do I remove specone?" links to `install.md#remove` (the sections
  INSTALL-DIST-AC02 adds), and none copies a table or command from it
- **And** `comparison.md` has one table with the columns specone, Spec
  Kit, OpenSpec and Kiro, and rows for at least: what it is (CLI, plugin,
  IDE), license, AI tools supported, spec files, approval step, test per
  criterion checked by code, PR review, and cost
- **And** a "What the others do that specone does not" section names at
  least one thing for each other tool, and a "Sources" section gives, for
  each other tool, the URL of its docs and the date they were read; the
  page says "as of" that date
- **And** README's "How specone fits with other spec tools" section links
  to `docs/comparison.md` with a relative link, as the README's other doc
  links, and SMOKE-DOCS-AC04 still passes

### DOCS-SITE-MORE-AC07: New pages show real commands, working links and no install commands

- **Given** the five new pages and `docs/USE_CASES.md`
- **When** a stdlib test reads every inline code span and fenced block in
  them
- **Then** every `specone <word>` names a registered CLI subcommand, every
  `$specone-<word>` or skill `specone-<word>` names a folder in
  `plugin/cli/src/specone/templates/skills/`, and every `/specone:<word>`
  names a folder in `plugin/skills/`; the test fails naming the one that
  does not exist
- **And** no page shows an install command: no `/plugin install`,
  `/plugin marketplace`, `claude plugin`, `uv tool install`,
  `pipx install`, `pip install`, `git submodule` or `brew install`; install
  is reached only through links to `install.md`
- **And** every link follows the DOCS-SITE-AC03 rules (relative links
  stay in the site, files outside `docs/` use absolute GitHub URLs,
  anchors name real headings), so `mkdocs build --strict` passes in the
  docs workflow

## Constraints and non-goals

- No new dependency. MkDocs Material and its plugins stay as pinned in
  `docs/requirements.txt`; no new MkDocs plugin, no generator script run at
  build time. The Commands page is written by hand and checked by a test
  (AC05), as CLI-CORE-AC03 does for `cli-json.md`.
- Install, per-tool setup, Windows, CI install, upgrading and removing stay
  on `docs/install.md`, owned by INSTALL-DIST. The new pages link there.
  This spec changes no command or text on `install.md`.
- README.md keeps its sections: approved ACs of SMOKE-DOCS, README-SECURITY
  and others pin its headings. This spec adds only one link in its
  "How specone fits with other spec tools" section (AC06). The site pages
  add depth; the README stays the short overview on GitHub. Shortening the
  README is not in this spec.
- Content moves rather than copies where an approved AC allows it: the
  Quick start reuses the README example's flow with recorded output,
  Concepts links to `guide.md` and `spec-format.md` for detail, and the
  jobs stay on `USE_CASES.md` (no separate Workflows page).
- One AC of another spec is amended: DOCS-SITE-AC02 (menu list, AC01).
  After this spec is approved it is amended through
  `specone amend DOCS-SITE-AC02 --source DOCS-SITE-MORE` (D0034,
  AMEND-PROOF), and the `NAV` list in `plugin/cli/tests/test_docs_site.py`
  moves to the new menu. No other approved AC changes.
- The Quick start's recorded output is a free CLI run committed under
  `docs/examples/`; no paid eval is run for it.
- Tests are stdlib text tests, check meaning not layout (headings and
  links, not line wrapping), and never run `mkdocs`. The strict build runs
  only in the docs workflow.
- The Comparison page states only facts read from each tool's own docs,
  with the date; no claim of "better", no benchmark.
- Non-goals: versioned docs; a per-tool page for each AI tool (the Install
  page has the table); a separate upgrade page (`install.md#upgrade`);
  a Workflows page; translations; videos or screenshots; a generated API
  reference of the Python modules; moving `review/README.md` into `docs/`
  (the site links to it on GitHub); a blog or changelog page on the site.

## Glossary

- **Docs site:** the MkDocs Material site built from `docs/` and served at
  `https://visieai.github.io/specone/` (DOCS-SITE).
- **Menu (`nav`):** the ordered list of pages in `mkdocs.yml`.
- **User-invocable skill:** a skill in `plugin/skills/` whose front matter
  does not set `user-invocable: false`; the others are internal steps of
  `/specone:spec`.
- **Codex skill:** a folder `specone-<name>` in
  `plugin/cli/src/specone/templates/skills/`, used as `$specone-<name>`.
- **Registered subcommand:** a command the CLI parser knows, as
  `specone --help` lists it.
- **Recorded run:** a real run of specone whose output is saved in the
  repo, not a hand-written example.
- **State:** where a spec is in its flow (`specone.state.STATES`).
- **Lane:** how much process a spec gets, quick or full
  (`specone.state.LANES`).
- **AC:** an acceptance criterion, one testable Given/When/Then with an ID.
- **Finding:** one problem a review records, with a severity
  (`specone.findings.SEVERITIES`).

## Open questions

None. Answered in spec review (2026-12-25):

- [x] Per-tool setup pages: no; the table stays on `install.md`.
- [x] Upgrading: no own page; `install.md#upgrade` (INSTALL-DIST-AC02).
- [x] Quick start example output: a recorded free CLI run committed under
  `docs/examples/`.
- [x] README shortening: not in this spec.

## History

- 2026-12-25: Created.
- 2026-12-25: Spec review applied: Codex skill forms only where a template exists (approve, waive give terminal commands); INSTALL-DIST dependency with upgrade and remove links; Workflows page dropped, USE_CASES.md gets one shape per job; README table linked, not copied; help group titles; one command per Quick start step with recorded output; index sends new users to Quick start; amend path for DOCS-SITE-AC02; relative README link; Concepts line limit; glossary terms; open questions answered.
- 2026-12-25: Build notes: Quick start blocks quote only lines from the recorded CLI run (owner's final audit); steps 2 to 4 show output only, and step 5 shows its one command, `specone status`, with its output; the recorded run stops before approval, so the done result is described in words. DOCS-SITE-AC02 amended through `specone amend DOCS-SITE --source DOCS-SITE-MORE`.
- 2026-12-25: Done (full lane); change note changes/2026-12-25-docs-site-more.md.
- 2026-12-27: Amended by DOCS-SITE-TIDY: DOCS-SITE-MORE-AC01, DOCS-SITE-MORE-AC02: the menu is DOCS-SITE-TIDY-AC07's and `docs/index.md` links Quick start, Install, Commands and the README (DOCS-SITE-TIDY-AC06); each Quick start output block is titled "CLI output", with its recorded file named in an HTML comment right before it instead of the block's first line (DOCS-SITE-TIDY-AC10). AC text unchanged.
- 2026-12-29: Amended by DOCS-SITE-TIDY: DOCS-SITE-MORE-AC01: `docs/index.md` also links the pages of its "Choose a task" table (DOCS-SITE-TIDY-AC06). AC text unchanged.
