"""Tests for DOCS-PLAIN: plain, consistent user docs, checked in make check.

Reads the docs as plain text with the standard library only (no Markdown
library, no linter). The prose rules come from the spec: AC02 (filler and
British spelling), AC03 (one home per repeated fact) and AC04 (sentence
length, README size, headings and link targets kept).
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path
from typing import Any

from specone.state import STATES
from tests.test_docs_site import anchors, nav, read, slugify
from tests.test_smoke_docs import FENCE, INLINE_CODE, INLINE_LINK, REFERENCE, SCHEME, link_targets

REPO = Path(__file__).resolve().parents[3]
MKDOCS = REPO / "mkdocs.yml"
PYPROJECT = REPO / "plugin" / "cli" / "pyproject.toml"

# The commit before the rewrite (DOCS-PLAIN-AC04); recorded in the spec's History.
BASELINE = "63d99f2c"

ROOT_FILES = ["README.md", "CONTRIBUTING.md", "SECURITY.md", "review/README.md", "docs/README.md"]
NOT_REWRITTEN = {"docs/cli-json.md"}

# --- DOCS-PLAIN-AC02: the word list ------------------------------------------

PLAIN = {
    "seamless": "smooth, or drop it",
    "seamlessly": "smoothly, or drop it",
    "robust": "reliable, or say what it handles",
    "leverage": "use",
    "leverages": "uses",
    "leveraged": "used",
    "leveraging": "using",
    "delve": "look",
    "comprehensive": "full, or drop it",
    "ensure that": "make sure, or check",
    "it's worth noting": "drop it",
    "it is worth noting": "drop it",
    "utilize": "use",
    "in order to": "to",
    "furthermore": "also",
    "moreover": "also",
    "streamline": "simplify",
    "empower": "let",
    "cutting-edge": "new, or drop it",
    "effortless": "easy",
    "myriad": "many",
    "plethora": "many",
    "please note": "drop it",
    "crucial": "important, or drop it",
    "pivotal": "important, or drop it",
    "holistic": "whole, or drop it",
}
BRITISH = {
    "behaviour": "behavior",
    "colour": "color",
    "favour": "favor",
    "honour": "honor",
    "labour": "labor",
    "labelled": "labeled",
    "modelling": "modeling",
    "travelling": "traveling",
    "judgement": "judgment",
    "centre": "center",
    "catalogue": "catalog",
    "whilst": "while",
    "amongst": "among",
    "defence": "defense",
    "artefact": "artifact",
    "licence": "license",
}
for _stem in (
    "organis",
    "recognis",
    "realis",
    "analys",
    "initialis",
    "normalis",
    "prioritis",
    "summaris",
    "optimis",
    "customis",
    "minimis",
    "maximis",
    "serialis",
    "authoris",
):
    _us = _stem[:-1] + ("z" if _stem.endswith("s") else "")
    for _end in ("e", "es", "ed", "ing"):
        BRITISH[_stem + _end] = _us + _end
BANNED = {**PLAIN, **BRITISH}
# A whole word: a hyphen is a word break, so `non-robust` is caught (AC02).
# Spaces in a phrase match any run of white space, so a phrase wrapped across
# a line break is caught (AC02; the Constraints say line wrapping is ignored).
PHRASE = re.compile(
    r"(?<!\w)("
    + "|".join(re.escape(w).replace(r"\ ", r"\s+") for w in sorted(BANNED, key=len, reverse=True))
    + r")(?!\w)",
    re.IGNORECASE,
)
SPEC_ID = re.compile(r"\b[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+\b")
QUOTED = re.compile(r"\"[^\"\n]*\"|\u201c[^\u201d\n]*\u201d")
COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
EM_DASH = "\u2014"


# --- The checked and rewritten files -----------------------------------------


def nav_docs() -> list[str]:
    """The `docs/` files in the mkdocs.yml menu, in order (URLs skipped)."""
    pages = [p for _, paths in nav(read(MKDOCS)) for p in paths if not SCHEME.match(p)]
    return [f"docs/{p}" for p in pages if (REPO / "docs" / p).is_file()]


def checked_files() -> list[str]:
    """DOCS-PLAIN-AC02: the files whose prose the word check reads (CHANGELOG apart)."""
    return ROOT_FILES + nav_docs()


def rewritten_files() -> list[str]:
    """DOCS-PLAIN-AC04: the rewritten pages, every checked file but cli-json.md."""
    return [f for f in checked_files() if f not in NOT_REWRITTEN]


def unreleased(text: str) -> str:
    """The `## [Unreleased]` section of CHANGELOG.md, other lines blanked (line numbers kept)."""
    out: list[str] = []
    inside = False
    for line in text.splitlines():
        if line.startswith("## "):
            inside = line.startswith("## [Unreleased]")
        out.append(line if inside else "")
    return "\n".join(out)


def checked_texts() -> list[tuple[str, str]]:
    """(name, text) of every checked file, CHANGELOG as its Unreleased section."""
    texts = [(f, read(REPO / f)) for f in checked_files()]
    texts.append(("CHANGELOG.md", unreleased(read(REPO / "CHANGELOG.md"))))
    return texts


# --- The prose extractor -------------------------------------------------------


def prose_lines(text: str, code: str = "") -> list[tuple[int, str]]:
    """DOCS-PLAIN-AC02: (line number, prose) for each line a person reads as text.

    Leaves out fenced blocks, code spans (each replaced by `code`), link
    targets, reference definitions, `>` lines, text in double quotes and
    spec or AC IDs. HTML comments stay: AC02 does not leave them out.
    """
    out: list[tuple[int, str]] = []
    fence: str | None = None
    for number, line in enumerate(text.splitlines(), 1):
        match = FENCE.match(line)
        if fence is not None:
            if match and match.group(1)[0] == fence[0] and len(match.group(1)) >= len(fence):
                fence = None
            continue
        if match:
            fence = match.group(1)
            continue
        if line.lstrip().startswith(">") or REFERENCE.match(line):
            continue
        plain = INLINE_CODE.sub(f" {code} " if code else " ", line)
        plain = INLINE_LINK.sub("]", plain)
        plain = QUOTED.sub(" ", plain)
        plain = SPEC_ID.sub(" ", plain)
        out.append((number, plain))
    return out


def phrase_problems(name: str, text: str) -> list[str]:
    """DOCS-PLAIN-AC02: `<file>:<line>: <phrase> -> <form>` for each banned phrase or em dash."""
    problems: list[str] = []
    lines = prose_lines(text)
    # Join each run of adjacent prose lines, so a phrase wrapped across lines is found.
    runs: list[list[tuple[int, str]]] = []
    for number, line in lines:
        joins = runs and runs[-1][-1][0] == number - 1 and runs[-1][-1][1].strip()
        if joins and line.strip() and not LIST_ITEM.match(line):
            runs[-1].append((number, line))
        else:
            runs.append([(number, line)])
    for run in runs:
        joined = "\n".join(line for _, line in run)
        for match in PHRASE.finditer(joined):
            word = " ".join(match.group(1).split())
            number = run[joined.count("\n", 0, match.start())][0]
            problems.append(f"{name}:{number}: {word} -> {BANNED[word.lower()]}")
    for number, line in lines:
        if EM_DASH in line:
            problems.append(
                f"{name}:{number}: {EM_DASH} (em dash) -> a comma, colon or new sentence"
            )
    return problems


# --- DOCS-PLAIN-AC04: sentences -------------------------------------------------

LIST_ITEM = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
WORD = re.compile(r"\w")

# Sentences over 40 words that an approved AC pins verbatim: (AC ID, start of the sentence).
PINNED: tuple[tuple[str, str], ...] = (
    # GUARD-GAPS-THREE-AC04 (last And) pins this docs/security.md sentence word for word.
    ("GUARD-GAPS-THREE-AC04", "An HTTP body that curl or wget reads from a file"),
)


def paragraphs(text: str) -> list[tuple[int, str]]:
    """(first line, joined prose) per paragraph; table rows and headings dropped (AC04).

    HTML comments are dropped here, as AC04 says; any other line is prose.
    """
    text = COMMENT.sub(lambda m: "\n" * m.group(0).count("\n"), text)
    paras: list[tuple[int, str]] = []
    current: list[str] = []
    start = 0
    last = 0
    for number, line in prose_lines(text, code="code"):
        stripped = line.strip()
        gap = number != last + 1
        last = number
        if not stripped or stripped.startswith(("|", "#")):
            if current:
                paras.append((start, " ".join(current)))
            current = []
            continue
        if (gap or LIST_ITEM.match(line)) and current:
            paras.append((start, " ".join(current)))
            current = []
        if not current:
            start = number
        current.append(LIST_ITEM.sub("", stripped))
    if current:
        paras.append((start, " ".join(current)))
    return paras


def sentences(text: str) -> list[tuple[int, str, int]]:
    """DOCS-PLAIN-AC04: (line, sentence, words); a sentence ends at `.!?` + space."""
    out: list[tuple[int, str, int]] = []
    for start, para in paragraphs(text):
        for sentence in re.split(r"(?<=[.!?])\s+", " ".join(para.split())):
            words = sum(1 for token in sentence.split() if WORD.search(token))
            if words:
                out.append((start, sentence, words))
    return out


def pinned(sentence: str) -> bool:
    """True when the sentence is text an approved AC pins (PINNED)."""
    flat = " ".join(sentence.split())
    return any(flat.startswith(" ".join(start.split())) for _, start in PINNED)


# --- DOCS-PLAIN-AC04: headings and link targets ---------------------------------

WHATS_NEW = re.compile(r"(What's new in v)\S+")
WHATS_NEW_ANCHOR = re.compile(r"(#whats-new-in-v)\d+")

# Items a rewrite moved to the page that owns them. DOCS-SITE-TIDY-AC05 amends the
# DOCS-PLAIN-AC04 list to (page, heading or target) -> (home page, phrase): a move passes
# when the home page holds the phrase as a heading, a link target or text.
_LEARN = ("README.md", "## Learn more")
_SECURITY = ("README.md", "## Security and privacy")
_TEAM = ("docs/guide.md", "## In a team: someone else approves the spec, engineers build")
_CHANGELOG = ("CHANGELOG.md", "## [Unreleased]")
MOVES: dict[tuple[str, str], tuple[str, str]] = {
    # DOCS-SITE-TIDY-AC01: What's new goes; three small sections become one.
    ("README.md", "What's new in v<version>"): _CHANGELOG,
    ("README.md", "README.md#whats-new-in-v<version>"): _CHANGELOG,
    ("README.md", "Optional settings"): ("docs/guide.md", "## Optional settings"),
    ("README.md", "README.md#optional-settings"): _SECURITY,
    ("README.md", "Security and performance"): ("docs/security.md", "## Performance"),
    ("README.md", "README.md#security-and-performance"): _SECURITY,
    ("README.md", "Privacy"): ("docs/install.md", "## Network use"),
    ("README.md", "README.md#privacy"): _SECURITY,
    # DOCS-SITE-TIDY-AC02: the Commands subsections go to docs/commands.md.
    ("README.md", "In your AI tool"): ("docs/commands.md", "## Skills"),
    ("README.md", "In a terminal and CI"): ("docs/commands.md", "## CLI commands"),
    # DOCS-SITE-TIDY-AC04: the other install ways are install.md links.
    ("README.md", "Other ways to install"): ("docs/install.md", "## Team: git submodule"),
    ("README.md", "plugin/cli/src/specone/templates/AGENTS.md"): (
        "docs/install.md",
        "https://github.com/visieai/specone/blob/main/plugin/cli/src/specone/templates/AGENTS.md",
    ),
    # DOCS-SITE-TIDY-AC13: the cut example and How it works facts.
    ("README.md", "README.md#how-it-works"): ("README.md", "## How it works"),
    ("README.md", "docs/guide.md#what-you-do"): ("docs/guide.md", "## What you do"),
    (
        "README.md",
        "docs/troubleshooting.md#is-a-human-only-command-or-written-only-by-the-specone-cli",
    ): (
        "docs/concepts.md",
        "troubleshooting.md#is-a-human-only-command-or-written-only-by-the-specone-cli",
    ),
    # DOCS-SITE-TIDY-AC14: the team, support, contributing and license sections.
    ("README.md", "In a team"): _TEAM,
    ("README.md", "README.md#in-a-team"): _TEAM,
    ("README.md", "Support"): _LEARN,
    ("README.md", "README.md#support"): _LEARN,
    ("README.md", "Contributing"): _LEARN,
    ("README.md", "README.md#contributing"): _LEARN,
    ("README.md", "License"): _LEARN,
    ("README.md", "README.md#license"): _LEARN,
    ("README.md", "docs/spec-format.md"): ("docs/README.md", "(spec-format.md)"),
    ("README.md", "docs/USE_CASES.md"): ("docs/README.md", "(USE_CASES.md)"),
    ("README.md", "docs/cli-json.md"): ("docs/README.md", "(cli-json.md)"),
    # DOCS-PLAIN-AC04 (amended 2026-12-29): the text of both CI workflows moved to its own page.
    ("docs/install.md", "docs/guide.md#weekly-dependency-check"): (
        "docs/review-pull-requests.md",
        "## Weekly dependency check",
    ),
    ("docs/install.md", "docs/guide.md#pull-request-check"): (
        "docs/review-pull-requests.md",
        "## Pull request check",
    ),
    # DOCS-SITE-TIDY-AC06: the index link list moves to the menu.
    ("docs/index.md", "On this site"): ("mkdocs.yml", "nav:"),
    ("docs/index.md", "docs/concepts.md"): ("mkdocs.yml", "Concepts: concepts.md"),
    ("docs/index.md", "docs/USE_CASES.md"): ("mkdocs.yml", "Use cases: USE_CASES.md"),
    ("docs/index.md", "docs/guide.md"): ("mkdocs.yml", "How it works: guide.md"),
    ("docs/index.md", "docs/spec-format.md"): ("mkdocs.yml", "Spec format: spec-format.md"),
    ("docs/index.md", "docs/cli-json.md"): ("mkdocs.yml", "JSON output: cli-json.md"),
    ("docs/index.md", "docs/contract.md"): ("mkdocs.yml", "Stability: contract.md"),
    ("docs/index.md", "docs/security.md"): ("mkdocs.yml", "Security: security.md"),
    ("docs/index.md", "docs/troubleshooting.md"): (
        "mkdocs.yml",
        "Troubleshooting: troubleshooting.md",
    ),
    ("docs/index.md", "docs/faq.md"): ("mkdocs.yml", "FAQ: faq.md"),
    ("docs/index.md", "docs/comparison.md"): ("mkdocs.yml", "Comparison: comparison.md"),
    ("docs/index.md", "https://github.com/visieai/specone/blob/main/CHANGELOG.md"): (
        "mkdocs.yml",
        "Changelog: https://github.com/visieai/specone/blob/main/CHANGELOG.md",
    ),
}


# The README's logo and badges are HTML (centered); they are a heading and links too.
HTML_H1 = re.compile(
    r"<h1\b[^>]*>\s*(?:<picture>\s*(?:<source\b[^>]*>\s*)*)?"
    r'<img\b[^>]*\balt="([^"]*)"[^>]*>\s*(?:</picture>\s*)?</h1>'
)
HTML_TARGET = re.compile(r'<(?:a|img)\b[^>]*\b(?:href|src)="([^"]*)"')


def headings(text: str) -> list[str]:
    """The `#` headings of a page outside fences, the What's new version normalized.

    An HTML `<h1>` whose only content is an image counts by the image's `alt` text.
    """
    found: list[str] = []
    fence: str | None = None
    for line in text.splitlines():
        match = FENCE.match(line)
        if match:
            fence = None if fence and match.group(1)[0] == fence else (fence or match.group(1)[0])
            continue
        heading = re.match(r"^#{1,6}\s+(.*?)\s*#*\s*$", line)
        if heading and not fence:
            found.append(WHATS_NEW.sub(r"\1<version>", heading.group(1)))
    return found + HTML_H1.findall(text)


def targets(page: str, text: str) -> set[str]:
    """Link targets of a page, relative ones as repo paths, the What's new anchor normalized."""
    out: set[str] = set()
    for target in [*link_targets(text), *HTML_TARGET.findall(text)]:
        target = target.strip()
        if not target:
            continue
        if not SCHEME.match(target):
            path, sep, anchor = target.partition("#")
            base = (REPO / page).parent
            resolved = (base / path).resolve() if path else (REPO / page).resolve()
            try:
                rel = resolved.relative_to(REPO.resolve()).as_posix()
            except ValueError:
                rel = path
            target = rel + (sep + anchor if sep else "")
        out.add(WHATS_NEW_ANCHOR.sub(r"\1<version>", target))
    return out


