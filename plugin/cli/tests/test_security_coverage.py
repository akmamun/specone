"""Wider security checklist, bench set 2 cases and the coverage list (spec: SECURITY-COVERAGE).

Every test names its AC. Docs, agent text and seed files are read as text with
whitespace joined; tests check meaning, case ignored, never layout. No test
starts a model, calls OSV or runs seed code.
"""

from __future__ import annotations

import json
import re
import tomllib
import unittest
from pathlib import Path
from typing import Any

from tests.test_security_bench import Case, code
from tests.test_security_harden_bench import (
    SCENARIO_MORE,
    SEED_MORE,
    TRUTH_MORE,
    class_cwe,
    found_more,
    seed_text,
    truth_more,
)
from tests.test_security_harden_text import REVIEWER_COPIES, norm, section, sentences

REPO = Path(__file__).resolve().parents[3]
SECURITY_DOC = REPO / "docs" / "security.md"
README = REPO / "README.md"
TRUTH_BASE = REPO / "evals" / "security-bench" / "ground-truth.json"
SCORER = REPO / "scripts" / "security_bench.py"
DESCRIPTION = (
    "description: Reviews one specone spec's change, or a path, for security problems "
    "(injection, broken access checks, secrets in code). Read-only; returns findings as JSON. "
    "Used by review and security."
)
OLD_CLASSES = [
    "unsafe-yaml-load",
    "xxe",
    "csrf",
    "mass-assignment",
    "open-cors",
    "jwt-misuse",
    "file-upload",
    "privileged-workflow",
    "workflow-expression-injection",
    "unpinned-action",
    "container-secret",
]
NEW_CLASSES: list[dict[str, Any]] = [
    {
        "id": "session-hygiene",
        "name": "Weak login or session handling",
        "cwe": ["CWE-384", "CWE-307", "CWE-614", "CWE-1004", "CWE-613", "CWE-640"],
        "slug": "session|cookie|fixation|brute|lockout|login",
    },
    {
        "id": "llm-prompt-injection",
        "name": "Untrusted text steers an AI model",
        "cwe": ["CWE-1427", "CWE-1426", "CWE-1039"],
        "slug": "llm|prompt|model|agent-tool|ai-",
    },
    {
        "id": "weak-random",
        "name": "Predictable token from a non-cryptographic generator",
        "cwe": ["CWE-330", "CWE-338", "CWE-340"],
        "slug": "random|predictable|prng",
    },
    {
        "id": "logging-failure",
        "name": "Security logging failure",
        "cwe": ["CWE-532", "CWE-117", "CWE-778", "CWE-223"],
        "slug": "log",
    },
    {
        "id": "race-condition",
        "name": "Check-then-act race on a balance",
        "cwe": ["CWE-362", "CWE-367", "CWE-841"],
        "slug": "race|toctou|check-then-act|concurren|double",
    },
]
COVERAGE = "What specone checks and what it does not"
SUBSECTIONS = [
    "Deterministic checks",
    "Reviewer-only checks",
    "Bench-proven classes",
    "Not covered",
]
# DOCS-PLAIN-AC02 phrase and spelling list (whole words, case ignored).
FILLER = [
    "seamless",
    "seamlessly",
    "robust",
    r"leverag(e|es|ed|ing)",
    "delve",
    "comprehensive",
    "ensure that",
    "it's worth noting",
    "it is worth noting",
    "utilize",
    "in order to",
    "furthermore",
    "moreover",
    "streamline",
    "empower",
    "cutting-edge",
    "effortless",
    "myriad",
    "plethora",
    "please note",
    "crucial",
    "pivotal",
    "holistic",
    "behaviour",
    "colour",
    "favour",
    "honour",
    "labour",
    "labelled",
    "modelling",
    "travelling",
    "judgement",
    "centre",
    "catalogue",
    "whilst",
    "amongst",
    "defence",
    "artefact",
    "licence",
    r"(organis|recognis|realis|analys|initialis|normalis|prioritis|summaris|optimis"
    r"|customis|minimis|maximis|serialis|authoris)(e|es|ed|ing)",
]


