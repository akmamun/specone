"""Tests for SECURITY-CHECKS: deterministic security checks in `specone audit`.

AC01 secret-named files, AC02 secret values, AC03 workflow rules, AC04
unchecked ecosystems, AC05 report, waivers and the read cap, AC06 `MAL-`
advisories, AC07 docs and the security skill.

Every planted value is an obviously fake marker built at run time, so no
real-looking token is committed. No test touches the network: `FakeOsv`
answers every OSV call. Git repositories are temporary, with no global or
system git config.
"""

from __future__ import annotations

import contextlib
import importlib
import json
import os
import re
import sys
import time
import tomllib
import unittest
from collections.abc import Iterator, Mapping
from pathlib import Path
from types import ModuleType
from typing import Any
from unittest import mock

from tests import SLOW_MACHINE
from tests import test_audit as audit_tests
from tests.flow_support import portable_skill_text
from tests.git_support import git, git_env
from tests.osv_records import LODASH_ID, RECORDS, FakeOsv, _affected
from tests.schema_check import check, load_schema
from tests.test_stack import open_spy

REPO = Path(__file__).resolve().parents[3]
CLI_JSON = REPO / "docs" / "cli-json.md"
SECURITY_DOC = REPO / "docs" / "security.md"
SCHEMA = REPO / "docs" / "schemas" / "audit-1.schema.json"
SKILL = REPO / "plugin" / "skills" / "security" / "SKILL.md"
PORTABLE = REPO / "plugin" / "cli" / "src" / "specone" / "templates" / "skills" / "specone-security"
DATE = audit_tests.DATE
SHA = "0123456789abcdef0123456789abcdef01234567"
DIGEST = "ab" * 32

# Fake values, one per secret kind, built from parts at run time.
FAKE: dict[str, str] = {
    "aws-access-key": "AKIA" + "NOTAREALKEY12345",
    "github-token": "ghp_" + "NotARealToken" + "0123456789abcdefXYZ",
    "gitlab-token": "glpat-" + "NotARealToken_0000000",
    "slack-token": "xoxb-" + "not-a-real-token-0",
    "google-api-key": "AIza" + "NotARealKey_" + "0" * 23,
    "stripe-key": "sk_" + "test_" + "NotARealKey0000000",
    "ai-api-key": "sk-" + "ant-" + "NotARealKey_0000000000",
    "npm-token": "npm_" + "NotARealToken" + "0" * 23,
    "jwt": "eyJ" + "NotARealHead00" + ".eyJ" + "NotARealBody00" + "." + "NotARealSign00",
}
PRIVATE_KEY = (
    "-----BEGIN " + "RSA PRIVATE KEY-----\nNOTAREALKEYBODY\n-----END " + "RSA PRIVATE KEY-----"
)


def checks_module() -> ModuleType:
    """Imports `specone.audit_checks` inside the test (a missing module fails only it)."""
    return importlib.import_module("specone.audit_checks")


def write(root: Path, files: Mapping[str, str | bytes]) -> None:
    """Writes text or bytes files below `root`."""
    for rel, body in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(body, bytes):
            path.write_bytes(body)
        else:
            path.write_text(body, encoding="utf-8")


def rules(data: Mapping[str, Any], prefix: str = "") -> list[tuple[str, str, int | None]]:
    """The `(rule, file, line)` of each check finding whose rule starts with `prefix`."""
    return [
        (c["rule"], c["file"], c["line"]) for c in data["checks"] if c["rule"].startswith(prefix)
    ]


def warning_codes(data: Mapping[str, Any]) -> list[str]:
    return [w["code"] for w in data["warnings"]]


class ChecksCase(audit_tests.AuditTestCase):
    """Runs `specone audit` on a temporary project, in git or not."""

    def setUp(self) -> None:
        super().setUp()
        # No global git config: a user's global ignore file never hides a test file.
        self.enterContext(mock.patch.dict(os.environ, git_env()))

    @contextlib.contextmanager
    def project(
        self,
        files: Mapping[str, str | bytes],
        *,
        repo: bool = True,
        tracked: tuple[str, ...] | None = None,
    ) -> Iterator[Path]:
        """A temporary project; with `repo`, a git repository with `tracked` added."""
        with audit_tests.temp_dir() as root:
            write(root, files)
            if repo:
                git(root, "init", "-q")
                names = tuple(files) if tracked is None else tracked
                if names:
                    git(root, "add", "-f", "--", *names)
            yield root

    def audit(self, root: Path, *args: str, fake: Any = None) -> tuple[int, str, str]:
        with audit_tests.chdir(root):
            return self.cli(root, *args, fake=fake if fake is not None else FakeOsv(hits={}))

    def data(self, root: Path, *args: str, fake: Any = None) -> dict[str, Any]:
        code, out, err = self.audit(root, "--json", *args, fake=fake)
        self.assertEqual(code, 0, (out, err))
        data: dict[str, Any] = json.loads(out)
        return data