def baseline_text(page: str) -> str | None:
    """The page at BASELINE, or None when git or the commit is missing."""
    git = shutil.which("git")
    if not git:
        return None
    result = subprocess.run(
        [git, "show", f"{BASELINE}:{page}"], cwd=REPO, capture_output=True, text=True, check=False
    )
    return result.stdout if result.returncode == 0 else None


# --- DOCS-PLAIN-AC03: facts ------------------------------------------------------


def python_min() -> str:
    """The lowest Python version from `requires-python` in plugin/cli/pyproject.toml."""
    match = re.search(r'(?m)^requires-python\s*=\s*">=\s*(\d+\.\d+)"', read(PYPROJECT))
    assert match, "requires-python not found"
    return match.group(1)


def blocks(text: str) -> list[str]:
    """Runs of non-blank lines (a list counts as one block)."""
    return [b for b in re.split(r"\n\s*\n", text) if b.strip()]


def has_all_states(block: str) -> bool:
    """True when a block names every spec state in a code span."""
    spans = set(re.findall(r"`([a-z_]+)`", block))
    return all(state in spans for state in STATES)


def install_lines(text: str) -> list[str]:
    """Plugin install and `uv tool install` lines in code spans or fences."""
    found: list[str] = []
    fence: str | None = None
    for line in text.splitlines():
        match = FENCE.match(line)
        if match:
            fence = None if fence else match.group(1)
            continue
        code = [line] if fence else re.findall(r"`([^`]+)`", line)
        for piece in code:
            if re.search(r"(^|\s)(/plugin install|claude plugin install|uv tool install)\b", piece):
                found.append(piece.strip())
    return found


