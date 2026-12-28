"""Tests for SECURITY-HARDEN AC03 and AC04: 11 more key and token patterns.

Every test name carries the AC it covers. Secret-like names are only strings
here; no fixture file holds a secret. Init runs in temporary projects.
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from types import ModuleType
from typing import Any

from specone import secrets
from tests.support import make_project, run_cli
from tests.test_secret_list import (
    EXAMPLES,
    NEW_PATTERNS,
    OLD_LIST,
    SETTING_PHRASE,
    flat,
    in_order,
    rule_form,
    rules_for,
    temp_root,
    ticked,
)
from tests.test_secret_list_more import MORE

REPO = Path(__file__).resolve().parents[3]
SRC = REPO / "plugin" / "cli" / "src" / "specone"

TODAY = OLD_LIST + NEW_PATTERNS + MORE  # the 34 patterns before this spec
GH_WINDOWS = "github cli/hosts.yml"
ADDED = (
    "id_" + "ecdsa*",
    "id_" + "dsa*",
    "*.ppk",
    "*.p8",
    "_netrc",
    ".envrc",
    ".vault-token",
    "gh/hosts.yml",
    GH_WINDOWS,
    ".gnupg/",
    ".azure/",
)
FULL = TODAY + ADDED
# Amended by SECRET-MASK-AC03: 8 more patterns after the 45 (53 in all, 104 rules).
from tests.test_secret_mask import NEW_PATTERNS as MASK_ADDED  # noqa: E402

ALL = FULL + MASK_ADDED
NEW_KEY_ITEMS = ("id_" + "ecdsa*", "id_" + "dsa*", "*.ppk", "*.p8", ".gnupg/")
OLD_KEY_ITEMS = (
    "*.pem", "*.key", "*.p12", "*.pfx", "*.jks", "*.keystore", "id_rsa*", "id_ed25519*", ".ssh/",
)  # fmt: skip


def _action_secrets() -> ModuleType:
    """Loads the review Action's mirror from its file (it never imports the CLI)."""
    path = REPO / "review" / "src" / "specone_review" / "secrets.py"
    spec = importlib.util.spec_from_file_location("action_secrets_harden", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses look the module up while it loads
    try:
        spec.loader.exec_module(module)
    finally:
        sys.modules.pop(spec.name, None)
    return module


def _rules(patterns: tuple[str, ...]) -> list[str]:
    """Read and Edit deny rules for built-in patterns, in list order."""
    return [f"{tool}({rule_form(p)})" for p in patterns for tool in ("Read", "Edit")]


# --------------------------------------------------------------------------- AC03


class ListAC03Test(unittest.TestCase):
    """SECURITY-HARDEN-AC03: the secret list adds 11 key and token patterns."""

    def test_SECURITY_HARDEN_AC03_list_is_45_lower_case_patterns_in_order(self) -> None:
        self.assertEqual(tuple(secrets.DENYLIST[:45]), FULL)
        self.assertEqual(tuple(secrets.DENYLIST[:53]), ALL)  # SECRET-MASK-AC03
        self.assertEqual(len(secrets.DENYLIST), 55)  # GUARD-GAPS-THREE-AC05
        for pattern in secrets.DENYLIST:
            with self.subTest(pattern=pattern):
                self.assertEqual(pattern, pattern.lower())

    def test_SECURITY_HARDEN_AC03_matcher_says_secret_in_any_case(self) -> None:
        samples = (
            "id_" + "ecdsa",
            "id_" + "ecdsa.pub",
            "id_" + "dsa",
            "deploy.ppk",
            "AuthKey_ABC123.p8",
            "_netrc",
            ".envrc",
            ".vault-token",
            "~/.config/gh/hosts.yml",
            "C:\\Users\\u\\AppData\\Roaming\\GitHub CLI\\hosts.yml",
            "~/.gnupg/private-keys-v1.d/a.key",
            "~/.azure/msal_token_cache.json",
        )
        for path in samples:
            for form in (path, path.upper(), path.lower()):
                with self.subTest(path=form):
                    self.assertTrue(secrets.is_secret(form))

    def test_SECURITY_HARDEN_AC03_lookalikes_are_not_secret(self) -> None:
        for path in ("hosts.yml", "config/hosts.yml", "envrc.md", "p8.txt",
                     "vault-token.md", "azure.py"):  # fmt: skip
            with self.subTest(path=path):
                self.assertFalse(secrets.is_secret(path))

    def test_SECURITY_HARDEN_AC03_review_mirror_holds_the_same_45(self) -> None:
        mirror = tuple(_action_secrets().DENYLIST)
        self.assertEqual(mirror[:53], ALL)  # SECRET-MASK-AC03
        self.assertEqual(mirror, tuple(secrets.DENYLIST))

    def test_SECURITY_HARDEN_AC03_key_type_files_never_allowed(self) -> None:
        with temp_root() as root:
            for entry in ("!deploy/id_" + "ecdsa", "!id_" + "dsa.pub", "!putty/deploy.ppk",
                          "!keys/AuthKey_ABC123.p8", "!home/.gnupg/pubring.kbx",
                          "!.GnuPG/trustdb.gpg"):  # fmt: skip
                with self.subTest(entry=entry):
                    rules = rules_for(root, [entry])
                    self.assertIsNotNone(rules.error)
                    self.assertIn(secrets.KEY_RULE, rules.error or "")

    def test_SECURITY_HARDEN_AC03_token_files_allowed_one_path_at_a_time(self) -> None:
        with temp_root() as root:
            rules = rules_for(root, ["!.envrc", "!.vault-token", "!tools/_netrc"])
            self.assertIsNone(rules.error)
            for rel in (".envrc", ".vault-token", "tools/_netrc"):
                with self.subTest(allowed=rel):
                    self.assertFalse(secrets.is_secret(rel, rules))
            for rel in ("app/.envrc", "_netrc"):
                with self.subTest(still_secret=rel):
                    self.assertTrue(secrets.is_secret(rel, rules))


class InitAC03Test(unittest.TestCase):
    """SECURITY-HARDEN-AC03: init writes 88 built-in rules; a re-run adds 20."""

    def project(self, files: dict[str, str]) -> Path:
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        return make_project(root, {"pyproject.toml": '[project]\nname = "p"\n', **files})

    def init(self, root: Path) -> dict[str, Any]:
        code, out, err = run_cli(["--root", str(root), "init", "--tools", "claude", "--json"])
        self.assertEqual(code, 0, out + err)
        payload: dict[str, Any] = json.loads(out)
        return payload

    def deny(self, root: Path) -> list[str]:
        data = json.loads((root / ".claude/settings.json").read_text(encoding="utf-8"))
        rules: list[str] = data["permissions"]["deny"]
        return rules

    def test_SECURITY_HARDEN_AC03_init_writes_88_rules_and_none_for_github_cli(self) -> None:
        root = self.project({})
        self.init(root)
        rules = self.deny(root)
        expected = _rules(tuple(p for p in ALL if p != GH_WINDOWS))  # SECRET-MASK-AC03
        self.assertEqual(rules[:104], expected)
        self.assertEqual(len(rules), 108)  # GUARD-GAPS-THREE-AC05
        self.assertFalse([r for r in rules if "github cli" in r.lower()], rules)

    def test_SECURITY_HARDEN_AC03_rerun_adds_only_the_20_missing_rules(self) -> None:
        old = _rules(TODAY)
        self.assertEqual(len(old), 68)
        root = self.project({".claude/settings.json": json.dumps(
            {"permissions": {"deny": old}})})  # fmt: skip
        self.init(root)
        rules = self.deny(root)
        self.assertEqual(rules[:68], old)
        added = tuple(p for p in ADDED + MASK_ADDED if p != GH_WINDOWS)  # SECRET-MASK-AC03
        self.assertEqual(rules[68:104], _rules(added))
        self.assertEqual(len(rules), 108)  # GUARD-GAPS-THREE-AC05


# --------------------------------------------------------------------------- AC04


class PrintedCopiesAC04Test(unittest.TestCase):
    """SECURITY-HARDEN-AC04: every printed copy of the list stays in sync."""

    def test_SECURITY_HARDEN_AC04_shared_block_names_the_45_once_per_skill(self) -> None:
        spec = (REPO / "specs/features/plugin-base/spec.md").read_text(encoding="utf-8")
        block = flat(spec.split("```text shared:secret-files", 1)[1].split("```", 1)[0])
        self.assertEqual(ticked(block)[:53], list(ALL))  # SECRET-MASK-AC03
        for name in EXAMPLES:
            self.assertIn(f"`{name}`", block)
        self.assertIn(SETTING_PHRASE, block)
        found = 0
        for path in sorted((REPO / "plugin/skills").glob("*/SKILL.md")):
            text = flat(path.read_text(encoding="utf-8"))
            if "Never open secret files" in text:
                found += 1
                with self.subTest(skill=path.parent.name):
                    self.assertEqual(text.count(block), 1)
        self.assertGreaterEqual(found, 11)

    def test_SECURITY_HARDEN_AC04_agent_lines_and_portable_copies_name_the_45(self) -> None:
        found = 0
        for folder in (REPO / "plugin/agents", REPO / "plugin/skills", SRC / "templates"):
            for path in sorted(folder.rglob("*.md")):
                text = flat(path.read_text(encoding="utf-8"))
                for line in re.findall(r"Never (?:read|open) secret files.*?(?:\. |$)", text):
                    found += 1
                    with self.subTest(file=str(path.relative_to(REPO))):
                        self.assertTrue(in_order(ticked(line), ALL), line)  # SECRET-MASK-AC03
                        for name in EXAMPLES:
                            self.assertIn(f"`{name}`", line)
                        self.assertIn(SETTING_PHRASE, line)
        self.assertGreater(found, 20)

    def test_SECURITY_HARDEN_AC04_install_doc_names_the_45(self) -> None:
        text = (REPO / "docs/install.md").read_text(encoding="utf-8")
        section = flat(text.split("## Secret files", 1)[1].split("\n## ", 1)[0])
        self.assertTrue(in_order(ticked(section), ALL), section)  # SECRET-MASK-AC03
        for name in EXAMPLES:
            self.assertIn(f"`{name}`", section)
        self.assertIn("[secrets] files", section)

    def test_SECURITY_HARDEN_AC04_key_rule_names_new_key_patterns(self) -> None:
        items = ticked(secrets.KEY_RULE)
        for item in OLD_KEY_ITEMS + NEW_KEY_ITEMS:
            with self.subTest(item=item):
                self.assertIn(item, items)
        with temp_root() as root:
            error = rules_for(root, ["!deploy/id_" + "dsa"]).error or ""
        self.assertTrue(error.startswith("[secrets] files: "), error)
        for item in NEW_KEY_ITEMS:
            with self.subTest(message=item):
                self.assertIn(f"`{item}`", error)

    def test_SECURITY_HARDEN_AC04_route_skills_stay_under_the_trim_limit(self) -> None:
        from tests.test_skill_trim import TRIMMED_BYTES, V019_BYTES, route_bytes

        self.assertLessEqual(route_bytes(), TRIMMED_BYTES * 1.1)
        self.assertLessEqual(route_bytes(), V019_BYTES * 0.8)  # 53,531 bytes


if __name__ == "__main__":
    unittest.main()
