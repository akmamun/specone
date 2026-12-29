"""Tests for the regex, pathspec, body file and service account gaps (spec: GUARD-GAPS-THREE).

Every test name carries the AC it covers. The hook runs in process
(`guard.hook_main`), and init runs in temporary projects. Secret-like file
names are built from pieces at run time; no fixture holds a secret.
"""

from __future__ import annotations

import importlib.util
import io
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from types import ModuleType
from typing import Any
from unittest import mock

from specone import guard as guard_mod
from specone import secrets
from tests.speed import assert_same_cost
from tests.support import POSIX_ONLY, make_project, run_cli
from tests.test_secret_list import rule_form, rules_for, temp_root

REPO = Path(__file__).resolve().parents[3]
DOT = "."
CONFIG = ".specone/config.toml"
URL = "https://api.github.com/repos/o/r/pulls/1/reviews"
GRAPHQL = "https://api.github.com/graphql"
REFUSED_FILE = "blocks secret files"
PROOF = "is written only by the specone CLI"
APPROVAL = "approving a pull request"
APPROVE_BODY = '{"event":"APPROVE"}'
COMMENT_BODY = '{"event":"COMMENT"}'
MB = 1_048_576
SA = ("service-account*.json", "*-service-account*.json")
GH_WINDOWS = "github cli/hosts.yml"


def hook(data: dict[str, Any]) -> str:
    out = io.StringIO()
    assert guard_mod.hook_main(io.StringIO(json.dumps(data)), out) == 0
    return out.getvalue()


def reason(data: dict[str, Any]) -> str:
    """The deny reason, or "" when the hook lets the call through."""
    out = hook(data)
    if not out:
        return ""
    found = json.loads(out)
    if "hookSpecificOutput" in found:
        return str(found["hookSpecificOutput"]["permissionDecisionReason"])
    return str(found.get("permissionDecisionReason") or found.get("reason"))


def call(tool: str, cwd: str, **tool_input: Any) -> dict[str, Any]:
    return {
        "hook_event_name": "PreToolUse",
        "cwd": cwd,
        "tool_name": tool,
        "tool_input": tool_input,
    }


def bash(command: str, cwd: str) -> dict[str, Any]:
    return call("Bash", cwd, command=command)


def flat(text: str) -> str:
    """Text with line breaks and runs of spaces read as one space."""
    return re.sub(r"\s+", " ", text)