# DOCS-PLAIN-AC03: troubleshooting.md sections that hold an INSTALL-DIST-AC02 fix.
INSTALL_FIX_SECTIONS = (
    "The Claude Code commands are missing or old after an update",
    '"source doesn\'t match its extraKnownMarketplaces entry"',
    "A project install stays on an older release",
)


def stray_install_lines(text: str) -> list[str]:
    """DOCS-PLAIN-AC03: troubleshooting.md install lines outside the allowed places.

    Allowed: a heading, a section with an INSTALL-DIST fix, and a link-back
    paragraph (one that links install.md).
    """
    found: list[str] = []
    for section in re.split(r"(?m)^(?=## )", text):
        title = section.splitlines()[0][3:].strip() if section.startswith("## ") else ""
        if title in INSTALL_FIX_SECTIONS:
            continue
        for block in blocks(section):
            if "](install.md" in block:
                continue
            body = "\n".join(ln for ln in block.splitlines() if not ln.startswith("#"))
            found += install_lines(body)
    return found


def is_tools_table(header: str) -> bool:
    """True for the header row of the supported AI tools table."""
    cells = [c.strip().lower() for c in header.strip().strip("|").split("|")]
    return bool(cells) and cells[0] == "tool" and "`--tools` name" in cells


# --- DOCS-PLAIN-AC05: the two review rounds ---------------------------------------