class SecretFilesAC01(ChecksCase):
    """SECURITY-CHECKS-AC01: secret-named files are listed by path only."""

    FILES: Mapping[str, str] = {
        ".gitignore": "logs/\n",
        ".specone/config.toml": '[secrets]\nfiles = ["!tools/.env.ci"]\n',
        "deploy/.env.production": "TOKEN=NOT-A-REAL-SECRET\n",
        "config/.env": "TOKEN=NOT-A-REAL-SECRET\n",
        "logs/.env": "TOKEN=NOT-A-REAL-SECRET\n",
        "tools/.env.ci": "MODE=ci\n",
        ".env.example": "TOKEN=\n",
        "app.py": "x = 1\n",
    }

    def test_SECURITY_CHECKS_AC01_tracked_untracked_ignored_and_allowed(self) -> None:
        tracked = (".gitignore", ".specone/config.toml", "deploy/.env.production", "app.py")
        with self.project(self.FILES, tracked=tracked) as root:
            data = self.data(root)
        found = [c for c in data["checks"] if c["rule"] == "secret-file"]
        self.assertEqual(
            [(c["file"], c["line"], c["tracked"], c["severity"], c["id"]) for c in found],
            [
                (
                    "deploy/.env.production",
                    None,
                    True,
                    "high",
                    "secret-file:deploy/.env.production",
                ),
                ("config/.env", None, False, "medium", "secret-file:config/.env"),
            ],
        )

    def test_SECURITY_CHECKS_AC01_never_opened_even_when_unreadable(self) -> None:
        if sys.platform == "win32" or os.geteuid() == 0:
            self.skipTest("chmod 000 does not stop reading here")
        with self.project(self.FILES) as root:
            secret = root / "deploy" / ".env.production"
            secret.chmod(0)
            try:
                with open_spy() as opened:
                    data = self.data(root)
            finally:
                secret.chmod(0o600)
        self.assertIn(("secret-file", "deploy/.env.production", None), rules(data, "secret-file"))
        names = {"deploy/.env.production", "config/.env", "logs/.env"}
        self.assertEqual([p for p in opened if any(p.endswith(n) for n in names)], [])

    def test_SECURITY_CHECKS_AC01_outside_git_walks_the_folder(self) -> None:
        files = {
            "api/.env": "TOKEN=NOT-A-REAL-SECRET\n",
            ".hidden/.env": "TOKEN=NOT-A-REAL-SECRET\n",
            "node_modules/pkg/.env": "TOKEN=NOT-A-REAL-SECRET\n",
            "api/main.py": "x = 1\n",
        }
        with self.project(files, repo=False) as root:
            data = self.data(root)
        found = [c for c in data["checks"] if c["rule"] == "secret-file"]
        self.assertEqual(
            [(c["file"], c["tracked"], c["severity"]) for c in found],
            [("api/.env", None, "medium")],
        )


