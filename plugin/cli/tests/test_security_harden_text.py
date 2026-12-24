"""Text tests for SECURITY-HARDEN AC05, AC06, AC07 and AC09.

Every test name carries the AC it covers. The files are docs, skill and agent
text and CI config, so each test joins whitespace (or reads the YAML by
indentation, no YAML library) and checks meaning, case ignored, never layout.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

from tests.test_ci_tool_check import job_block, steps
from tests.test_skill_wording import copies as skill_copies

REPO = Path(__file__).resolve().parents[3]
SECURITY_DOC = REPO / "docs" / "security.md"
SECURITY_POLICY = REPO / "SECURITY.md"
DEPENDABOT = REPO / ".github" / "dependabot.yml"
RELEASE = REPO / ".github" / "workflows" / "release.yml"
PORTABLE = REPO / "plugin" / "cli" / "src" / "specone" / "templates" / "skills"
REVIEWER_COPIES = {
    "plugin": REPO / "plugin" / "agents" / "reviewer-security.md",
    "portable-security": PORTABLE / "specone-security" / "references" / "reviewer-security.md",
    "portable-review": PORTABLE / "specone-review" / "references" / "reviewer-security.md",
}


def norm(text: str) -> str:
    """Joins all whitespace into single spaces."""
    return " ".join(text.split())


def read(path: Path) -> str:
    """The file's text with whitespace joined."""
    return norm(path.read_text(encoding="utf-8"))


def section(text: str, heading: str) -> str:
    """The `## heading` section of a joined text, up to the next `## ` heading."""
    match = re.search(rf"## {re.escape(heading)}(.*?)(?= ## |\Z)", text)
    assert match is not None, f"no section {heading!r}"
    return match.group(1)


def sentences(text: str) -> list[str]:
    """Splits joined text into rough sentences (at `. `, `! `, `? ` and list bullets)."""
    return [s for s in re.split(r"(?<=[.!?])\s+|\s-\s", text) if s.strip()]


def step(text: str, title: str) -> str:
    """The bold step whose title starts with `title`, by its words, not its number."""
    match = re.search(rf"\d+\. \*\*{re.escape(title)}(.*?)(?= \d+\. \*\*|## |\Z)", text)
    assert match is not None, f"no step {title!r}"
    return match.group(1)


def skill_texts() -> dict[str, str]:
    """Both copies of the security skill, whitespace joined."""
    return {label: read(Path(path)) for label, path in skill_copies("security").items()}


# --- AC05: the docs say what the guard and the sandbox do not stop ----------------