SPEC_DIR = REPO / "specs" / "features" / "docs-plain"
# The plan tasks of the two reviews: 3.1 the fresh review, 3.2 the final review.
REVIEW_TASKS = ("3.1", "3.2")
AFTER_REVIEW = ("verifying", "done")


def review_problems(state: str, sarif: dict[str, Any] | None) -> list[str]:
    """DOCS-PLAIN-AC05: what is missing from review.sarif once the spec is past review.

    Before `verifying` nothing is required. From `verifying` on, the fresh review
    (the end review's spec-compliance lens) and the final review (task 3.2) are
    both recorded, and no finding is open.
    """
    if state not in AFTER_REVIEW:
        return []
    if sarif is None:
        return ["review.sarif is missing"]
    run = (sarif.get("runs") or [{}])[0]
    last = (run.get("properties") or {}).get("last_review") or {}
    problems: list[str] = []
    if "spec-compliance" not in (last.get("lenses") or {}):
        problems.append("no fresh review: the spec-compliance lens is not recorded")
    if not (last.get("task_rounds") or {}).get(REVIEW_TASKS[1]):
        problems.append(f"no final review: task {REVIEW_TASKS[1]} has no review round")
    for result in run.get("results") or []:
        props = result.get("properties") or {}
        if props.get("status") == "open":
            problems.append(f"finding {props.get('id')} is open")
    return problems


