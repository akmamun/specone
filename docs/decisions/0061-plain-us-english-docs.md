# D0061: User docs are plain US English, checked in make check

- Status: accepted
- Date: 2026-12-26
- Decided by: product owner (answers to the DOCS-PLAIN open questions,
  2026-12-25)
- Recorded by: DOCS-PLAIN (DOCS-PLAIN-AC01)

## Context

The owner asked for the README and the other user docs to agree with each
other and to read as plain English a person would write. Many sentences
were long, the README was over 3,600 words, and the same facts were
written out on several pages. Nothing told a contributor how to write a
doc, and nothing stopped filler words or British spelling from coming
back. D0013 sets the standards for code; the docs had none.

## Decision

1. User docs follow the Google developer documentation style guide and the
   Microsoft Writing Style Guide. The short rules live in the
   `## Writing docs` section of CONTRIBUTING.md: US English spelling,
   short sentences (aim for under 25 words, never over 40), active voice
   and "you", common words, one term for one thing, no filler and no em
   dashes, and code in code spans.
2. Each repeated fact has one home page. Other pages link to it, except
   the named copies that a test checks against the home (DOCS-PLAIN-AC03).
3. The README stays a GitHub overview of 2,500 words or fewer. The docs
   site holds the detail.
4. A stdlib test, `plugin/cli/tests/test_docs_plain.py`, runs in
   `make check`. It fails on a filler word, a British spelling or an em
   dash in the checked files. It also fails on a prose sentence over 40
   words in a rewritten page, except text an approved AC pins.
   `docs/cli-json.md` gets no sentence rule. The test does not only warn.
5. Internal docs keep their text: decisions, proposals, archive, history,
   research, PROGRESS.md, ROADMAP.md, pilot-notes.md and
   PROJECT_BRIEF.md. CHANGELOG entries before v0.33 stay as released.

## Consequences

- A doc change that adds filler, a British spelling or a long sentence
  fails CI, and the message names the file and line to fix.
- A new fact goes on its home page, and other pages link to it.
- The word list stays small and exact. Code spans and quotes are left
  out, so a failure is always a real fix.
- Skill and agent prompt text is out of scope; evals pin it.