class DocsLimitsAC05(unittest.TestCase):
    """SECURITY-HARDEN-AC05."""

    def hook_paragraph(self) -> str:
        """The "What the hook does not stop" paragraph of docs/security.md."""
        raw = SECURITY_DOC.read_text(encoding="utf-8")
        for paragraph in re.split(r"\n\s*\n", raw):
            if "what the hook does not stop" in paragraph.lower():
                return norm(paragraph)
        self.fail('docs/security.md has no "What the hook does not stop" paragraph')

    def test_SECURITY_HARDEN_AC05_pr_diff_reviewed_by_a_person_is_the_control(self) -> None:
        # SECURITY-HARDEN-AC05: the real control is the PR diff of the proof files,
        # reviewed by a person; the old "owner's git identity" control is gone.
        paragraph = self.hook_paragraph()
        for pattern in (
            r"pull request diff",
            r"`state\.json`",
            r"`review\.sarif`",
            r"`\.specone/audit-waivers\.toml`",
            r"reviewed by a (person|human)",
        ):
            with self.subTest(pattern=pattern):
                self.assertRegex(paragraph, re.compile(pattern, re.I))
        for path in (SECURITY_DOC, SECURITY_POLICY):
            with self.subTest(gone_in=path.name):
                self.assertNotIn("the owner's git identity on each approval", read(path).lower())

    def test_SECURITY_HARDEN_AC05_git_identity_records_but_does_not_prove_human(self) -> None:
        # SECURITY-HARDEN-AC05: the git identity records who ran the approval but
        # does not prove a human did.
        paragraph = self.hook_paragraph()
        self.assertRegex(
            paragraph,
            re.compile(
                r"git identity[^.]*records who ran[^.]*(does not|doesn't|never) "
                r"proves? (that )?a (human|person)",
                re.I,
            ),
        )

    def test_SECURITY_HARDEN_AC05_sandbox_is_not_a_hard_boundary(self) -> None:
        # SECURITY-HARDEN-AC05: where the docs name Claude Code's sandbox, they say it
        # narrows what a command can reach but is not a hard boundary, and that a hard
        # boundary needs a container or a virtual machine.
        for path in (SECURITY_DOC, SECURITY_POLICY):
            parts = sentences(read(path))
            with self.subTest(doc=path.name, part="narrows, not a hard boundary"):
                self.assertTrue(
                    any(
                        re.search(r"sandbox", s, re.I)
                        and re.search(r"narrows", s, re.I)
                        and re.search(r"not a hard boundary", s, re.I)
                        for s in parts
                    ),
                    f"{path.name}: no sentence says the sandbox narrows reach but is "
                    "not a hard boundary",
                )
            with self.subTest(doc=path.name, part="container or VM"):
                self.assertTrue(
                    any(
                        re.search(r"hard boundary", s, re.I)
                        and re.search(r"container", s, re.I)
                        and re.search(r"virtual machine", s, re.I)
                        for s in parts
                    ),
                    f"{path.name}: no sentence says a hard boundary needs a container "
                    "or a virtual machine",
                )

    def test_SECURITY_HARDEN_AC05_no_line_calls_the_sandbox_a_hard_boundary(self) -> None:
        # SECURITY-HARDEN-AC05: no sentence offers the sandbox as the hard boundary.
        for path in (SECURITY_DOC, SECURITY_POLICY):
            for s in sentences(read(path)):
                if re.search(r"hard boundary", s, re.I) and re.search(r"sandbox", s, re.I):
                    with self.subTest(doc=path.name, sentence=s):
                        self.assertRegex(s, re.compile(r"\bnot\b|isn't", re.I))

    def test_SECURITY_HARDEN_AC05_secret_files_section_names_monitor_and_powershell(
        self,
    ) -> None:
        # SECURITY-HARDEN-AC05: the "Secret files" section names Monitor and PowerShell
        # with the tools the hook checks.
        part = section(read(SECURITY_DOC), "Secret files")
        for tool in ("Monitor", "PowerShell"):
            with self.subTest(tool=tool):
                self.assertIn(tool, part)

    def test_SECURITY_HARDEN_AC05_cloned_repo_launcher_warning(self) -> None:
        # SECURITY-HARDEN-AC05: owner steps run the project's launcher in a clone; in
        # a repository you do not trust, read it first or run the installed specone.
        text = read(SECURITY_DOC)
        for pattern in (
            r"`/specone:approve`",
            r"`/specone:waive`",
            r"`\.specone/bin/specone`",
            r"clon(ed|e)",
            r"(do not|don't) trust",
            r"read (that|the) launcher",
            r"installed `specone`",
        ):
            with self.subTest(pattern=pattern):
                self.assertRegex(text, re.compile(pattern, re.I))


# --- AC06: Dependabot watches the review build tools ------------------------------


def dependabot_entries() -> list[str]:
    """Each `- package-ecosystem:` entry of dependabot.yml, comments dropped, joined."""
    lines = [
        re.sub(r"\s+#.*$", "", line)
        for line in DEPENDABOT.read_text(encoding="utf-8").splitlines()
        if not line.strip().startswith("#")
    ]
    text = "\n".join(lines)
    return [norm(chunk) for chunk in re.split(r"\n\s*- (?=package-ecosystem:)", text)[1:]]