def self_check(state: str, sarif: dict[str, Any] | None) -> tuple[str | None, list[str]]:
    """DOCS-PLAIN-AC05: the check on this spec's own review.sarif, as (skip reason, problems).

    The check runs only once the spec is done: while it is open for a fix or a
    review, its review.sarif may hold open findings, so the test skips.
    """
    if state != "done":
        return (f"DOCS-PLAIN-AC05: checked at done; this spec is {state or 'unknown'}", [])
    return (None, review_problems(state, sarif))


# --- Tests -----------------------------------------------------------------------


class WritingGuideTest(unittest.TestCase):
    """DOCS-PLAIN-AC01: CONTRIBUTING has a short writing guide."""

    def section(self) -> tuple[list[str], list[str]]:
        text = read(REPO / "CONTRIBUTING.md")
        order = re.findall(r"(?m)^## (.+)$", text)
        match = re.search(r"(?ms)^## Writing docs\s*$(.*?)(?=^## |\Z)", text)
        self.assertIsNotNone(match, "CONTRIBUTING.md has no `## Writing docs` section")
        body = [ln for ln in match.group(1).splitlines() if ln.strip()]  # type: ignore[union-attr]
        return order, body

    def test_DOCS_PLAIN_AC01_next_to_code_style_with_both_links(self) -> None:
        # DOCS-PLAIN-AC01: the section sits next to Code style and links both style guides.
        order, body = self.section()
        style = order.index("Code style (D0013)")
        writing = order.index("Writing docs")
        self.assertEqual(abs(style - writing), 1, order)
        text = "\n".join(body)
        self.assertIn("https://developers.google.com/style", text)
        self.assertIn("https://learn.microsoft.com/style-guide/welcome/", text)

    def test_DOCS_PLAIN_AC01_rules_in_25_lines(self) -> None:
        # DOCS-PLAIN-AC01: the rules, in at most 25 lines.
        _, body = self.section()
        self.assertLessEqual(len(body), 25, f"{len(body)} lines")
        text = " ".join(" ".join(body).split()).lower()
        for rule in (
            "us english",
            "25 words",
            "40",
            "active voice",
            "you",
            "common words",
            "one term",
            "concepts",
            "glossary",
            "filler",
            "hedge",
            "em dash",
            "one home",
            "code span",
        ):
            self.assertIn(rule, text, rule)

    def test_DOCS_PLAIN_AC01_names_the_checks_and_failure_line(self) -> None:
        # DOCS-PLAIN-AC01: make check runs the AC02 check and AC04 sentence rule; the failure line.
        _, body = self.section()
        text = " ".join(" ".join(body).split())
        self.assertIn("make check", text)
        self.assertIn("DOCS-PLAIN-AC02", text)
        self.assertIn("DOCS-PLAIN-AC04", text)
        self.assertIn("<file>:<line>: <phrase>", text)


class WordCheckTest(unittest.TestCase):
    """DOCS-PLAIN-AC02: make check fails on filler and British spelling."""

    def test_DOCS_PLAIN_AC02_checked_files_have_no_banned_phrase(self) -> None:
        # DOCS-PLAIN-AC02: no filler phrase, British spelling or em dash in checked prose.
        problems: list[str] = []
        for name, text in checked_texts():
            problems += phrase_problems(name, text)
        self.assertEqual(problems, [], "\n" + "\n".join(problems))

    def test_DOCS_PLAIN_AC02_checked_files_follow_mkdocs_nav(self) -> None:
        # DOCS-PLAIN-AC02: the nav pages that are docs/ files are checked, the Changelog URL is not.
        files = checked_files()
        for page in ("docs/index.md", "docs/install.md", "docs/cli-json.md", "docs/comparison.md"):
            self.assertIn(page, files)
        self.assertFalse(any(SCHEME.match(f) for f in files))
        self.assertEqual(files[:5], ROOT_FILES)

    def test_DOCS_PLAIN_AC02_fixed_sample(self) -> None:
        # DOCS-PLAIN-AC02: the phrase is left out of code, fences, quotes, blockquotes and IDs.
        sample = "\n".join(
            [
                "Use `behaviour` in code.",
                "```",
                "behaviour",
                "```",
                "> behaviour in a quote block",
                'The CLI prints "no behaviour found".',
                "See INPUT-ROBUST-AC02.",
                "[a link](docs/behaviour.md)",
            ]
        )
        self.assertEqual(phrase_problems("sample.md", sample), [])
        bad = phrase_problems("sample.md", sample + "\nThe behaviour is robust \u2014 really.")
        self.assertEqual(
            bad,
            [
                "sample.md:9: behaviour -> behavior",
                "sample.md:9: robust -> reliable, or say what it handles",
                "sample.md:9: \u2014 (em dash) -> a comma, colon or new sentence",
            ],
        )

    def test_DOCS_PLAIN_AC02_comments_and_hyphen_joined_words_fail(self) -> None:
        # DOCS-PLAIN-AC02: an HTML comment is prose for AC02, and a hyphen is a word break.
        text = "<!-- a seamless note -->\nA non-robust, well-organised page."
        found = [p.split(": ", 1)[1] for p in phrase_problems("s.md", text)]
        self.assertEqual(
            found,
            [
                "seamless -> smooth, or drop it",
                "robust -> reliable, or say what it handles",
                "organised -> organized",
            ],
        )

    def test_DOCS_PLAIN_AC02_word_forms_and_cancelled(self) -> None:
        # DOCS-PLAIN-AC02: -ise forms with endings are caught; `cancelled` is allowed.
        text = "We customised it, organising files. In order to win. It was cancelled."
        found = [p.split(": ", 1)[1] for p in phrase_problems("s.md", text)]
        self.assertEqual(
            found, ["customised -> customized", "organising -> organizing", "In order to -> to"]
        )

    def test_DOCS_PLAIN_AC02_phrase_wrapped_across_lines_fails(self) -> None:
        # DOCS-PLAIN-AC02: line wrapping is ignored, so a wrapped phrase is still found.
        text = "Run it in order\nto win. Please\nnote this.\n\n- ensure\n- that"
        found = phrase_problems("s.md", text)
        self.assertEqual(
            found, ["s.md:1: in order to -> to", f"s.md:2: Please note -> {BANNED['please note']}"]
        )

    def test_DOCS_PLAIN_AC02_changelog_only_unreleased(self) -> None:
        # DOCS-PLAIN-AC02: only the `## [Unreleased]` section of CHANGELOG.md is read.
        text = (
            "# Changelog\n\n## [Unreleased]\n\n- new behaviour\n\n## [0.1.0]\n\n- old behaviour\n"
        )
        self.assertEqual(
            phrase_problems("CHANGELOG.md", unreleased(text)),
            ["CHANGELOG.md:5: behaviour -> behavior"],
        )