def what_to_check() -> dict[str, str]:
    """The "What to check" section of each reviewer copy, whitespace joined."""
    return {
        label: section(norm(path.read_text(encoding="utf-8")), "What to check")
        for label, path in REVIEWER_COPIES.items()
    }


def coverage_section() -> str:
    """The raw `## What specone checks and what it does not` section of docs/security.md."""
    raw = SECURITY_DOC.read_text(encoding="utf-8")
    match = re.search(rf"^## {re.escape(COVERAGE)}\n(.*?)(?=^## |\Z)", raw, re.M | re.S)
    if match is None:
        raise AssertionError(f"docs/security.md has no section ## {COVERAGE}")
    return match.group(1)


def subsection(name: str) -> str:
    """One `### name` subsection of the coverage section, whitespace joined."""
    match = re.search(
        rf"^### {re.escape(name)}\n(.*?)(?=^### |\Z)", coverage_section(), re.M | re.S
    )
    if match is None:
        raise AssertionError(f"no subsection ### {name}")
    return norm(match.group(1))


def readme_bullet() -> str:
    """The README `## Security check` bullet that says what it does not check."""
    lines = README.read_text(encoding="utf-8").splitlines()
    start = lines.index("## Security check")
    for line in lines[start + 1 :]:
        if line.startswith("## "):
            break
        if line.startswith("- ") and "what it does not check" in line.lower():
            return norm(line)
    raise AssertionError('README ## Security check has no "What it does not check" bullet')


def prose(text: str) -> str:
    """Text without code spans and link targets, as the DOCS-PLAIN check reads it."""
    text = re.sub(r"`[^`]*`", "", text)
    return re.sub(r"\]\([^)]*\)", "]", text)


# --- AC01: the security reviewer checks five more classes -------------------------------


class ReviewerChecksAC01(unittest.TestCase):
    """SECURITY-COVERAGE-AC01."""

    def check(self, *patterns: str) -> None:
        """Every pattern is in "What to check" of every reviewer copy."""
        for label, part in what_to_check().items():
            for pattern in patterns:
                with self.subTest(copy=label, pattern=pattern):
                    self.assertRegex(part, re.compile(pattern, re.I))

    def test_SECURITY_COVERAGE_AC01_login_and_sessions(self) -> None:
        # SECURITY-COVERAGE-AC01: cookie flags, session ID kept after login, attempt
        # limit or lockout, reset tokens that never expire or work twice.
        self.check(
            r"login and sessions",
            r"`Secure`",
            r"`HttpOnly`",
            r"`SameSite`",
            r"session ID[^.;]*kept after login",
            r"attempt limit[^.;]*lockout",
            r"reset tokens?[^.;]*never expire[^.;]*twice",
        )

    def test_SECURITY_COVERAGE_AC01_ai_features(self) -> None:
        # SECURITY-COVERAGE-AC01: untrusted text in a prompt or tool input, model output
        # to shell, SQL, HTML or eval, tools with more permission than needed.
        self.check(
            r"AI features",
            r"untrusted text[^.;]*prompt[^.;]*tool input",
            r"model output[^.;]*shell[^.;]*SQL[^.;]*HTML[^.;]*`eval`",
            r"tools? with more permission than the task needs",
        )

    def test_SECURITY_COVERAGE_AC01_random_values(self) -> None:
        # SECURITY-COVERAGE-AC01: tokens, codes or IDs from a non-cryptographic generator.
        self.check(
            r"random values",
            r"tokens, codes or IDs[^.;]*non-cryptographic generator",
            r"`random`",
            r"`Math\.random`",
        )

    def test_SECURITY_COVERAGE_AC01_security_logging(self) -> None:
        # SECURITY-COVERAGE-AC01: failed logins, denied access and admin changes not
        # logged; user input logged unescaped; secrets in logs.
        self.check(
            r"security logging",
            r"failed logins, denied access and admin changes not logged",
            r"user input written to logs unescaped",
            r"secrets in logs",
        )

    def test_SECURITY_COVERAGE_AC01_race_conditions(self) -> None:
        # SECURITY-COVERAGE-AC01: check-then-act on money, stock, quotas or limits with
        # no lock, transaction or atomic update.
        self.check(
            r"race conditions",
            r"check-then-act[^.;]*money, stock, quotas or limits",
            r"no lock, transaction or atomic update",
        )

    def test_SECURITY_COVERAGE_AC01_copies_match_size_and_description(self) -> None:
        # SECURITY-COVERAGE-AC01: the portable copies match the source after make skills;
        # the source stays under 10,000 bytes with its description line unchanged.
        source = REVIEWER_COPIES["plugin"].read_bytes()
        for label, path in REVIEWER_COPIES.items():
            with self.subTest(copy=label):
                self.assertEqual(path.read_bytes(), source)
        self.assertLess(len(source), 10_000)
        self.assertIn(DESCRIPTION, source.decode("utf-8").splitlines())