def weekly_14_days(entry: str) -> bool:
    """True when an entry has a weekly schedule and a 14-day default cooldown."""
    return bool(
        re.search(r"schedule: interval: ['\"]?weekly", entry)
        and re.search(r"cooldown: default-days: ['\"]?14\b", entry)
    )


class DependabotAC06(unittest.TestCase):
    """SECURITY-HARDEN-AC06."""

    def test_SECURITY_HARDEN_AC06_pip_entry_for_review(self) -> None:
        # SECURITY-HARDEN-AC06: a pip entry for /review, weekly, 14-day cooldown.
        found = [
            e
            for e in dependabot_entries()
            if re.match(r"package-ecosystem: ['\"]?pip\b", e)
            and re.search(r"directory: ['\"]?/review['\"]?(\s|$)", e)
        ]
        self.assertEqual(len(found), 1, "no single pip entry for /review in dependabot.yml")
        self.assertTrue(weekly_14_days(found[0]), found[0])

    def test_SECURITY_HARDEN_AC06_existing_entries_unchanged(self) -> None:
        # SECURITY-HARDEN-AC06: the github-actions, pip "/" and pip "/docs" entries stay.
        entries = dependabot_entries()
        expected = {
            "github-actions": r'directories: \[\s*"/",\s*"/review"\s*\]',
            "pip /": r"directory: ['\"]?/['\"]?(\s|$)",
            "pip /docs": r"directory: ['\"]?/docs['\"]?(\s|$)",
        }
        for label, where in expected.items():
            ecosystem = label.split()[0]
            with self.subTest(entry=label):
                match = [
                    e
                    for e in entries
                    if re.match(rf"package-ecosystem: ['\"]?{re.escape(ecosystem)}\b", e)
                    and re.search(where, e)
                ]
                self.assertEqual(len(match), 1, f"entry {label} missing or doubled")
                self.assertTrue(weekly_14_days(match[0]), match[0])
        self.assertEqual(len(entries), 4, "dependabot.yml should hold the 3 old entries + 1")


# --- AC07: the security check leads with the top fix and checks more --------------


class SkillTopFixAC07(unittest.TestCase):
    """SECURITY-HARDEN-AC07: the security skill's summary line and Next line."""

    def each(self, pick: str, *patterns: str) -> None:
        """Asserts every pattern (case ignored) in one step of both skill copies."""
        for label, text in skill_texts().items():
            part = text if pick == "all" else step(text, pick)
            for pattern in patterns:
                with self.subTest(copy=label, pattern=pattern):
                    self.assertRegex(part, re.compile(pattern, re.I))

    def test_SECURITY_HARDEN_AC07_summary_line_ends_with_top_fix(self) -> None:
        # SECURITY-HARDEN-AC07: step 5's summary line ends with `Top fix: <command>`,
        # the command step 9 would print for the most severe item, from step 4.
        self.each(
            "One list, user picks.",
            r"Top fix: <command>",
            r"step 9[^.]*most severe item|most severe item[^.]*step 9",
            r"step 4",
        )

    def test_SECURITY_HARDEN_AC07_top_fix_after_not_checked_suffix(self) -> None:
        # SECURITY-HARDEN-AC07: `Top fix:` comes after every other part of the line,
        # the not-checked suffix included.
        self.each(
            "One list, user picks.",
            r"Top fix:?`?[^.]*(comes? last|after every other part)"
            r"|warnings \(listed below\)[^a-z]{0,6}Top fix:",
            r"Top fix:?`?[^.]*after[^.]*not[- ]checked suffix"
            r"|not[- ]checked suffix[^.]*before[^.]*Top fix"
            r"|warnings \(listed below\)[^a-z]{0,6}Top fix:",
        )

    def test_SECURITY_HARDEN_AC07_error_path_top_fix_after_cli_error(self) -> None:
        # SECURITY-HARDEN-AC07: on the error path with code findings, `Top fix:` comes
        # after the CLI's error, separated by `. `.
        self.each(
            "Dependencies.",
            r"the CLI's error>\. Top fix: <command>"
            r"|Top fix:?`?[^.]*after the CLI's error[^.]*separated by `?\.",
        )

    def test_SECURITY_HARDEN_AC07_no_top_fix_when_nothing_to_fix(self) -> None:
        # SECURITY-HARDEN-AC07: nothing found, or the dependency check could not run
        # and there is no code finding: no `Top fix:` part.
        self.each("all", r"no `?Top fix:?`? part")
        for label, text in skill_texts().items():
            with self.subTest(copy=label):
                self.assertNotRegex(
                    text,
                    re.compile(
                        re.escape("No code issues; the dependency check could not run: ")
                        + r"<the CLI's error>\.? ?Top fix",
                        re.I,
                    ),
                )

    def test_SECURITY_HARDEN_AC07_next_line_matches_top_fix_when_nothing_fixed(self) -> None:
        # SECURITY-HARDEN-AC07: step 9's summary stays; `Next:` stays the fix command
        # of the most severe open item, the same as step 5's `Top fix:` when nothing
        # was fixed in step 6.
        self.each(
            "all",
            r"\d+\. \*\*Summary\.\*\*",
            r"most severe (item still open|open item)",
            r"nothing (was |is )?fixed[^.]*same (command )?as the step 5 `?Top fix",
        )