class FactHomeTest(unittest.TestCase):
    """DOCS-PLAIN-AC03: each repeated fact has one home."""

    def test_DOCS_PLAIN_AC03_python_copies_equal_requires_python(self) -> None:
        # DOCS-PLAIN-AC03: the named Python copies equal requires-python.
        version = python_min()
        readme = read(REPO / "README.md")
        badge = next(ln for ln in readme.splitlines() if "img.shields.io/badge/python" in ln)
        self.assertIn(f"Python {version}+", badge)
        self.assertIn(f"python-{version}%2B", badge)
        for page in ("README.md", "CONTRIBUTING.md", "docs/quickstart.md", "docs/install.md"):
            text = read(REPO / page)
            named = re.findall(r"Python (3\.\d+)", text)
            self.assertIn(version, named, page)
            self.assertEqual(set(named), {version}, page)
        requirements = re.search(r"(?ms)^## Requirements\s*$(.*?)(?=^## )", readme)
        self.assertIsNotNone(requirements)
        self.assertIn(f"Python {version} or newer", requirements.group(1))  # type: ignore[union-attr]

    def test_DOCS_PLAIN_AC03_troubleshooting_python_only_in_launcher_heading(self) -> None:
        # DOCS-PLAIN-AC03: troubleshooting.md names the Python version only in the heading
        # that quotes the launcher message; the page body links install.md.
        version = python_min()
        lines = read(REPO / "docs" / "troubleshooting.md").splitlines()
        heading = [ln for ln in lines if ln.startswith("#") and re.search(r"Python 3\.\d+", ln)]
        self.assertEqual(heading, [f'## "specone needs Python {version} or newer"'])
        body = [ln for ln in lines if not ln.startswith("#") and re.search(r"Python 3\.\d+", ln)]
        self.assertEqual(body, [])

    def test_DOCS_PLAIN_AC03_claude_code_version_equals_install_md(self) -> None:
        # DOCS-PLAIN-AC03: each lowest Claude Code version in the README is one install.md names.
        install = set(re.findall(r"\b2\.\d+\.\d+\b", read(REPO / "docs" / "install.md")))
        # Every `X.Y.Z or later` in a sentence that names Claude Code, wrapped or not.
        body = " ".join(read(REPO / "README.md").split())
        readme = [
            version
            for sentence in re.findall(r"Claude Code\b(.*?)(?:\.\s|$)", body)
            for version in re.findall(r"\b(\d+\.\d+\.\d+) or later", sentence)
        ]
        self.assertTrue(readme, "the README names no lowest Claude Code version")
        for version in readme:
            self.assertIn(version, install)

    def test_DOCS_PLAIN_AC03_states_in_guide_equal_state_module(self) -> None:
        # DOCS-PLAIN-AC03: guide.md's state list keeps the order of specone.state.STATES.
        guide = [b for b in blocks(read(REPO / "docs" / "guide.md")) if has_all_states(b)]
        self.assertEqual(len(guide), 1, "guide.md should hold one full state list")
        names = [n for n in re.findall(r"`([a-z_]+)`", guide[0]) if n in STATES]
        order = list(dict.fromkeys(names))
        self.assertEqual(order, list(STATES))

    def test_DOCS_PLAIN_AC03_no_fact_outside_its_home(self) -> None:
        # DOCS-PLAIN-AC03: install lines, the tools table and the state list stay in their homes.
        problems: list[str] = []
        for name, text in checked_texts():
            if name == "docs/troubleshooting.md":
                problems += [f"{name}: install line {line!r}" for line in stray_install_lines(text)]
            elif name == "docs/index.md":
                # DOCS-SITE-TIDY-AC06 amends DOCS-PLAIN-AC03: the home page holds one named
                # copy of the plugin line, equal to install.md, and no other install line.
                install = install_lines(read(REPO / "docs" / "install.md"))
                lines = install_lines(text)
                plugin = [ln for ln in lines if "/plugin install" in ln and ln in install]
                if len(plugin) != 1 or len(lines) != 1:
                    problems.append(f"{name}: install lines {lines!r}, want the one plugin line")
            elif name not in ("docs/install.md", "README.md"):
                problems += [f"{name}: install line {line!r}" for line in install_lines(text)]
            if name != "docs/install.md":
                problems += [
                    f"{name}: tools table" for ln in text.splitlines() if is_tools_table(ln)
                ]
            if name not in ("docs/concepts.md", "docs/guide.md", "docs/cli-json.md"):
                problems += [f"{name}: full state list" for b in blocks(text) if has_all_states(b)]
        self.assertEqual(problems, [], "\n" + "\n".join(problems))

    def test_DOCS_PLAIN_AC03_troubleshooting_install_line_rule_on_a_sample(self) -> None:
        # DOCS-PLAIN-AC03: a stray install line in troubleshooting.md fails; the heading,
        # an INSTALL-DIST fix section and a link-back paragraph pass.
        sample = (
            "## `x` after `uv tool install`\n\nText.\n\n"
            "## A project install stays on an older release\n\n"
            "Run `claude plugin install specone@specone --scope project`.\n\n"
            "## Everyday situations\n\n"
            "Run the `uv tool install` line again\n([install.md](install.md)).\n\n"
            "## Other\n\nRun `uv tool install specone`.\n"
        )
        self.assertEqual(stray_install_lines(sample), ["uv tool install specone"])

    def test_DOCS_PLAIN_AC03_readme_install_lines_are_the_named_copies(self) -> None:
        # DOCS-PLAIN-AC03: the README keeps one plugin line and one uv line, both as in install.md.
        install = install_lines(read(REPO / "docs" / "install.md"))
        readme = install_lines(read(REPO / "README.md"))
        plugin = [ln for ln in readme if "plugin install" in ln]
        uv = [ln for ln in readme if "uv tool install" in ln]
        self.assertEqual(len(plugin), 1, readme)
        self.assertEqual(len(uv), 1, readme)
        for line in plugin + uv:
            self.assertIn(line, install)

    def test_DOCS_PLAIN_AC03_supported_tools_links_resolve(self) -> None:
        # DOCS-PLAIN-AC03: every link to `#supported-ai-tools` names a real heading.
        problems: list[str] = []
        found = 0
        for name, text in checked_texts():
            for target in link_targets(text):
                path, _, anchor = target.strip().partition("#")
                if anchor != "supported-ai-tools" or SCHEME.match(path):
                    continue
                found += 1
                page = ((REPO / name).parent / path).resolve() if path else (REPO / name)
                if not page.is_file() or anchor not in anchors(page):
                    problems.append(f"{name}: {target}")
        self.assertGreater(found, 0)
        self.assertEqual(problems, [])
        self.assertIn("supported-ai-tools", anchors(REPO / "README.md"))
        self.assertEqual(slugify("Supported AI tools"), "supported-ai-tools")