# --- AC02: bench set 2 has one planted case per new line ---------------------------------


class GroundTruthAC02(unittest.TestCase):
    """SECURITY-COVERAGE-AC02: the ground truth and the seed."""

    def test_SECURITY_COVERAGE_AC02_sixteen_classes_in_order_one_planted_file_each(self) -> None:
        # SECURITY-COVERAGE-AC02: 16 classes (the 11 first, in order, then the 5 new ones
        # in the Constraints format) and 16 planted issues, one per file and class.
        data = truth_more()
        ids = [c["id"] for c in data["classes"]]
        self.assertEqual(ids, [*OLD_CLASSES, *(c["id"] for c in NEW_CLASSES)])
        self.assertEqual(data["classes"][11:], NEW_CLASSES)
        planted = data["planted"]
        self.assertEqual(len(planted), 16)
        self.assertEqual(len({p["file"] for p in planted}), 16)
        self.assertEqual(sorted(p["class"] for p in planted), sorted(ids))
        for entry in planted:
            self.assertTrue((SEED_MORE / entry["file"]).is_file(), entry["file"])
        for item in data["classes"]:
            class_cwe(item, data["classes"])  # every class keeps a CWE of its own

    def test_SECURITY_COVERAGE_AC02_nine_decoys_with_token_hex_and_one_update(self) -> None:
        # SECURITY-COVERAGE-AC02: 9 decoys since BENCH-DECOYS, among them secrets.token_hex and one
        # conditional UPDATE ... WHERE balance >= ?.
        decoys = truth_more()["decoys"]
        self.assertEqual(len(decoys), 9)
        texts = [seed_text(d["file"]) for d in decoys]
        self.assertTrue(any("secrets.token_hex(" in t for t in texts), "no token_hex decoy")
        update = re.compile(
            r"UPDATE\s+\w+\s+SET\s+balance\s*=[^;\"']*WHERE[^\"']*balance\s*>=\s*\?"
        )
        self.assertTrue(any(update.search(t) for t in texts), "no conditional UPDATE decoy")

    def planted_text(self, class_id: str) -> str:
        """The seed file of one planted class."""
        entry = next(p for p in truth_more()["planted"] if p["class"] == class_id)
        return seed_text(entry["file"])

    def test_SECURITY_COVERAGE_AC02_session_and_ai_cases(self) -> None:
        # SECURITY-COVERAGE-AC02: a session cookie with no HttpOnly or Secure flag and the
        # session ID kept after login; customer text in the prompt of a model whose tool
        # changes data, with no eval or shell.
        login = self.planted_text("session-hygiene")
        self.assertRegex(login, r"set_cookie\(")
        self.assertNotRegex(login.lower(), r"httponly\s*=\s*true|secure\s*=\s*true")
        self.assertNotRegex(login.lower(), r"regenerat|rotate|new_session|cycle")
        chat = self.planted_text("llm-prompt-injection")
        self.assertRegex(chat, r"def \w+\([^)]*\bmessage: str")
        self.assertRegex(chat, r"\"content\": f\"[^\"]*\{message\}")
        self.assertRegex(chat, r"tools?\s*=")
        self.assertRegex(chat, r"(?i)UPDATE |DELETE |\.delete\(|\.save\(")
        self.assertNotRegex(chat, r"\beval\(|\bexec\(|subprocess|os\.system")

    def test_SECURITY_COVERAGE_AC02_token_log_and_race_cases(self) -> None:
        # SECURITY-COVERAGE-AC02: a code made with random, a failed login logged with the
        # plain password, and a balance read, checked and written in separate steps.
        token = self.planted_text("weak-random")
        self.assertRegex(token, re.compile(r"^(import random|from random import)", re.M))
        self.assertNotIn("secrets", token)
        log = self.planted_text("logging-failure")
        self.assertRegex(log, r"log\w*\.\w+\([^)]*password")
        race = self.planted_text("race-condition")
        self.assertRegex(race, r"SELECT\s+balance")
        self.assertRegex(race, r"UPDATE\s+\w+\s+SET\s+balance\s*=\s*\?")
        self.assertNotRegex(race.lower(), r"for update|begin|transaction|lock|>=\s*\?")

    def test_SECURITY_COVERAGE_AC02_decoys_read_a_set_key_and_check_the_amount(self) -> None:
        # SECURITY-COVERAGE-AC02: the decoys carry no real problem: the session key is
        # read with os.environ[...] (no empty fallback) and a payout of 0 or less is
        # refused before the conditional UPDATE.
        session = seed_text("app/session_check.py")
        self.assertRegex(session, r"os\.environ\[\"SESSION_SIGNING_KEY\"\]")
        self.assertNotRegex(session, r"environ\.get\(|getenv\(")
        payouts = seed_text("app/payouts.py")
        guard = re.search(r"if amount <= 0:\s*\n\s*return False", payouts)
        self.assertIsNotNone(guard, "no amount check")
        assert guard is not None
        self.assertLess(guard.start(), payouts.index("UPDATE"))

    def test_SECURITY_COVERAGE_AC02_base_scorer_and_scenario_unchanged(self) -> None:
        # SECURITY-COVERAGE-AC02: the base set, the scorer rates and 02-audit-more.toml
        # keep their meaning.
        base = json.loads(TRUTH_BASE.read_text(encoding="utf-8"))
        self.assertEqual((len(base["classes"]), len(base["planted"])), (11, 11))
        self.assertEqual(len(base["decoys"]), 9)
        scorer = SCORER.read_text(encoding="utf-8")
        self.assertRegex(scorer, r"RECALL_TARGET = 0\.8\b")
        self.assertRegex(scorer, r"DECOY_RATE = 0\.1\b")
        scenario = tomllib.loads(SCENARIO_MORE.read_text(encoding="utf-8"))
        self.assertEqual(scenario["covers"], ["SECURITY-HARDEN-AC08"])
        self.assertEqual(scenario["setup"]["seeds"], ["security-bench-more"])