class ReviewerChecksAC07(unittest.TestCase):
    """SECURITY-HARDEN-AC07: the security reviewer's "What to check"."""

    def check(self, *patterns: str) -> None:
        """Asserts every pattern in "What to check" of every reviewer copy."""
        for label, path in REVIEWER_COPIES.items():
            part = section(read(path), "What to check")
            for pattern in patterns:
                with self.subTest(copy=label, pattern=pattern):
                    self.assertRegex(part, re.compile(pattern, re.I))

    def test_SECURITY_HARDEN_AC07_reviewer_names_request_and_parser_risks(self) -> None:
        # SECURITY-HARDEN-AC07: SSRF, unsafe deserialization (pickle, yaml.load without
        # a safe loader), XXE, CSRF.
        self.check(
            r"SSRF",
            r"server-side request forgery",
            r"URL the user controls",
            r"unsafe deserialization",
            r"pickle",
            r"yaml\.load",
            r"safe loader",
            r"XXE",
            r"XML external entit",
            r"CSRF",
            r"cross-site request forgery",
            r"same-site",
        )

    def test_SECURITY_HARDEN_AC07_reviewer_names_binding_cors_jwt_upload(self) -> None:
        # SECURITY-HARDEN-AC07: mass assignment, open CORS, JWT misuse, file uploads.
        self.check(
            r"mass assignment",
            r"CORS",
            r"cross-origin resource sharing",
            r"`\*`",
            r"reflected origin",
            r"credentials",
            r"JWT",
            r"JSON Web Token",
            r"signature",
            r"alg: none",
            r"expir",
            r"file uploads?[^.]*type[^.]*size[^.]*(stored )?name",
        )

    def test_SECURITY_HARDEN_AC07_reviewer_has_ci_and_infrastructure_item(self) -> None:
        # SECURITY-HARDEN-AC07: a "CI and infrastructure" item with its four risks.
        self.check(
            r"CI and infrastructure",
            r"`pull_request_target`[^.]*(checks out|runs)[^.]*pull request code",
            r"\$\{\{ \}\}`?[^.]*untrusted[^.]*`run:`",
            r"third-party actions[^.]*full commit SHA",
            r"Dockerfiles?",
            r"Compose",
            r"Terraform",
            r"Kubernetes",
        )


# --- AC09: each release has a build-provenance attestation ------------------------


def release_text() -> str:
    """The release workflow's raw text."""
    return RELEASE.read_text(encoding="utf-8")