class PlainRewriteTest(unittest.TestCase):
    """DOCS-PLAIN-AC04: the docs are rewritten in plain US English."""

    def test_DOCS_PLAIN_AC04_no_sentence_over_40_words(self) -> None:
        # DOCS-PLAIN-AC04: no prose sentence over 40 words in a rewritten page, pinned text apart.
        problems = [
            f"{page}:{line}: {words} words: {sentence[:60]}..."
            for page in rewritten_files()
            for line, sentence, words in sentences(read(REPO / page))
            if words > 40 and not pinned(sentence)
        ]
        self.assertEqual(problems, [], "\n" + "\n".join(problems))

    def test_DOCS_PLAIN_AC04_sentence_rule_sample(self) -> None:
        # DOCS-PLAIN-AC04: tables, headings and comments are dropped; a code span is one word.
        sample = "\n".join(
            [
                "# A heading with many words " + "word " * 50,
                "| a | " + "cell " * 50 + "|",
                "<!-- " + "hidden " * 50 + "-->",
                "Run `" + "x " * 50 + "` now. Short one!",
                "- an item",
                "- another item",
            ]
        )
        found = [(s, n) for _, s, n in sentences(sample)]
        self.assertEqual(
            found, [("Run code now.", 3), ("Short one!", 2), ("an item", 2), ("another item", 2)]
        )
        long = "This " + "word " * 41 + "ends."
        self.assertEqual([n for _, _, n in sentences(long)], [43])

    def test_DOCS_PLAIN_AC04_readme_2500_words(self) -> None:
        # DOCS-PLAIN-AC04: the README is 2,500 words or fewer (`wc -w`).
        words = len(read(REPO / "README.md").split())
        self.assertLessEqual(words, 2500, f"README.md has {words} words")

    def test_DOCS_PLAIN_AC04_headings_and_links_kept(self) -> None:
        # DOCS-PLAIN-AC04: every heading and link target of BASELINE stays, or moves as listed.
        problems: list[str] = []
        compared = 0
        for page in rewritten_files():
            old = baseline_text(page)
            if old is None:
                if baseline_text("README.md") is None:
                    self.skipTest(f"git or commit {BASELINE} is missing")
                continue  # a page added after the baseline
            compared += 1
            text = read(REPO / page)
            now = set(headings(text)) | targets(page, text)
            for item in headings(old) + sorted(targets(page, old)):
                if item in now:
                    continue
                moved = MOVES.get((page, item))
                if moved is None:
                    problems.append(f"{page}: {item!r} is gone")
                    continue
                # DOCS-SITE-TIDY-AC05: the home page holds the phrase as a heading,
                # a link target or text.
                home, phrase = moved
                other = read(REPO / home)
                bare = phrase.lstrip("#").strip()
                if not (
                    bare in headings(other) or phrase in targets(home, other) or phrase in other
                ):
                    problems.append(f"{page}: {item!r} moved to {home}, which lacks {phrase!r}")
        self.assertGreater(compared, 0)
        self.assertEqual(problems, [], "\n" + "\n".join(problems))

    def test_DOCS_PLAIN_AC04_install_links_go_straight_to_the_ci_text(self) -> None:
        # DOCS-PLAIN-AC04 (amended 2026-12-29): install.md links the page that holds the text.
        links = targets("docs/install.md", read(REPO / "docs/install.md"))
        for anchor in ("weekly-dependency-check", "pull-request-check"):
            with self.subTest(anchor=anchor):
                self.assertIn(f"docs/review-pull-requests.md#{anchor}", links)
                self.assertNotIn(f"docs/guide.md#{anchor}", links)