class SecretValuesAC02(ChecksCase):
    """SECURITY-CHECKS-AC02: secret values in text files are found and hidden."""

    def test_SECURITY_CHECKS_AC02_every_kind_with_line_and_severity(self) -> None:
        lines = [PRIVATE_KEY, *(f"value_{n} = '{v}'" for n, v in enumerate(FAKE.values()))]
        with self.project({"config/settings.py": "\n".join(lines) + "\n"}) as root:
            data = self.data(root)
        got = [(c["rule"], c["file"], c["line"], c["severity"]) for c in data["checks"]]
        want = [("secret-value/private-key", "config/settings.py", 1, "high")]
        want += [
            (
                f"secret-value/{kind}",
                "config/settings.py",
                index + 4,
                "medium" if kind == "jwt" else "high",
            )
            for index, kind in enumerate(FAKE)
        ]
        self.assertEqual(sorted(got), sorted(want))
        for item in data["checks"]:
            self.assertEqual(item["id"], f"{item['rule']}:{item['file']}:{item['line']}")

    def test_SECURITY_CHECKS_AC02_same_value_twice_once_two_kinds_twice(self) -> None:
        token, key = FAKE["github-token"], FAKE["aws-access-key"]
        files = {"a.txt": f"{token} {token}\n{token} {key}\n"}
        with self.project(files) as root:
            data = self.data(root)
        self.assertEqual(
            sorted(rules(data)),
            [
                ("secret-value/aws-access-key", "a.txt", 2),
                ("secret-value/github-token", "a.txt", 1),
                ("secret-value/github-token", "a.txt", 2),
            ],
        )

    def test_SECURITY_CHECKS_AC02_binary_large_non_utf8_and_secret_files_skipped(self) -> None:
        token = FAKE["github-token"]
        files: dict[str, str | bytes] = {
            "bin/blob.dat": b"\x00\x01" + token.encode() + b"\n",
            "big/huge.txt": (token + "\n").encode() + b"a" * 1_000_000,
            "enc/latin.txt": b"\xff\xfe caf\xe9 " + token.encode() + b"\n",
            "deploy/.env.production": f"TOKEN={token}\n",
            "ok.py": "x = 1\n",
        }
        with self.project(files) as root, open_spy() as opened:
            data = self.data(root)
        self.assertEqual(rules(data, "secret-value"), [])
        self.assertEqual(
            rules(data, "secret-file"), [("secret-file", "deploy/.env.production", None)]
        )
        shown = json.dumps(data["warnings"])
        for name in ("blob.dat", "huge.txt", "latin.txt", "secret_scan_capped"):
            self.assertNotIn(name, shown)
        self.assertEqual([p for p in opened if p.endswith(".env.production")], [])

    def test_SECURITY_CHECKS_AC02_headers_without_an_end_stay_fast(self) -> None:
        # Review F2: private key headers with no END marker after them are not
        # each scanned to the end of the file.
        header = "-----BEGIN " + "RSA PRIVATE KEY-----\n"
        text = PRIVATE_KEY + "\n" + header * 20_000
        start = time.monotonic()
        found = checks_module().find_values(text)
        self.assertLess(time.monotonic() - start, 5 * SLOW_MACHINE)
        self.assertEqual(found, [("private-key", 0)])

    def test_SECURITY_CHECKS_AC02_named_lockfiles_are_listed_files_too(self) -> None:
        # AC02 covers every listed text file, `pylock.<name>.toml` included
        # (AUDIT-SAFE-INSTALL-AC01 amended: its lockfile reader still never opens it).
        token = FAKE["github-token"]
        files = {"api/pylock.dev.toml": f'index = "https://u:{token}@pkgs.invalid"\n'}
        with self.project(files) as root:
            data = self.data(root)
        self.assertEqual(
            rules(data, "secret-value"), [("secret-value/github-token", "api/pylock.dev.toml", 1)]
        )

    def test_SECURITY_CHECKS_AC02_no_output_holds_the_value_or_a_part(self) -> None:
        token = FAKE["github-token"]
        middle = token[len(token) // 3 : 2 * len(token) // 3]
        files = {
            "config/settings.py": f"TOKEN = '{token}'\n",
            "in.json": '{"findings": [], "waivers": []}\n',
        }
        with self.project(files) as root:
            outputs = []
            for args in (("--json",), (), ("--issue",), ("--issue", "--json")):
                code, out, err = self.audit(root, *args)
                self.assertEqual(code, 0, (out, err))
                outputs.append(out + err)
            code, out, err = self.audit(root, "--sarif", "out.sarif", "--input", "in.json")
            self.assertEqual(code, 0, (out, err))
            outputs += [out + err, (root / "out.sarif").read_text(encoding="utf-8")]
        self.assertIn("secret-value/github-token", outputs[0])
        self.assertIn("checks/secret-value/github-token", outputs[-1])
        for text in outputs:
            self.assertNotIn(token, text)
            self.assertNotIn(middle, text)


STEP = "jobs:\n  a:\n    steps:\n      - uses: actions/{action}@v4\n"
WORKFLOW_PINS = f"""\
on: push
jobs:
  build:
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@{SHA}  # v5
      - uses: ./local-action
      - uses: docker://alpine@sha256:{DIGEST}
      - uses: docker://alpine:3
      # - uses: actions/cache@v4
      - uses: "acme/flows/.github/workflows/w.yml@main"
      - name: pinned upper
        uses: actions/upload-artifact@{SHA.upper()}
"""

PR_TARGET = """\
on:
  pull_request_target:
    types: [opened]
jobs:
  test:
    steps:
      - uses: actions/checkout@{sha}
        with:
          ref: ${{{{ github.event.pull_request.head.sha }}}}
      - run: gh pr checkout ${{{{ github.event.number }}}}
      - run: git fetch origin refs/pull/1/head
      - name: build
        run: |
          git checkout ${{{{ github.head_ref }}}}
      - uses: actions/setup-node@{sha}
        with:
          ref: ${{{{ github.event.pull_request.head.sha }}}}
"""

INJECTION = """\
on: issues
jobs:
  a:
    steps:
      - run: echo "${{ github.event.issue.title }}"
      - run: |
          echo start
          echo "${{ github.event.pull_request.body }}"
          # echo "${{ github.event.issue.body }}"
        env:
          TITLE: ${{ github.event.issue.title }}
      - uses: some/action@0123456789abcdef0123456789abcdef01234567
        with:
          branch: ${{ github.head_ref }}
      - run: echo ${{ github.event.pull_request.head.ref }}
      - run: echo ${{ github.event.pull_request.head.sha }}
      - run: echo ${{ github.event.head_commit.author.name }}
      - run: echo ${{ github.event.repository.name }}
      # - run: echo ${{ github.event.issue.title }}
      - run: >-
          ${{ github.head_ref }}
      - name: ${{ github.event.issue.title }}
        run: echo "${{ github.event.workflow_run.head_branch }}" "${{ github.event.comment.body }}"
"""


class WorkflowRulesAC03(ChecksCase):
    """SECURITY-CHECKS-AC03: GitHub workflow risks are found by text rules."""

    def found(self, text: str) -> list[tuple[str, int]]:
        items = checks_module().workflow_findings(".github/workflows/ci.yml", text)
        for item in items:
            self.assertEqual(item["file"], ".github/workflows/ci.yml")
        return [(item["rule"], item["line"]) for item in items]

    def test_SECURITY_CHECKS_AC03_unpinned_uses_with_exceptions(self) -> None:
        got = self.found(WORKFLOW_PINS)
        self.assertEqual(
            sorted(got),
            [
                ("workflow/unpinned-uses", 5),
                ("workflow/unpinned-uses", 9),
                ("workflow/unpinned-uses", 11),
            ],
        )

    def test_SECURITY_CHECKS_AC03_unpinned_uses_in_flow_style_steps(self) -> None:
        # SECURITY-CHECKS-AC03: a step or job written as `{...}` counts too.
        rule = "workflow/unpinned-uses"
        unpinned = (
            "- {uses: a/b@v1}",
            "- { name: x, uses: 'a/b@v1' }",
            '- {"uses": "a/b@v1", with: {ref: x}}',
            "steps: [{uses: ./local}, {uses: a/b@v1}]",
            "call: {uses: org/flows/.github/workflows/w.yml@main}",
            "- {name: x,\n   uses: a/b@v1}",
        )
        for text in unpinned:
            with self.subTest(unpinned=text):
                self.assertEqual(self.found(text), [(rule, text.count("\n") + 1)])
        fine = (
            f"- {{uses: a/b@{SHA}}}",
            f"- {{name: x,\n   uses: a/b@{SHA}}}",
            f"- {{uses: docker://alpine@sha256:{DIGEST}, name: x}}",
            "- {uses: ./local}  # {uses: a/b@v1}",
            '- {name: "x, uses: a/b@v1"}',
            "# - {uses: a/b@v1}",
            "- run: echo '{uses: a/b@v1}'",
            "- name: this step, uses: a/b@v1",
        )
        for text in fine:
            with self.subTest(fine=text):
                self.assertEqual(self.found(text), [])

    def test_SECURITY_CHECKS_AC03_quoted_keys_and_a_space_before_the_colon(self) -> None:
        # SECURITY-CHECKS-AC03: YAML reads a quoted key as the plain one.
        for text in ('- "uses": a/b@v1', "- name: x\n  'uses': a/b@v1", "- uses : a/b@v1"):
            with self.subTest(text):
                want = [("workflow/unpinned-uses", text.count("\n") + 1)]
                self.assertEqual(self.found(text), want)
        self.assertEqual(self.found(f'- "uses": a/b@{SHA}'), [])
        for key in ('"run"', "run "):
            run = f"- {key}: echo ${{{{ github.event.issue.title }}}}"
            self.assertEqual(self.found(run), [("workflow/template-injection", 1)])
        text = PR_TARGET.format(sha=SHA)
        for key in ('"ref"', "ref "):
            self.assertEqual(self.found(text.replace("ref:", f"{key}:")), self.found(text))

    def test_SECURITY_CHECKS_AC03_pr_target_checkout_of_the_head(self) -> None:
        text = PR_TARGET.format(sha=SHA)
        got = [line for rule, line in self.found(text) if rule == "workflow/pr-target-checkout"]
        self.assertEqual(sorted(got), [9, 10, 11, 14])
        plain = text.replace("pull_request_target:", "pull_request:")
        self.assertNotIn("workflow/pr-target-checkout", [r for r, _l in self.found(plain)])
        commented = text.replace("  pull_request_target:", "  # pull_request_target:\n  push:")
        self.assertNotIn("workflow/pr-target-checkout", [r for r, _l in self.found(commented)])
        late = plain + "      - run: echo pull_request_target\n"
        self.assertNotIn("workflow/pr-target-checkout", [r for r, _l in self.found(late)])

    def test_SECURITY_CHECKS_AC03_template_injection_in_run_only(self) -> None:
        got = sorted(
            line for rule, line in self.found(INJECTION) if rule == "workflow/template-injection"
        )
        self.assertEqual(got, [5, 8, 15, 17, 21, 23])

    def test_SECURITY_CHECKS_AC03_cli_reads_workflows_in_and_outside_git(self) -> None:
        files = {
            ".github/workflows/ci.yaml": "on: push\n" + STEP.format(action="checkout"),
            ".github/workflows/notes.txt": "uses: actions/checkout@v4\n",
        }
        for repo in (True, False):
            with self.subTest(repo=repo), self.project(files, repo=repo) as root:
                data = self.data(root)
            self.assertEqual(
                rules(data, "workflow/"),
                [("workflow/unpinned-uses", ".github/workflows/ci.yaml", 5)],
            )
            item = next(c for c in data["checks"] if c["rule"] == "workflow/unpinned-uses")
            self.assertEqual(
                (item["severity"], item["id"]),
                ("medium", "workflow/unpinned-uses:.github/workflows/ci.yaml:5"),
            )

    def test_SECURITY_CHECKS_AC03_message_names_plain_field_parts_only(self) -> None:
        # Review F11: odd text in a bracket part never reaches the message.
        text = "jobs:\n  a:\n    steps:\n      - run: echo ${{ github.event['odd text'].title }}\n"
        items = checks_module().workflow_findings(".github/workflows/ci.yml", text)
        self.assertEqual([i["rule"] for i in items], ["workflow/template-injection"])
        self.assertNotIn("odd text", items[0]["message"])

    def test_SECURITY_CHECKS_AC03_defaults_run_mapping_is_not_a_script(self) -> None:
        # Review F6: `defaults: run:` holds settings, not a run: value.
        text = (
            "on:\n  pull_request_target:\njobs:\n  a:\n    defaults:\n      run:\n"
            "        shell: bash\n        working-directory: ${{ github.head_ref }}\n"
            "    steps:\n      - run: echo ok\n"
        )
        self.assertEqual(self.found(text), [])

    def test_SECURITY_CHECKS_AC03_long_unclosed_expressions_stay_fast(self) -> None:
        # Review F3: a run: line with many `${{` and no `}}` is read in one pass.
        line = "      - run: echo " + "${{ " * 30_000 + "\n"
        start = time.monotonic()
        self.assertEqual(self.found("on: push\njobs:\n  a:\n    steps:\n" + line), [])
        self.assertLess(time.monotonic() - start, 5 * SLOW_MACHINE)

    def test_SECURITY_CHECKS_AC03_symlinked_workflow_folder_not_followed(self) -> None:
        # Review F4: outside git, a linked `.github` or `.github/workflows` is not read.
        if sys.platform == "win32":
            self.skipTest("symlinks need extra rights on Windows")
        outside = {".github/workflows/ci.yml": "on: push\n" + STEP.format(action="checkout")}
        with self.project(outside, repo=False) as elsewhere:
            for link in (".github", ".github/workflows"):
                with self.subTest(link=link), self.project({"a.py": "x = 1\n"}, repo=False) as root:
                    target = elsewhere / link
                    (root / link).parent.mkdir(parents=True, exist_ok=True)
                    (root / link).symlink_to(target, target_is_directory=True)
                    self.assertEqual(rules(self.data(root), "workflow/"), [])


class EcosystemsAC04(ChecksCase):
    """SECURITY-CHECKS-AC04: unchecked ecosystems are named."""

    def test_SECURITY_CHECKS_AC04_one_warning_per_ecosystem(self) -> None:
        files = {
            "services/billing/pom.xml": "<project/>\n",
            "android/build.gradle.kts": "plugins {}\n",
            "build.gradle": "\n",
            "Cargo.toml": "[package]\n",
            "Cargo.lock": "\n",
            "Gemfile": "\n",
            "composer.json": "{}\n",
            "src/App.csproj": "<Project/>\n",
            "packages.lock.json": "{}\n",
            "secrets/pom.xml": "<project/>\n",
        }
        with self.project(files) as root:
            data = self.data(root)
        got = [w for w in data["warnings"] if w["code"] == "ecosystem_unchecked"]
        want = [
            (
                "Maven or Gradle",
                ["android/build.gradle.kts", "build.gradle", "services/billing/pom.xml"],
            ),
            ("Cargo", ["Cargo.lock", "Cargo.toml"]),
            ("RubyGems", ["Gemfile"]),
            ("Composer", ["composer.json"]),
            ("NuGet", ["packages.lock.json", "src/App.csproj"]),
        ]
        self.assertEqual(
            [(w["app"], w["files"], w["message"]) for w in got],
            [
                (
                    None,
                    paths,
                    f"{', '.join(paths)}: {name} dependencies are not checked by specone audit",
                )
                for name, paths in want
            ],
        )
        self.assertIn(("secret-file", "secrets/pom.xml", None), rules(data, "secret-file"))

    def test_SECURITY_CHECKS_AC04_by_name_only_and_none_without_them(self) -> None:
        names = ["x/Gemfile.lock", "composer.lock", "a/b.py"]
        with open_spy() as opened:
            warnings = checks_module().ecosystem_warnings(names)
        self.assertEqual(opened, [])
        self.assertEqual([w["files"] for w in warnings], [["x/Gemfile.lock"], ["composer.lock"]])
        self.assertEqual(checks_module().ecosystem_warnings(["a.py", "package.json"]), [])
        with self.project({"app.py": "x = 1\n"}) as root:
            self.assertNotIn("ecosystem_unchecked", warning_codes(self.data(root)))


MIXED = {
    "deploy/.env.production": "TOKEN=NOT-A-REAL-SECRET\n",
    "z/token.txt": FAKE["jwt"] + "\n",
    "a/key.txt": FAKE["aws-access-key"] + "\n",
    ".github/workflows/ci.yml": (
        "on: issues\njobs:\n  a:\n    steps:\n      - uses: actions/checkout@v4\n"
        '      - run: echo "${{ github.event.issue.title }}"\n'
    ),
}
UNPINNED_ID = "workflow/unpinned-uses:.github/workflows/ci.yml:5"


class ReportAC05(ChecksCase):
    """SECURITY-CHECKS-AC05: check findings are reported, waived and capped."""

    def test_SECURITY_CHECKS_AC05_shape_sort_and_ids(self) -> None:
        with self.project(MIXED) as root:
            data = self.data(root)
        self.assertEqual(check(data, load_schema("audit-1")), [])
        keys = ["id", "rule", "severity", "file", "line", "tracked", "message", "waiver"]
        for item in data["checks"]:
            self.assertEqual(sorted(item), sorted(keys))
            self.assertIsNone(item["waiver"])
            if item["rule"] != "secret-file":
                self.assertIsNone(item["tracked"])
        self.assertEqual(
            [(c["severity"], c["id"]) for c in data["checks"]],
            [
                ("high", "workflow/template-injection:.github/workflows/ci.yml:6"),
                ("high", "secret-value/aws-access-key:a/key.txt:1"),
                ("high", "secret-file:deploy/.env.production"),
                ("medium", UNPINNED_ID),
                ("medium", "secret-value/jwt:z/token.txt:1"),
            ],
        )
        self.assertIsNone(data["next"])
        self.assertEqual(data["checked"], 0)

    def test_SECURITY_CHECKS_AC05_waive_by_check_id_and_text_lines(self) -> None:
        with self.project(MIXED) as root:
            code, out, err = self.audit(
                root, "waive", UNPINNED_ID, "--reason", "pinned next week", "--by", "Dev"
            )
            self.assertEqual(code, 0, (out, err))
            stored = tomllib.loads((root / ".specone/audit-waivers.toml").read_text("utf-8"))
            self.assertEqual([w["id"] for w in stored["waivers"]], [UNPINNED_ID])
            data = self.data(root)
            code, text, err = self.audit(root)
        self.assertEqual(code, 0, err)
        waived = next(c for c in data["checks"] if c["id"] == UNPINNED_ID)
        self.assertEqual(waived["waiver"]["reason"], "pinned next week")
        until = waived["waiver"]["until"]
        self.assertEqual(sorted(waived["waiver"]), ["at", "by", "reason", "until"])
        lines = text.splitlines()
        self.assertIn(
            f"medium workflow/unpinned-uses .github/workflows/ci.yml:5 waived until {until}", lines
        )
        self.assertIn("high secret-file deploy/.env.production", lines)
        self.assertIn("high workflow/template-injection .github/workflows/ci.yml:6", lines)

    def test_SECURITY_CHECKS_AC05_waive_skill_names_check_ids(self) -> None:
        # Review F1: the owner's waive skill says a check ID takes a reason only.
        text = squash((REPO / "plugin" / "skills" / "waive" / "SKILL.md").read_text("utf-8"))
        self.assertIn("a check ID from `specone audit`", text)

    def test_SECURITY_CHECKS_AC05_owner_words_and_bad_check_ids(self) -> None:
        from specone.owner import waive_argv

        argv = waive_argv(f"{UNPINNED_ID} pinned next week", lambda _word: False)
        self.assertEqual(argv, ["audit", "waive", UNPINNED_ID, "--reason=pinned next week"])
        with self.project(MIXED) as root:
            for bad in (
                "workflow/nope:a.yml:3",
                "workflow/unpinned-uses:a.yml",
                "secret-value/jwt:x",
            ):
                with self.subTest(bad=bad):
                    code, out, err = self.audit(root, "waive", bad, "--reason", "r", "--by", "Dev")
                    self.assertEqual(code, 2, (out, err))
            self.assertFalse((root / ".specone/audit-waivers.toml").exists())

    def test_SECURITY_CHECKS_AC05_sarif_results_and_input_waiver(self) -> None:
        body = {"findings": [], "waivers": [{"id": UNPINNED_ID, "by": "Dev", "reason": "later"}]}
        with self.project({**MIXED, "in.json": json.dumps(body)}) as root:
            code, out, err = self.audit(
                root, "--json", "--sarif", "out.sarif", "--input", "in.json"
            )
            self.assertEqual(code, 0, (out, err))
            log = json.loads((root / "out.sarif").read_text(encoding="utf-8"))
        results = log["runs"][0]["results"]
        self.assertEqual(len(results), 5)
        by_rule = {r["ruleId"]: r for r in results}
        self.assertEqual(by_rule["checks/workflow/template-injection"]["level"], "error")
        self.assertEqual(by_rule["checks/secret-value/jwt"]["level"], "warning")
        self.assertIn("suppressions", by_rule["checks/workflow/unpinned-uses"])
        self.assertNotIn("suppressions", by_rule["checks/secret-file"])
        self.assertEqual(json.loads(out)["report"]["checks"], 5)

    def test_SECURITY_CHECKS_AC05_value_scan_capped_other_checks_run(self) -> None:
        self.assertEqual(checks_module().SCAN_CAP, 50_000_000)
        files = {
            ".github/workflows/a.yml": STEP.format(action="checkout"),
            ".github/workflows/b.yml": STEP.format(action="cache"),
            "deploy/.env.production": "TOKEN=NOT-A-REAL-SECRET\n",
            "x/token.txt": FAKE["github-token"] + "\n",
        }
        with self.project(files) as root, mock.patch.object(checks_module(), "SCAN_CAP", 10):
            data = self.data(root)
        capped = [w for w in data["warnings"] if w["code"] == "secret_scan_capped"]
        self.assertEqual(len(capped), 1)
        self.assertIn("2 file(s) not scanned", capped[0]["message"])
        self.assertEqual(rules(data, "secret-value"), [])
        self.assertEqual(len(rules(data, "workflow/unpinned-uses")), 2)
        self.assertEqual(len(rules(data, "secret-file")), 1)


MAL_ID = "MAL-2099-0001"
GHSA_MAL = "GHSA-mmal-mmal-mmal"


class MaliciousAC06(ChecksCase):
    """SECURITY-CHECKS-AC06: malicious package advisories are critical."""

    def test_SECURITY_CHECKS_AC06_mal_id_or_alias_is_critical(self) -> None:
        records = {
            **RECORDS,
            MAL_ID: {
                "id": MAL_ID,
                "summary": "Malicious code in lodash",
                "database_specific": {"severity": "LOW"},
                "severity": [
                    {"type": "CVSS_V3", "score": "CVSS:3.1/AV:N/AC:H/PR:H/UI:R/S:U/C:N/I:N/A:L"}
                ],
                "affected": [_affected("npm", "lodash", [])],
            },
            GHSA_MAL: {
                "id": GHSA_MAL,
                "aliases": ["MAL-2099-0002"],
                "summary": "Malicious code",
                "affected": [_affected("npm", "lodash", [])],
            },
        }
        fake = FakeOsv(
            hits={("npm", "lodash", "4.17.20"): [LODASH_ID, MAL_ID, GHSA_MAL]}, records=records
        )
        with self.project(audit_tests.PROJECT) as root:
            data = self.data(root, fake=fake)
        self.assertEqual(check(data, load_schema("audit-1")), [])
        by_id = {a["id"]: a for a in data["advisories"]}
        self.assertEqual(
            by_id[MAL_ID]["severity"],
            {
                "level": "critical",
                "source": "malicious",
                "vectors": ["CVSS:3.1/AV:N/AC:H/PR:H/UI:R/S:U/C:N/I:N/A:L"],
            },
        )
        self.assertEqual(by_id[GHSA_MAL]["severity"]["level"], "critical")
        self.assertEqual(by_id[GHSA_MAL]["severity"]["source"], "malicious")
        self.assertEqual(data["advisories"][0]["severity"]["level"], "critical")

    def test_SECURITY_CHECKS_AC06_schema_allows_malicious(self) -> None:
        text = SCHEMA.read_text(encoding="utf-8")
        self.assertIn('"malicious"', text)


def section(text: str, heading: str) -> str:
    """The body under a Markdown heading, up to the next heading of the same or higher level."""
    level = len(heading) - len(heading.lstrip("#"))
    start = text.index(heading + "\n")
    rest = text[start + len(heading) + 1 :]
    stop = re.search(rf"^#{{1,{level}}} ", rest, re.M)
    return rest[: stop.start()] if stop else rest


def squash(text: str) -> str:
    return " ".join(text.split())


RULE_SEVERITIES = (
    ("secret-file", "high"),
    ("secret-value/<kind>", "high"),
    ("workflow/unpinned-uses", "medium"),
    ("workflow/pr-target-checkout", "high"),
    ("workflow/template-injection", "high"),
)


class DocsAC07(unittest.TestCase):
    """SECURITY-CHECKS-AC07: docs and the security skill show the checks."""

    def test_SECURITY_CHECKS_AC07_cli_json_and_schema_describe_checks(self) -> None:
        doc = squash(section(CLI_JSON.read_text(encoding="utf-8"), "## specone.audit/1"))
        for word in (
            "`checks`",
            "check ID",
            "`ecosystem_unchecked`",
            "`secret_scan_capped`",
            "`jwt`",
        ):
            self.assertIn(word, doc)
        for rule, severity in RULE_SEVERITIES:
            self.assertRegex(doc, rf"`{re.escape(rule)}` \(`?{severity}")
        schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
        self.assertIn("checks", schema["required"])
        item = schema["properties"]["checks"]["items"]
        self.assertEqual(
            sorted(item["required"]),
            sorted(["id", "rule", "severity", "file", "line", "tracked", "message", "waiver"]),
        )
        self.assertTrue(schema["properties"]["checks"].get("description"))

    def test_SECURITY_CHECKS_AC07_security_doc_subsection(self) -> None:
        text = SECURITY_DOC.read_text(encoding="utf-8")
        self.assertEqual(text.count("### Deterministic checks"), 1)
        # The subsection sits in SECURITY-COVERAGE's coverage section; before that
        # section existed, under "What the audit checks" (Constraints, corner cases).
        coverage = "## What specone checks and what it does not"
        home = coverage if coverage in text else "## What the audit checks"
        self.assertIn("### Deterministic checks", section(text, home))
        body = squash(section(text, "### Deterministic checks"))
        for word in (
            "secret-file",
            "secret-value/",
            "workflow/unpinned-uses",
            "workflow/pr-target-checkout",
            "workflow/template-injection",
            "ecosystem_unchecked",
            "MAL-",
            "critical",
            "git history",
            "IaC",
            "container",
            "review Action",
            "D0019",
        ):
            self.assertIn(word, body)

    def test_SECURITY_CHECKS_AC07_skill_shows_checks_and_copies_agree(self) -> None:
        text = squash(SKILL.read_text(encoding="utf-8"))
        self.assertIn("`checks[]`", text)
        self.assertRegex(text, r"open check finding")
        self.assertRegex(text, r"never open the file a `secret-file` finding names")
        portable = (PORTABLE / "SKILL.md").read_text(encoding="utf-8")
        self.assertEqual(portable, portable_skill_text("security"))

    def test_SECURITY_CHECKS_AC07_check_waiver_line_names_both_forms(self) -> None:
        # Review F12: the open check finding line gives the waiver for every tool (AC05).
        text = squash(SKILL.read_text(encoding="utf-8"))
        start = text.index("list each open check finding")
        line = text[start : text.index("## ", start)]
        self.assertIn("in Claude Code `/specone:waive <check ID> <reason>`", line)
        self.assertIn("specone audit waive '<check ID>' --reason '<reason>'", line)

    def test_SECURITY_CHECKS_AC07_skill_drops_code_finding_checks_report(self) -> None:
        # Final check: a code finding at a file:line that checks[] reports is not listed twice.
        text = squash(SKILL.read_text(encoding="utf-8"))
        self.assertIn(
            "Drop each code finding whose `file` and `line` a `checks[]` item already reports", text
        )
        self.assertIn("not in the step 5 list or the step 8 report twice", text)
        portable = (PORTABLE / "SKILL.md").read_text(encoding="utf-8")
        self.assertEqual(portable, portable_skill_text("security"))


if __name__ == "__main__":
    unittest.main()