def publish_steps() -> list[str]:
    """The publish job's steps, each joined into one line."""
    return [norm(" ".join(s)) for s in steps(job_block(release_text(), "publish"))]


def first_index(items: list[str], pattern: str) -> int:
    """Index of the first step that matches, or -1."""
    for i, item in enumerate(items):
        if re.search(pattern, item):
            return i
    return -1


class ReleaseAttestationAC09(unittest.TestCase):
    """SECURITY-HARDEN-AC09."""

    def test_SECURITY_HARDEN_AC09_archive_written_after_smoke_test(self) -> None:
        # SECURITY-HARDEN-AC09: after the smoke test, `git archive` of the built dist
        # tip writes specone-dist-<tag>.tar.gz.
        items = publish_steps()
        smoke = first_index(items, r"dist_smoke\.py")
        archive = first_index(items, r"git archive")
        self.assertGreaterEqual(smoke, 0, "no smoke-test step in publish")
        self.assertGreater(archive, smoke, "no `git archive` step after the smoke test")
        step_text = items[archive]
        self.assertRegex(step_text, r"specone-dist-(\$\{?TAG\}?|\$\{\{ ?github\.ref_name ?\}\})")
        self.assertRegex(step_text, r"\.tar\.gz")
        self.assertRegex(step_text, r"git archive[^;&|]*\bdist\b")

    def test_SECURITY_HARDEN_AC09_attest_step_pinned_by_sha(self) -> None:
        # SECURITY-HARDEN-AC09: actions/attest-build-provenance pinned to a full
        # commit SHA with its version in a comment, attesting the archive.
        items = publish_steps()
        attest = first_index(items, r"actions/attest-build-provenance@")
        archive = first_index(items, r"git archive")
        self.assertGreaterEqual(attest, 0, "no attest-build-provenance step in publish")
        self.assertGreater(attest, archive, "the attestation runs before the archive exists")
        self.assertRegex(items[attest], r"uses: actions/attest-build-provenance@[0-9a-f]{40} # v\d")
        self.assertRegex(items[attest], r"subject-path:\s*['\"]?specone-dist-\S*\.tar\.gz")

    def test_SECURITY_HARDEN_AC09_archive_attached_to_release(self) -> None:
        # SECURITY-HARDEN-AC09: the archive is attached to the GitHub Release.
        items = publish_steps()
        attached = [
            s
            for s in items
            if re.search(r"gh release (create|upload)", s)
            and re.search(r"specone-dist-[^ ]*\.tar\.gz", s)
        ]
        self.assertTrue(attached, "no release step attaches specone-dist-<tag>.tar.gz")

    def test_SECURITY_HARDEN_AC09_only_publish_gets_oidc_and_attestations(self) -> None:
        # SECURITY-HARDEN-AC09: publish alone has id-token and attestations write,
        # next to contents: write; the top permissions stay contents: read.
        text = release_text()
        publish = norm(" ".join(job_block(text, "publish")))
        for perm in ("contents: write", "id-token: write", "attestations: write"):
            with self.subTest(job="publish", perm=perm):
                self.assertIn(perm, publish)
        for job in ("preflight", "check", "mass"):
            block = norm(" ".join(job_block(text, job)))
            with self.subTest(job=job):
                self.assertTrue(block, f"no {job} job")
                self.assertNotRegex(block, r"id-token:|attestations:")
        top = re.search(r"^permissions:\s*\n((?:[ \t]+.*\n)+)", text, re.M)
        self.assertIsNotNone(top, "no top-level permissions block")
        assert top is not None
        self.assertEqual(norm(top.group(1)), "contents: read")

    def test_SECURITY_HARDEN_AC09_docs_show_verify_command(self) -> None:
        # SECURITY-HARDEN-AC09: docs/security.md shows the gh attestation verify command.
        self.assertIn(
            "gh attestation verify specone-dist-<tag>.tar.gz -R visieai/specone",
            read(SECURITY_DOC),
        )


if __name__ == "__main__":
    unittest.main()