class ReviewRoundsTest(unittest.TestCase):
    """DOCS-PLAIN-AC05: a fresh review, then a final review."""

    def test_DOCS_PLAIN_AC05_plan_has_both_reviews(self) -> None:
        # DOCS-PLAIN-AC05: design.md plans the fresh review (3.1) and the final review (3.2).
        design = read(SPEC_DIR / "design.md")
        for task in REVIEW_TASKS:
            line = re.search(rf"(?m)^- \[[ x]\] {re.escape(task)} .*$", design)
            self.assertIsNotNone(line, f"design.md has no task {task}")
            self.assertIn("DOCS-PLAIN-AC05", line.group(0))  # type: ignore[union-attr]

    def test_DOCS_PLAIN_AC05_review_rounds_rule(self) -> None:
        # DOCS-PLAIN-AC05: from verifying on, both reviews are recorded and nothing is open.
        both = {
            "runs": [
                {
                    "properties": {
                        "last_review": {
                            "lenses": {"spec-compliance": "c1", "security": "c1"},
                            "task_rounds": {"3.2": [{"commit": "c2"}]},
                        }
                    },
                    "results": [{"properties": {"id": "F1", "status": "fixed"}}],
                }
            ]
        }
        self.assertEqual(review_problems("reviewing", None), [])
        self.assertEqual(review_problems("verifying", both), [])
        self.assertEqual(review_problems("done", None), ["review.sarif is missing"])
        no_final = json.loads(json.dumps(both))
        no_final["runs"][0]["properties"]["last_review"]["task_rounds"] = {}
        self.assertEqual(
            review_problems("verifying", no_final),
            ["no final review: task 3.2 has no review round"],
        )
        no_fresh = json.loads(json.dumps(both))
        no_fresh["runs"][0]["properties"]["last_review"]["lenses"] = {"security": "c1"}
        self.assertEqual(
            review_problems("done", no_fresh),
            ["no fresh review: the spec-compliance lens is not recorded"],
        )
        still_open = json.loads(json.dumps(both))
        still_open["runs"][0]["results"][0]["properties"]["status"] = "open"
        self.assertEqual(review_problems("done", still_open), ["finding F1 is open"])

    def test_DOCS_PLAIN_AC05_self_check_skips_until_done(self) -> None:
        # DOCS-PLAIN-AC05: the self-check on this spec's own review.sarif runs only at done.
        open_finding = {"runs": [{"results": [{"properties": {"id": "F1", "status": "open"}}]}]}
        skip, problems = self_check("reviewing", open_finding)
        self.assertIsNotNone(skip)
        self.assertIn("DOCS-PLAIN-AC05", skip or "")
        self.assertEqual(problems, [])
        skip, problems = self_check("done", open_finding)
        self.assertIsNone(skip)
        self.assertIn("finding F1 is open", problems)

    def test_DOCS_PLAIN_AC05_this_spec_has_both_reviews(self) -> None:
        # DOCS-PLAIN-AC05: this spec's own review.sarif follows the rule once it is done.
        state = json.loads(read(SPEC_DIR / "state.json")).get("state", "")
        path = SPEC_DIR / "review.sarif"
        sarif = json.loads(read(path)) if path.is_file() else None
        skip, problems = self_check(state, sarif)
        if skip:
            self.skipTest(skip)
        self.assertEqual(problems, [])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