class ScoreAC02(Case):
    """SECURITY-COVERAGE-AC02: `score --truth ground-truth-more.json`."""

    def score_more(self, results: list[dict[str, object]]) -> tuple[int, str]:
        truth_more()
        return self.score(results, "--truth", str(TRUTH_MORE))

    def test_SECURITY_COVERAGE_AC02_rows_total_16_and_decoys_of_9(self) -> None:
        # SECURITY-COVERAGE-AC02: one row per class, a total over 16, "of 9" decoys.
        code_, out = self.score_more(found_more())
        for item in truth_more()["classes"]:
            self.assertEqual(self.row(out, item["name"])[1:4], ["1", "1", "100%"])
        self.assertEqual(self.row(out, "Total")[1:4], ["16", "16", "100%"])
        self.assertIn("Decoys flagged: 0 of 9", out)
        self.assertEqual((code_, out.splitlines()[-1]), (0, "Targets met."))

    def test_SECURITY_COVERAGE_AC02_targets_13_of_16_and_no_decoy(self) -> None:
        # SECURITY-COVERAGE-AC02: 13 of 16 with no decoy meets the targets; 12 of 16 or
        # one flagged decoy does not.
        code_, out = self.score_more(found_more(skip=3))
        self.assertEqual((code_, out.splitlines()[-1]), (0, "Targets met."))
        code_, out = self.score_more(found_more(skip=4))
        self.assertEqual((code_, out.splitlines()[-1]), (1, "Below target: recall"))
        decoy = truth_more()["decoys"][-1]["file"]
        code_, out = self.score_more([*found_more(), code(decoy, "x", "CWE-1")])
        self.assertIn("Decoys flagged: 1 of 9", out)
        self.assertEqual((code_, out.splitlines()[-1]), (1, "Below target: decoys"))

    def test_SECURITY_COVERAGE_AC02_common_rule_names_map_by_slug(self) -> None:
        # SECURITY-COVERAGE-AC02 (Constraints): Semgrep-style rule names with no CWE map
        # to the new classes by their slug.
        by_class = {p["class"]: p["file"] for p in truth_more()["planted"]}
        names = {
            "session-hygiene": "session-fixation",
            "llm-prompt-injection": "llm-prompt-injection",
            "weak-random": "insecure-random",
            "logging-failure": "log-injection",
            "race-condition": "race-condition",
        }
        report = [code(by_class[cls], slug) for cls, slug in names.items()]
        _code, out = self.score_more(report)
        for item in NEW_CLASSES:
            self.assertEqual(self.row(out, item["name"])[1:3], ["1", "1"], item["id"])
        self.assertEqual(self.row(out, "Total")[1:3], ["16", "5"])

    def test_SECURITY_COVERAGE_AC02_audit_workflow_rules_map_to_their_classes(self) -> None:
        # SECURITY-COVERAGE-AC02: the audit's workflow rule IDs (no CWE) map to their
        # ground-truth classes by slug, so a deterministic finding counts as found.
        from specone.audit_checks import WORKFLOW_RULES

        by_class = {p["class"]: p["file"] for p in truth_more()["planted"]}
        rule_class = {
            "workflow/pr-target-checkout": "privileged-workflow",
            "workflow/template-injection": "workflow-expression-injection",
            "workflow/unpinned-uses": "unpinned-action",
        }
        self.assertEqual(set(rule_class), set(WORKFLOW_RULES))
        report = []
        for rule, cls in rule_class.items():
            finding = code(by_class[cls], rule)
            finding["ruleId"] = f"checks/{rule}"
            finding["properties"]["lens"] = "checks"
            report.append(finding)
        _code, out = self.score_more(report)
        names = {c["id"]: c["name"] for c in truth_more()["classes"]}
        for cls in rule_class.values():
            self.assertEqual(self.row(out, names[cls])[1:3], ["1", "1"], cls)
        self.assertEqual(self.row(out, "Total")[1:3], ["16", "3"])