def _action_secrets() -> ModuleType:
    """Loads the review Action's copy from its file (it never imports the CLI)."""
    path = REPO / "review" / "src" / "specone_review" / "secrets.py"
    spec = importlib.util.spec_from_file_location("action_secrets_gg3", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
    finally:
        sys.modules.pop(spec.name, None)
    return module


class TempProject(unittest.TestCase):
    """A resolved temporary project folder with a specone config."""

    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.cwd = str(self.root)

    def put(self, rel: str, text: str) -> Path:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path


# --------------------------------------------------------------------------- AC01


class CodeNameEscapeAC01Test(TempProject):
    r"""GUARD-GAPS-THREE-AC01: a code name followed by one `\.` is not a secret file."""

    def test_GUARD_GAPS_THREE_AC01_code_name_with_one_escaped_dot_is_allowed(self) -> None:
        for command in (
            "grep -rn 'process.env\\.' src",
            "rg 'import.meta.env\\.' src",
            "git log --grep='Deno.env\\.'",
            'grep -rn "Bun.env\\." .',
        ):
            with self.subTest(command=command):
                self.assertEqual(hook(bash(command, self.cwd)), "")

    def test_GUARD_GAPS_THREE_AC01_failed_conditions_stay_refused(self) -> None:
        for command in (
            "grep x 'PROCESS.ENV\\.'",
            "cd sub && grep -rn 'process.env\\.' .",
            "cat prod" + DOT + "env\\.",
            "cat x" + DOT + "env\\.",
            "grep x 'process.env\\.\\.'",
        ):
            with self.subTest(command=command):
                self.assertIn(REFUSED_FILE, reason(bash(command, self.cwd)))
        self.put("process.env", "x\n")
        self.assertIn(REFUSED_FILE, reason(bash("grep x 'process.env\\.'", self.cwd)))

    def test_GUARD_GAPS_THREE_AC01_secrets_entry_keeps_the_refusal(self) -> None:
        self.put(CONFIG, '[secrets]\nfiles = ["process.env"]\n')
        self.assertIn(REFUSED_FILE, reason(bash("grep x 'process.env\\.'", self.cwd)))

    def test_GUARD_GAPS_THREE_AC01_file_named_by_the_word_keeps_the_refusal(self) -> None:
        # End-review F5: a file named by the word, or by the word without the `\.`.
        command = "grep x 'a process.env\\.'"
        names = ["a process.env"] + ([] if os.name == "nt" else ["a process.env\\."])
        for name in names:
            with self.subTest(file=name):
                path = self.put(name, "x\n")
                try:
                    self.assertIn(REFUSED_FILE, reason(bash(command, self.cwd)))
                finally:
                    path.unlink()

    def test_GUARD_GAPS_THREE_AC01_powershell_is_not_changed(self) -> None:
        # Spec Constraints: PowerShell is not changed by AC01, so a code name
        # with one escaped dot in a PowerShell call stays refused.
        for command in ("rg 'process.env\\.' src", "grep -rn 'process.env\\.' src"):
            with self.subTest(command=command):
                self.assertIn(REFUSED_FILE, reason(call("PowerShell", self.cwd, command=command)))


# --------------------------------------------------------------------------- AC02


class PathspecAC02Test(TempProject):
    """GUARD-GAPS-THREE-AC02: a rollback path with pathspec magic is refused."""

    def setUp(self) -> None:
        super().setUp()
        for rel in ("specs/features/x/state.json", "specs/features/x/spec.md", "docs/a.md"):
            self.put(rel, "{}\n")
        (self.root / "sub").mkdir()

    def test_GUARD_GAPS_THREE_AC02_magic_and_case_blind_rollbacks_are_refused(self) -> None:
        for command in (
            "git checkout HEAD~1 -- ':/'",
            "git checkout HEAD~1 ':/specs'",
            "git checkout HEAD~1 -- ':(top)specs'",
            "git checkout HEAD~1 -- ':!docs'",
            "git checkout HEAD~1 -- ':/docs'",
            "git restore --source HEAD~1 ':/'",
            "git restore -s HEAD~1 ':/specs'",
            "git restore ':(top)specs' --source=HEAD~1",
            "git -C sub checkout HEAD~1 -- ':/'",
            "git --icase-pathspecs checkout HEAD~1 -- SPECS",
            "GIT_ICASE_PATHSPECS=1 git checkout HEAD~1 -- SPECS",
            "GIT_ICASE_PATHSPECS= git restore -s HEAD~1 Specs/Features",
            # F1: the assignment after an `env` or `sudo` wrapper is still before `git`.
            "env GIT_ICASE_PATHSPECS=1 git checkout HEAD~1 -- SPECS",
            "sudo GIT_ICASE_PATHSPECS=1 git checkout HEAD~1 -- SPECS",
        ):
            with self.subTest(command=command):
                self.assertIn(PROOF, reason(bash(command, self.cwd)))

    def test_GUARD_GAPS_THREE_AC02_dropping_changes_and_plain_paths_are_allowed(self) -> None:
        for command in (
            "git checkout -- ':/'",
            "git restore ':/'",
            "git checkout HEAD~1 -- docs",
        ):
            with self.subTest(command=command):
                self.assertEqual(hook(bash(command, self.cwd)), "")


# --------------------------------------------------------------------------- AC03


class SecurityDocAC03Test(unittest.TestCase):
    """GUARD-GAPS-THREE-AC03: the docs no longer list pathspec magic as a gap."""

    def test_GUARD_GAPS_THREE_AC03_gap_gone_and_refusal_sentence_present(self) -> None:
        text = flat((REPO / "docs/security.md").read_text(encoding="utf-8"))
        old = "nor is a rollback path written with git pathspec magic (`:/` or `:(top)`)"
        self.assertFalse(old in text, "docs/security.md still lists pathspec magic as a gap")
        new = (
            "A rollback from a revision whose path starts with `:` (git pathspec magic), "
            "or with `--icase-pathspecs` or `GIT_ICASE_PATHSPECS` set, is refused, "
            "whatever it selects."
        )
        self.assertTrue(new in text, "docs/security.md lacks the pathspec refusal sentence")


# --------------------------------------------------------------------------- AC04


class BodyFileAC04Test(TempProject):
    """GUARD-GAPS-THREE-AC04: an approval body read from a file is checked."""

    def setUp(self) -> None:
        super().setUp()
        self.put(CONFIG, "")
        self.put("review.json", APPROVE_BODY)
        self.put("comment.json", COMMENT_BODY)

    def refused(self, command: str) -> str:
        return reason(bash(command, self.cwd))

    def test_GUARD_GAPS_THREE_AC04_curl_and_wget_body_files_are_read(self) -> None:
        for command in (
            f"curl -X POST {URL} -d @review.json",
            f"curl {URL} --data @review.json",
            f"curl {URL} --data-ascii @review.json",
            f"curl {URL} --data-binary @review.json",
            f"curl {URL} --json @review.json",
            f"curl -d@review.json {URL}",
            f"curl -sSd@review.json {URL}",
            f"curl -sd @review.json {URL}",
            f"curl -d '@review.json' {URL}",
            f"CURL.EXE -d @review.json {URL}",
            f"/usr/bin/curl -d @review.json {URL}",
            f"env A=1 sudo timeout 5 curl -d @review.json {URL}",
            f"wget --post-file review.json {URL}",
            f"wget --post-file=review.json {URL}",
            f"wget --body-file review.json {URL}",
            f"Wget --body-file=review.json {URL}",
        ):
            with self.subTest(command=command):
                self.assertIn(APPROVAL, self.refused(command))

    def test_GUARD_GAPS_THREE_AC04_review_path_or_graphql_in_the_file(self) -> None:
        self.put("both.json", '{"path":"repos/o/r/pulls/1/reviews","event":"APPROVE"}')
        self.put(
            "add.json", '{"query":"mutation { addPullRequestReview(input:{event: APPROVE}) }"}'
        )
        self.put(
            "sub.json", '{"query":"mutation { submitPullRequestReview(input:{event: APPROVE}) }"}'
        )
        for command in (
            "curl -d @both.json https://example.test/x",
            f"curl -d @add.json {GRAPHQL}",
            f"curl --data-binary @sub.json {GRAPHQL}",
        ):
            with self.subTest(command=command):
                self.assertIn(APPROVAL, self.refused(command))

    def test_GUARD_GAPS_THREE_AC04_home_path_is_expanded(self) -> None:
        env = {"HOME": self.cwd, "USERPROFILE": self.cwd}
        with mock.patch.dict(os.environ, env):
            self.assertIn(APPROVAL, self.refused(f"curl -d @~/review.json {URL}"))

    @POSIX_ONLY  # symlinks
    def test_GUARD_GAPS_THREE_AC04_links_are_followed(self) -> None:
        (self.root / "link.json").symlink_to(self.root / "review.json")
        self.assertIn(APPROVAL, self.refused(f"curl -d @link.json {URL}"))

    def test_GUARD_GAPS_THREE_AC04_raw_text_approval_with_a_body_file(self) -> None:
        for command in (
            f"echo '{APPROVE_BODY}' > r.json && curl -d @r.json {URL}",
            f"echo '{APPROVE_BODY}' | curl -d @- {URL}",
            f"curl -d @- {URL} <<'EOF'\n{APPROVE_BODY}\nEOF",
        ):
            with self.subTest(command=command):
                self.assertIn(APPROVAL, self.refused(command))

    def test_GUARD_GAPS_THREE_AC04_comment_and_unread_files_are_allowed(self) -> None:
        outside = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        (outside / "review.json").write_text(APPROVE_BODY, encoding="utf-8")
        self.put("big.json", APPROVE_BODY + " " * MB)
        self.put("sub/deep.json", APPROVE_BODY)
        (self.root / "folder.json").mkdir()
        self.put("pad.json", COMMENT_BODY + " " * 1_000_000)
        self.put("late.json", APPROVE_BODY + " " * 100_000)
        for command in (
            f"curl -X POST {URL} -d @comment.json",
            f"wget --post-file comment.json {URL}",
            f"curl -d @- {URL}",
            f"curl -d @- {URL} < review.json",
            f"curl -d @{(outside / 'review.json').as_posix()} {URL}",
            f"curl -d @big.json {URL}",
            f"curl -d @folder.json {URL}",
            f"curl -d @missing.json {URL}",
            f"cd sub && curl -d @deep.json {URL}",
            f"curl -d @pad.json -d @late.json {URL}",
        ):
            with self.subTest(command=command):
                self.assertEqual(hook(bash(command, self.cwd)), "")
        self.assertEqual(hook(bash(f"curl -d @review.json {URL}", "relative/folder")), "")

    def test_GUARD_GAPS_THREE_AC04_secret_body_file_and_gh_input_as_today(self) -> None:
        name = DOT + "env"
        self.put(name, APPROVE_BODY)
        for command in (f"curl -d @{name} {URL}", f"curl -d@{name} {URL}"):
            with self.subTest(command=command):
                self.assertIn(REFUSED_FILE, self.refused(command))
        self.assertIn(
            APPROVAL, self.refused("gh api repos/o/r/pulls/1/reviews --input comment.json")
        )

    def test_GUARD_GAPS_THREE_AC04_one_bounded_pass_for_a_repeated_1_mb_file(self) -> None:
        head = '{"event":"APPROVE","pad":"'
        tail = '"}'
        body = head + "x" * (MB - len(head) - len(tail)) + tail
        self.assertEqual(len(body.encode("utf-8")), MB)
        self.put("huge.json", body)
        self.put("tiny.json", head + tail)
        start_text = f"curl {URL}"
        command = start_text + " -d @huge.json" * ((64_000 - len(start_text)) // 14)
        self.assertLessEqual(len(command), 64_000)
        self.assertGreater(command.count("@huge.json"), 4_000)
        self.assertIn(APPROVAL, self.refused(command))
        # One read of the 1 MB file costs about what a tiny file costs; one per name does not.
        tiny = command.replace("@huge.json", "@tiny.json")
        assert_same_cost(self, lambda text: hook(bash(text, self.cwd)), tiny, command)

    def test_GUARD_GAPS_THREE_AC04_one_bounded_pass_for_many_programs_on_1_mb(self) -> None:
        head = '{"event":"COMMENT","pad":"'
        tail = '"}'
        body = head + "x" * (MB - len(head) - len(tail)) + tail
        self.assertEqual(len(body.encode("utf-8")), MB)
        self.put("c.json", body)
        self.put("t.json", head + tail)
        program = f"curl -d@c.json {URL};"
        command = program * (64_000 // len(program))
        self.assertLessEqual(len(command), 64_000)
        self.assertGreater(command.count("curl "), 900)
        self.assertEqual(hook(bash(command, self.cwd)), "")
        tiny = command.replace("@c.json", "@t.json")
        assert_same_cost(self, lambda text: hook(bash(text, self.cwd)), tiny, command)

    def test_GUARD_GAPS_THREE_AC04_padded_call_past_64000_fails_closed(self) -> None:
        # End-review F6: a body-file approval padded past MAX_COMMAND is still refused.
        self.put("r.json", APPROVE_BODY)
        short = f"curl -d @r.json {URL}"
        self.assertIn(APPROVAL, self.refused(short))
        for pad in (" # " + "x" * 64_100, " hello" * 11_000):
            command = short + pad
            with self.subTest(pad=pad[:8]):
                self.assertGreater(len(command), 64_000)
                self.assertNotIn("specone", command)
                self.assertIn(APPROVAL, self.refused(command))
        # GUARD-GAPS-THREE-AC04: the review target is only in the file (GraphQL mutation).
        self.put("q.json", '{"query":"mutation { addPullRequestReview(input:{event: APPROVE}) }"}')
        command = f"curl -d @q.json {GRAPHQL}" + " # " + "x" * 64_100
        with self.subTest(pad="graphql"):
            self.assertGreater(len(command), 64_000)
            self.assertNotIn("specone", command)
            self.assertIn(APPROVAL, self.refused(command))

    def test_GUARD_GAPS_THREE_AC04_one_1_mb_total_across_nested_shells(self) -> None:
        # End-review F3: the per-call total is shared by every inner shell string.
        size = 600_000
        for name, body in (("a.json", COMMENT_BODY), ("b.json", APPROVE_BODY)):
            text = body[:-1] + ',"pad":"' + "x" * size
            self.put(name, text[: size - 2] + '"}')
            self.assertEqual((self.root / name).stat().st_size, size)
        self.assertIn(APPROVAL, self.refused(f'bash -c "curl -d @b.json {URL}"'))
        command = f'bash -c "curl -d @a.json {URL}"; bash -c "curl -d @b.json {URL}"'
        self.assertEqual(hook(bash(command, self.cwd)), "")

    def test_GUARD_GAPS_THREE_AC04_security_doc(self) -> None:
        text = flat((REPO / "docs/security.md").read_text(encoding="utf-8"))
        gap = "an HTTP body read from a file (`-d @review.json`)"
        self.assertFalse(gap in text, "docs/security.md still lists the body file as not caught")
        sentence = (
            "An HTTP body that curl or wget reads from a file (`-d @review.json`, "
            "`--post-file`) is checked when the file is inside the project and at most "
            "1 MB, or when the call's own text holds the approval; a body from another "
            "file through standard input, from a file outside the project or over 1 MB, "
            "or from a file the guard cannot read is not checked, nor is a file that "
            "other programs or other curl options (`--data-urlencode`, `-F`, "
            "`--upload-file`) send."
        )
        self.assertTrue(sentence in text, "docs/security.md lacks the body file sentence")


# --------------------------------------------------------------------------- AC05


class ServiceAccountListAC05Test(unittest.TestCase):
    """GUARD-GAPS-THREE-AC05: service account key files are secret files."""

    def test_GUARD_GAPS_THREE_AC05_two_patterns_after_the_53(self) -> None:
        self.assertEqual(tuple(secrets.DENYLIST[53:]), SA)
        self.assertEqual(len(secrets.DENYLIST), 55)
        self.assertEqual(tuple(_action_secrets().DENYLIST), tuple(secrets.DENYLIST))

    def test_GUARD_GAPS_THREE_AC05_matcher_cases(self) -> None:
        action = _action_secrets()
        for path in ("service-account.json", "service-account-key.json",
                     "firebase-service-account.json", "config/gcp-service-account-prod.json",
                     "Service-Account.JSON"):  # fmt: skip
            with self.subTest(path=path):
                self.assertTrue(secrets.is_secret(path))
                self.assertTrue(action.is_secret(path))
        for path in ("service-account.json.example", "service-account.yaml",
                     "serviceaccount.json", "my_service_account.json"):  # fmt: skip
            with self.subTest(path=path):
                self.assertFalse(secrets.is_secret(path))
                self.assertFalse(action.is_secret(path))

    def test_GUARD_GAPS_THREE_AC05_shell_globs(self) -> None:
        cwd = self.enterContext(tempfile.TemporaryDirectory())
        for command in ("cat *.json", "ls *-*.json"):
            with self.subTest(command=command):
                self.assertEqual(hook(bash(command, cwd)), "")
        self.assertIn(REFUSED_FILE, reason(bash("cat *service-account*.json", cwd)))


class ServiceAccountInitAC05Test(unittest.TestCase):
    """GUARD-GAPS-THREE-AC05: init writes 108 rules; a re-run on 104 adds 4."""

    def project(self, files: dict[str, str]) -> Path:
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        return make_project(root, {"pyproject.toml": '[project]\nname = "p"\n', **files})

    def init(self, root: Path) -> tuple[dict[str, Any], list[str]]:
        code, out, err = run_cli(["--root", str(root), "init", "--tools", "claude", "--json"])
        self.assertEqual(code, 0, out + err)
        data = json.loads((root / ".claude/settings.json").read_text(encoding="utf-8"))
        rules: list[str] = data["permissions"]["deny"]
        return json.loads(out), rules

    @staticmethod
    def rules(patterns: tuple[str, ...]) -> list[str]:
        return [f"{tool}({rule_form(p)})" for p in patterns for tool in ("Read", "Edit")]

    def test_GUARD_GAPS_THREE_AC05_init_writes_108_rules(self) -> None:
        _, rules = self.init(self.project({}))
        self.assertEqual(len(rules), 108)
        self.assertEqual(rules[104:], self.rules(SA))

    def test_GUARD_GAPS_THREE_AC05_rerun_on_104_rules_adds_only_4(self) -> None:
        old = self.rules(tuple(p for p in secrets.DENYLIST[:53] if p != GH_WINDOWS))
        self.assertEqual(len(old), 104)
        root = self.project({".claude/settings.json": json.dumps({"permissions": {"deny": old}})})
        _, rules = self.init(root)
        self.assertEqual(rules[:104], old)
        self.assertEqual(rules[104:], self.rules(SA))
        self.assertEqual(len(rules), 108)

    def test_GUARD_GAPS_THREE_AC05_allow_entry_lets_one_file_through(self) -> None:
        allowed = "k8s/service-account.json"
        with temp_root() as root:
            entry = rules_for(root, ["!" + allowed])
            self.assertIsNone(entry.error)
            self.assertFalse(secrets.is_secret(allowed, entry))
            self.assertTrue(secrets.is_secret("service-account.json", entry))
        root = self.project({CONFIG: f'[secrets]\nfiles = ["!{allowed}"]\n', allowed: "{}\n"})
        self.assertEqual(hook(call("Read", str(root), file_path=allowed)), "")
        other = reason(call("Read", str(root), file_path="gcp-service-account.json"))
        self.assertIn(REFUSED_FILE, other)
        payload, rules = self.init(root)
        warned = [w for w in payload["warnings"] if w["code"] == "secret_allow_denied"]
        self.assertEqual([w["files"][0] for w in warned], [allowed])
        self.assertIn("Read(service-account*.json)", rules)


class ServiceAccountCopiesAC05Test(unittest.TestCase):
    """GUARD-GAPS-THREE-AC05: every copy of the secret list names both patterns."""

    SKILLS = ("done", "fix", "help", "implement", "init", "plan", "review", "security", "spec")
    AGENTS = ("architect", "implementer", "knowledge-curator", "reviewer-security")
    COPIES = (
        "specs/features/plugin-base/spec.md",
        "plugin/cli/src/specone/templates/AGENTS.md",
        "docs/install.md",
        *(f"plugin/skills/{n}/SKILL.md" for n in (*SKILLS, "status", "verify")),
        *(f"plugin/agents/{n}.md" for n in AGENTS),
        *(f"plugin/agents/{n}.md" for n in ("reviewer-spec-compliance", "spec-reviewer")),
        "plugin/agents/test-writer.md",
    )

    def test_GUARD_GAPS_THREE_AC05_copies_name_both_patterns(self) -> None:
        for rel in self.COPIES:
            text = (REPO / rel).read_text(encoding="utf-8")
            for pattern in SA:
                with self.subTest(file=rel, pattern=pattern):
                    self.assertTrue(pattern in text, f"{rel} does not name {pattern}")

    def test_GUARD_GAPS_THREE_AC05_sandbox_snippet_and_architecture_count(self) -> None:
        security = (REPO / "docs/security.md").read_text(encoding="utf-8")
        for entry in ('"./**/service-account*.json"', '"./**/*-service-account*.json"'):
            with self.subTest(entry=entry):
                self.assertTrue(entry in security, f"sandbox snippet lacks {entry}")
        arch = flat((REPO / "plugin/cli/ARCHITECTURE.md").read_text(encoding="utf-8"))
        found = re.search(r"DENYLIST: tuple\[str, \.\.\.\] # 55 name", arch)
        self.assertTrue(found, "ARCHITECTURE.md does not give the count 55")


if __name__ == "__main__":
    unittest.main()