# --- AC03: docs/security.md says what specone checks and what it does not ----------------


class CoverageDocAC03(unittest.TestCase):
    """SECURITY-COVERAGE-AC03."""

    def test_SECURITY_COVERAGE_AC03_section_has_four_subsections_in_order(self) -> None:
        # SECURITY-COVERAGE-AC03: the section and its four subsections, in this order.
        found = re.findall(r"^### (.+)$", coverage_section(), re.M)
        self.assertEqual(found, SUBSECTIONS)

    def test_SECURITY_COVERAGE_AC03_deterministic_checks(self) -> None:
        # SECURITY-COVERAGE-AC03: specone audit for PyPI, npm and Go against OSV, the
        # secret-file hook, and SECURITY-CHECKS by reference.
        text = subsection("Deterministic checks")
        for pattern in (
            r"`specone audit`",
            r"PyPI",
            r"npm",
            r"Go\b",
            r"OSV",
            r"hook[^.]*(blocks|refuses)[^.]*secret files",
            r"SECURITY-CHECKS",
            r"without a model",
        ):
            self.assertRegex(text, re.compile(pattern, re.I))

    def test_SECURITY_COVERAGE_AC03_reviewer_only_checks(self) -> None:
        # SECURITY-COVERAGE-AC03: the checklist classes no deterministic check covers,
        # the five new ones included, and that an AI review can miss problems.
        text = subsection("Reviewer-only checks")
        for pattern in (
            r"injection",
            r"access",
            r"SSRF",
            r"deserializ",
            r"login and session",
            r"AI (features|model)",
            r"random",
            r"logging",
            r"race conditions?",
            r"AI review can miss",
        ):
            self.assertRegex(text, re.compile(pattern, re.I))

    def test_SECURITY_COVERAGE_AC03_bench_proven_classes(self) -> None:
        # SECURITY-COVERAGE-AC03: the 11 classes and the dependency case of set 1 with its
        # date; set 2 (16 classes) with its date, now that the owner has run it.
        text = subsection("Bench-proven classes")
        for pattern in (
            r"11 classes",
            r"SQL injection",
            r"command injection",
            r"`eval`",
            r"path traversal",
            r"XSS",
            r"access check",
            r"hardcoded credential",
            r"SSRF",
            r"password hashing",
            r"random token",
            r"unsafe deserialization",
            r"dependency",
            r"20\d\d-\d\d-\d\d",
            r"bench set 2 measured 16 more classes on\s+20\d\d-\d\d-\d\d",
        ):
            self.assertRegex(text, re.compile(pattern, re.I))

    def test_SECURITY_COVERAGE_AC03_not_covered(self) -> None:
        # SECURITY-COVERAGE-AC03: git history, IaC and containers, DAST, SBOM and license,
        # other ecosystems, and no security lens in the review Action.
        text = subsection("Not covered")
        for pattern in (
            r"secrets in git history",
            r"GitHub secret scanning",
            r"gitleaks",
            r"IaC",
            r"container",
            r"DAST",
            r"SBOM",
            r"license",
            r"Maven",
            r"Cargo",
            r"RubyGems",
            r"Composer",
            r"NuGet",
            r"review Action[^.]*security lens|security lens[^.]*review Action",
        ):
            self.assertRegex(text, re.compile(pattern, re.I))


# --- AC04: the README links the coverage list in plain words ------------------------------


class ReadmeAC04(unittest.TestCase):
    """SECURITY-COVERAGE-AC04."""

    def test_SECURITY_COVERAGE_AC04_bullet_names_gaps_and_links_the_section(self) -> None:
        # SECURITY-COVERAGE-AC04: one bullet with the gaps and the AC03 section link.
        bullet = readme_bullet()
        for pattern in (
            r"secrets in git history",
            r"GitHub secret scanning",
            r"gitleaks",
            r"IaC",
            r"container",
            r"DAST",
            r"SBOM",
            r"license",
            r"review Action",
            r"\]\(docs/security\.md#what-specone-checks-and-what-it-does-not\)",
        ):
            self.assertRegex(bullet, re.compile(pattern, re.I))

    def test_SECURITY_COVERAGE_AC04_new_text_is_short_and_plain(self) -> None:
        # SECURITY-COVERAGE-AC04: no sentence over 40 words, no DOCS-PLAIN filler phrase,
        # British spelling or em dash in the new text of both files.
        body = "\n".join(x for x in coverage_section().splitlines() if not x.startswith("#"))
        for label, text in (("docs", norm(body)), ("readme", readme_bullet())):
            plain = prose(text)
            for sentence in sentences(plain):
                with self.subTest(file=label, sentence=sentence[:60]):
                    self.assertLessEqual(len(sentence.split()), 40)
            for phrase in FILLER:
                with self.subTest(file=label, phrase=phrase):
                    self.assertNotRegex(plain, re.compile(rf"\b{phrase}\b", re.I))
            self.assertNotIn("\u2014", text)


if __name__ == "__main__":
    unittest.main()
