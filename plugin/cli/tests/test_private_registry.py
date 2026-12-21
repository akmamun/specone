"""Tests for keeping private-registry packages out of OSV (spec: PRIVATE-REGISTRY).

Every test runs `specone audit --json` in-process with a fake OSV transport
(`tests/osv_records.py`), so no test touches the network; Go tests answer
every `go` call with a missing-tool error. Failure messages stay short.
"""

from __future__ import annotations

import json
import os
from typing import Any
from unittest import mock

from tests.git_support import REPO
from tests.osv_records import FakeOsv
from tests.test_fix_deps_init import Case, sent
from tests.test_go_audit import GoAuditTestCase

PRIVATE_HOST = "npm.acme.example"
PRIVATE_PY = "pypi.acme.example"
LEAKS = ("acme.example", "tok", "1.0.0")  # never in a private row

NPM_PACKAGE = json.dumps(
    {
        "name": "web",
        "dependencies": {"lodash": "^4.17.20", "@acme/billing": "^1.0.0", "left-pad": "^1.3.0"},
    }
)


def npm_lock_v3(billing_url: str) -> str:
    """A v3 package-lock with public, private and no-URL entries.

    lodash is public (userinfo, upper case and a port in its URL),
    @acme/billing comes from `billing_url` with its only child `ms` (public),
    and left-pad has no `resolved`.
    """
    return json.dumps(
        {
            "name": "web",
            "lockfileVersion": 3,
            "packages": {
                "": {
                    "name": "web",
                    "dependencies": {
                        "lodash": "^4.17.20",
                        "@acme/billing": "^1.0.0",
                        "left-pad": "^1.3.0",
                    },
                },
                "node_modules/lodash": {
                    "version": "4.17.20",
                    "resolved": "https://tok@Registry.NPMJS.org:443/lodash/-/lodash-4.17.20.tgz",
                },
                "node_modules/@acme/billing": {
                    "version": "1.0.0",
                    "resolved": billing_url,
                    "dependencies": {"ms": "^2.1.3"},
                },
                "node_modules/ms": {
                    "version": "2.1.3",
                    "resolved": "https://registry.npmjs.org/ms/-/ms-2.1.3.tgz",
                },
                "node_modules/left-pad": {"version": "1.3.0"},
            },
        }
    )


BILLING_URL = f"https://tok@{PRIVATE_HOST}/@acme/billing/-/billing-1.0.0.tgz"

NPM_V1 = json.dumps(
    {
        "name": "web",
        "lockfileVersion": 1,
        "dependencies": {
            "lodash": {
                "version": "4.17.20",
                "resolved": "https://registry.npmjs.org/lodash/-/lodash-4.17.20.tgz",
            },
            "@acme/billing": {"version": "1.0.0", "resolved": BILLING_URL},
            "left-pad": {"version": "1.3.0"},
        },
    }
)

YARN_V1 = f"""# yarn lockfile v1


lodash@^4.17.20:
  version "4.17.20"
  resolved "https://registry.yarnpkg.com/lodash/-/lodash-4.17.20.tgz#aaaa"
  integrity sha512-AAAA

"@acme/billing@^1.0.0":
  version "1.0.0"
  resolved "{BILLING_URL}#bbbb"
  integrity sha512-BBBB
  dependencies:
    ms "^2.1.3"

ms@^2.1.3:
  version "2.1.3"
  resolved "https://registry.yarnpkg.com/ms/-/ms-2.1.3.tgz#cccc"
  integrity sha512-CCCC

left-pad@^1.3.0:
  version "1.3.0"
  resolved "https://registry.yarnpkg.com/left-pad/-/left-pad-1.3.0.tgz#dddd"
  integrity sha512-DDDD
"""

NPM_CASES: dict[str, dict[str, str]] = {
    "package-lock v3": {
        "web/package.json": NPM_PACKAGE,
        "web/package-lock.json": npm_lock_v3(BILLING_URL),
    },
    "package-lock v1": {"web/package.json": NPM_PACKAGE, "web/package-lock.json": NPM_V1},
    "yarn v1": {"web/package.json": NPM_PACKAGE, "web/yarn.lock": YARN_V1},
}

PYPROJECT = (
    '[project]\nname = "api"\nversion = "0.1.0"\n'
    'dependencies = ["requests>=2.31", "acme-billing", "acme-local"]\n'
)
UV_LOCK = f"""version = 1
requires-python = ">=3.11"

[[package]]
name = "api"
version = "0.1.0"
source = {{ editable = "." }}
dependencies = [{{ name = "requests" }}, {{ name = "acme-billing" }}, {{ name = "acme-local" }}]

[[package]]
name = "requests"
version = "2.31.0"
source = {{ registry = "https://PyPI.org/simple" }}

[[package]]
name = "acme-billing"
version = "1.0.0"
source = {{ registry = "https://tok@{PRIVATE_PY}/simple" }}
dependencies = [{{ name = "idna" }}]

[[package]]
name = "idna"
version = "3.6"
source = {{ registry = "https://pypi.org/simple" }}

[[package]]
name = "acme-local"
version = "1.0.0"
source = {{ registry = "../wheels" }}
"""
POETRY_PROJECT = (
    '[tool.poetry]\nname = "api"\nversion = "0.1.0"\n\n'
    '[tool.poetry.dependencies]\npython = "^3.11"\nrequests = "^2.31"\n'
    'acme-billing = { version = "^1.0", source = "acme" }\n'
)
POETRY_LOCK = f"""[[package]]
name = "requests"
version = "2.31.0"
optional = false
python-versions = ">=3.7"

[[package]]
name = "acme-billing"
version = "1.0.0"
optional = false
python-versions = "*"

[package.source]
type = "legacy"
url = "https://{PRIVATE_PY}/simple"
reference = "acme"

[metadata]
lock-version = "2.0"
python-versions = "^3.11"
content-hash = "0"
"""
PIPFILE = (
    '[[source]]\nurl = "https://pypi.org/simple"\nverify_ssl = true\nname = "pypi"\n\n'
    f'[[source]]\nurl = "https://{PRIVATE_PY}/simple"\nverify_ssl = true\nname = "acme"\n\n'
    '[packages]\nrequests = "*"\nacme-billing = {version = "*", index = "acme"}\n'
)
PIPFILE_LOCK = json.dumps(
    {
        "_meta": {
            "hash": {"sha256": "0000"},
            "pipfile-spec": 6,
            "requires": {},
            "sources": [
                {"name": "pypi", "url": "https://pypi.org/simple", "verify_ssl": True},
                {"name": "acme", "url": f"https://{PRIVATE_PY}/simple", "verify_ssl": True},
            ],
        },
        "default": {
            "requests": {"hashes": ["sha256:aaaa"], "version": "==2.31.0"},
            "acme-billing": {"hashes": ["sha256:bbbb"], "index": "acme", "version": "==1.0.0"},
        },
        "develop": {},
    }
)
PY_CASES: dict[str, tuple[dict[str, str], set[str]]] = {
    "uv.lock": (
        {"api/pyproject.toml": PYPROJECT, "api/uv.lock": UV_LOCK},
        {"acme-billing", "acme-local"},
    ),
    "poetry.lock": (
        {"api/pyproject.toml": POETRY_PROJECT, "api/poetry.lock": POETRY_LOCK},
        {"acme-billing"},
    ),
    "Pipfile.lock": (
        {"api/Pipfile": PIPFILE, "api/Pipfile.lock": PIPFILE_LOCK},
        {"acme-billing"},
    ),
}


def error_schema(out: str, err: str) -> str | None:
    """The `schema` of the JSON error payload on stdout or stderr."""
    for text in (out, err):
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict):
            return data.get("schema")
    return None


class PrivateCase(Case):
    """Shared checks for private rows."""

    def private_rows(self, payload: dict[str, Any]) -> dict[str, dict[str, Any]]:
        """The `not_checkable` rows with the reason `private registry`, by name."""
        rows = payload.get("not_checkable") or []
        return {r["name"]: r for r in rows if r.get("reason") == "private registry"}

    def check_row(self, row: dict[str, Any]) -> None:
        """A private row has no constraint and no URL, host, token or version text."""
        self.assertIsNone(row.get("constraint"), "private row has a constraint")
        text = json.dumps(row)
        for leak in LEAKS:
            self.assertFalse(leak in text, f"private row holds {leak!r}")


class NpmAC01Test(PrivateCase):
    """PRIVATE-REGISTRY-AC01: private npm and yarn entries are not sent."""

    def test_PRIVATE_REGISTRY_AC01_private_npm_entries_not_sent(self) -> None:
        for label, files in NPM_CASES.items():
            with self.subTest(lock=label):
                fake = FakeOsv()
                code, payload = self.audit_json(self.project(files), fake)
                self.assertEqual(code, 0, "audit failed")
                names = {name for _eco, name, _v in sent(fake)}
                self.assertFalse("@acme/billing" in names, "private package sent")
                self.assertTrue({"lodash", "left-pad"} <= names, "public package not sent")
                if label != "package-lock v1":  # v1 has no tree walk
                    self.assertFalse("ms" in names, "walked below a private entry")
                rows = self.private_rows(payload)
                self.assertEqual(set(rows), {"@acme/billing"}, "private rows")
                self.check_row(rows["@acme/billing"])

    def test_PRIVATE_REGISTRY_AC01_other_non_registry_reason_unchanged(self) -> None:
        # Git, path, file and URL entries keep `not a registry entry`.
        files = {
            "web/package.json": NPM_PACKAGE,
            "web/package-lock.json": npm_lock_v3("git+ssh://git@github.com/acme/billing.git#abc"),
        }
        _code, payload = self.audit_json(self.project(files), FakeOsv())
        reasons = {r["name"]: r["reason"] for r in payload.get("not_checkable") or []}
        self.assertEqual(reasons.get("@acme/billing"), "not a registry entry", "reason changed")


class PythonAC02Test(PrivateCase):
    """PRIVATE-REGISTRY-AC02: private Python entries are not sent."""

    def test_PRIVATE_REGISTRY_AC02_private_python_entries_not_sent(self) -> None:
        for label, (files, private) in PY_CASES.items():
            with self.subTest(lock=label):
                fake = FakeOsv()
                code, payload = self.audit_json(self.project(files), fake)
                self.assertEqual(code, 0, "audit failed")
                names = {name for _eco, name, _v in sent(fake)}
                self.assertFalse(private & names, "private package sent")
                self.assertTrue("requests" in names, "public package not sent")
                if label == "uv.lock":
                    self.assertFalse("idna" in names, "walked below a private entry")
                rows = self.private_rows(payload)
                self.assertEqual(set(rows), private, "private rows")
                for row in rows.values():
                    self.check_row(row)


class ProxyAC03Test(PrivateCase):
    """PRIVATE-REGISTRY-AC03: proxy hosts can be named public."""

    CONFIG = '[audit]\npublic_registries = ["npm.acme.example", "PyPI.Acme.Example"]\n'

    def test_PRIVATE_REGISTRY_AC03_named_hosts_are_public(self) -> None:
        files = {**NPM_CASES["package-lock v3"], ".specone/config.toml": self.CONFIG}
        fake = FakeOsv()
        code, payload = self.audit_json(self.project(files), fake)
        self.assertEqual(code, 0, "audit failed")
        names = {name for _eco, name, _v in sent(fake)}
        self.assertTrue({"@acme/billing", "ms"} <= names, "proxy packages not sent")
        self.assertEqual(self.private_rows(payload), {}, "proxy packages listed private")
        files = {**PY_CASES["uv.lock"][0], ".specone/config.toml": self.CONFIG}
        fake = FakeOsv()
        self.audit_json(self.project(files), fake)
        names = {name for _eco, name, _v in sent(fake)}
        self.assertTrue("acme-billing" in names, "upper-case proxy entry not public")

    def test_PRIVATE_REGISTRY_AC03_bad_values_refused_before_osv(self) -> None:
        for value in (
            '"npm.acme.example"',
            "[1]",
            '["https://npm.acme.example"]',
            '["npm.acme.example/x"]',
            '["npm.acme.example:8080"]',
            '["tok@npm.acme.example"]',
            '["*.acme.example"]',
            '["npm acme"]',
        ):
            with self.subTest(value=value):
                files = {
                    **NPM_CASES["package-lock v3"],
                    ".specone/config.toml": f"[audit]\npublic_registries = {value}\n",
                }
                fake = FakeOsv()
                code, out, err = self.cli(self.project(files), "--json", fake=fake)
                self.assertEqual(code, 1, "bad value not refused")
                self.assertTrue("[audit] public_registries" in out + err, "key not named")
                self.assertEqual(error_schema(out, err), "specone.error/1", "not an error payload")
                self.assertEqual(fake.batch_calls(), [], "OSV called")


GOPRIVATE = "github.com/acme/*, ,example.org/x"
GO_MOD = (
    "module example.com/svc\n\ngo 1.22\n\nrequire (\n"
    "\tgithub.com/acme/billing v1.0.0\n"
    "\tgithub.com/acme/billing/v2 v2.0.0 // indirect\n"
    "\texample.org/x/y v0.1.0\n"
    "\tgithub.com/acmeco/z v1.2.0\n"
    ")\n"
)
GO_SUM = "".join(
    f"{m} {v} h1:{c * 43}=\n{m} {v}/go.mod h1:{c * 43}=\n"
    for m, v, c in (
        ("github.com/acme/billing", "v1.0.0", "A"),
        ("github.com/acme/billing/v2", "v2.0.0", "B"),
        ("example.org/x/y", "v0.1.0", "C"),
        ("github.com/acmeco/z", "v1.2.0", "D"),
    )
)
GO_FILES = {"svc/go.mod": GO_MOD, "svc/go.sum": GO_SUM, "svc/main.go": "package main\n"}


class GoAC04Test(GoAuditTestCase, Case):
    """PRIVATE-REGISTRY-AC04: GOPRIVATE modules are not sent."""

    def run_audit(self, goprivate: str | None) -> tuple[int, dict[str, Any], FakeOsv, str]:
        env = dict(os.environ)
        env.pop("GOPRIVATE", None)
        if goprivate is not None:
            env["GOPRIVATE"] = goprivate
        root = self.project(GO_FILES)
        fake = FakeOsv()
        with mock.patch.dict(os.environ, env, clear=True):
            code, out, err = self.cli(root, "--json", fake=fake)
        try:
            payload = json.loads(out)
        except json.JSONDecodeError:
            payload = {}
        return code, payload, fake, out + err

    def test_PRIVATE_REGISTRY_AC04_matching_modules_not_sent(self) -> None:
        code, payload, fake, _all = self.run_audit(GOPRIVATE)
        self.assertEqual(code, 0, "audit failed")
        names = {name for _eco, name, _v in sent(fake)}
        private = {"github.com/acme/billing", "github.com/acme/billing/v2", "example.org/x/y"}
        self.assertFalse(private & names, "GOPRIVATE module sent")
        self.assertTrue("github.com/acmeco/z" in names, "public module not sent")
        rows = {
            r["name"]
            for r in payload.get("not_checkable") or []
            if r.get("reason") == "private registry"
        }
        self.assertEqual(rows, private, "private rows")

    def test_PRIVATE_REGISTRY_AC04_unset_changes_nothing(self) -> None:
        for value in (None, ""):
            with self.subTest(goprivate=value):
                _code, _payload, fake, _all = self.run_audit(value)
                names = {name for _eco, name, _v in sent(fake)}
                self.assertTrue("github.com/acme/billing" in names, "module not sent")

    def test_PRIVATE_REGISTRY_AC04_malformed_pattern_refused(self) -> None:
        code, _payload, fake, text = self.run_audit("github.com/[acme")
        self.assertEqual(code, 1, "malformed GOPRIVATE not refused")
        self.assertTrue('"specone.error/1"' in text, "not an error payload")
        self.assertTrue("GOPRIVATE" in text, "GOPRIVATE not named")
        self.assertEqual(fake.batch_calls(), [], "OSV called")


def flat(rel: str) -> str:
    """The file's text with spacing made even."""
    return " ".join((REPO / rel).read_text(encoding="utf-8").split())


class DocsAC05Test(Case):
    """PRIVATE-REGISTRY-AC05: the docs say what is and is not sent."""

    def test_PRIVATE_REGISTRY_AC05_security_doc(self) -> None:
        text = flat("docs/security.md")
        for words in (
            "private registry",
            "registry.npmjs.org",
            "pypi.org",
            "[audit] public_registries",
            "GOPRIVATE",
            "pnpm-lock.yaml",
            "yarn berry",
            "pdm.lock",
            "requirements.txt",
            "go env -w",
            "registry.yarnpkg.com",
            "files.pythonhosted.org",
            "no lockfile",
            "dependencies of a private package",
            "no `resolved`",
        ):
            with self.subTest(words=words):
                self.assertTrue(words in text, f"{words!r} missing")
        self.assertFalse("also packages from a private registry" in text, "old text kept")

    def test_PRIVATE_REGISTRY_AC05_guide_and_troubleshooting(self) -> None:
        guide = (REPO / "docs/guide.md").read_text(encoding="utf-8")
        rows = [line for line in guide.splitlines() if line.startswith("| `[audit]`")]
        self.assertTrue(
            any("public_registries" in r and "acme" in r for r in rows), "no [audit] row"
        )
        trouble = flat("docs/troubleshooting.md")
        self.assertTrue("private registry" in trouble, "no troubleshooting section")
        self.assertTrue("[audit] public_registries" in trouble, "no fix named")


ALIAS_PACKAGE = json.dumps({"name": "web", "dependencies": {"billing": "npm:@acme/billing@^1.0.0"}})
ALIAS_LOCK = json.dumps(
    {
        "name": "web",
        "lockfileVersion": 3,
        "packages": {
            "": {"name": "web", "dependencies": {"billing": "npm:@acme/billing@^1.0.0"}},
            "node_modules/billing": {
                "name": "@acme/billing",
                "version": "1.0.0",
                "resolved": BILLING_URL,
            },
        },
    }
)
MIXED_PACKAGE = json.dumps({"name": "web", "dependencies": {"lodash": "^4.17.20", "ms": "^2.1.3"}})
MIXED_LOCK = json.dumps(
    {
        "name": "web",
        "lockfileVersion": 3,
        "packages": {
            "": {"name": "web", "dependencies": {"lodash": "^4.17.20", "ms": "^2.1.3"}},
            "node_modules/lodash": {
                "version": "4.17.20",
                "resolved": "https://registry.npmjs.org/lodash/-/lodash-4.17.20.tgz",
                "dependencies": {"ms": "2.0.0", "@acme/inner": "^1.0.0"},
            },
            "node_modules/lodash/node_modules/ms": {
                "version": "2.0.0",
                "resolved": f"https://{PRIVATE_HOST}/ms/-/ms-2.0.0.tgz",
            },
            "node_modules/@acme/inner": {
                "version": "1.0.0",
                "resolved": f"https://{PRIVATE_HOST}/@acme/inner/-/inner-1.0.0.tgz",
            },
            "node_modules/ms": {
                "version": "2.1.3",
                "resolved": "https://registry.npmjs.org/ms/-/ms-2.1.3.tgz",
            },
        },
    }
)
PIPFILE_FALLBACK = (
    f'[[source]]\nurl = "https://{PRIVATE_PY}/simple"\nverify_ssl = true\nname = "acme"\n\n'
    '[packages]\nrequests = {version = "*", index = "pypi"}\nacme-billing = "*"\nacme-x = "*"\n'
)
PIPFILE_FALLBACK_LOCK = json.dumps(
    {
        "_meta": {
            "hash": {"sha256": "0000"},
            "pipfile-spec": 6,
            "requires": {},
            "sources": [
                {"name": "acme", "url": f"https://{PRIVATE_PY}/simple", "verify_ssl": True},
                {"name": "pypi", "url": "https://pypi.org/simple", "verify_ssl": True},
            ],
        },
        "default": {
            "requests": {"hashes": ["sha256:aaaa"], "index": "pypi", "version": "==2.31.0"},
            "acme-billing": {"hashes": ["sha256:bbbb"], "version": "==1.0.0"},
            "acme-x": {"hashes": ["sha256:cccc"], "index": "nowhere", "version": "==1.0.0"},
        },
        "develop": {},
    }
)


TWIN_PACKAGE = json.dumps(
    {"name": "web", "dependencies": {"lodash": "npm:@acme/lodash@4.17.21", "other": "^1"}}
)
TWIN_LOCK = json.dumps(
    {
        "name": "web",
        "lockfileVersion": 3,
        "packages": {
            "": {"name": "web", "dependencies": json.loads(TWIN_PACKAGE)["dependencies"]},
            "node_modules/lodash": {
                "name": "@acme/lodash",
                "version": "4.17.21",
                "resolved": f"https://{PRIVATE_HOST}/@acme/lodash/-/lodash-4.17.21.tgz",
            },
            "node_modules/other": {
                "version": "1.0.0",
                "resolved": "https://registry.npmjs.org/other/-/other-1.0.0.tgz",
                "dependencies": {"lodash": "4.17.21"},
            },
            "node_modules/other/node_modules/lodash": {
                "version": "4.17.21",
                "resolved": "https://registry.npmjs.org/lodash/-/lodash-4.17.21.tgz",
            },
        },
    }
)


class ReviewFixesTest(PrivateCase):
    """Review fixes for PRIVATE-REGISTRY (F5, F8, F9, F11, F13)."""

    def names_sent(self, files: dict[str, str]) -> tuple[set[tuple[str, str]], dict[str, Any]]:
        fake = FakeOsv()
        code, payload = self.audit_json(self.project(files), fake)
        self.assertEqual(code, 0, "audit failed")
        return {(name, version) for _eco, name, version in sent(fake)}, payload

    def test_PRIVATE_REGISTRY_AC01_alias_from_private_host_not_sent(self) -> None:
        pairs, payload = self.names_sent(
            {"web/package.json": ALIAS_PACKAGE, "web/package-lock.json": ALIAS_LOCK}
        )
        names = {name for name, _v in pairs}
        self.assertFalse({"billing", "@acme/billing"} & names, "aliased private package sent")
        self.assertEqual(set(self.private_rows(payload)), {"billing"}, "private rows")

    def test_PRIVATE_REGISTRY_AC01_alias_hides_no_public_twin(self) -> None:
        package, lock = TWIN_PACKAGE, TWIN_LOCK
        pairs, payload = self.names_sent(
            {"web/package.json": package, "web/package-lock.json": lock}
        )
        self.assertTrue(("lodash", "4.17.21") in pairs, "public twin of an alias not sent")
        self.assertFalse("@acme/lodash" in {n for n, _v in pairs}, "private package sent")
        self.assertEqual(set(self.private_rows(payload)), {"lodash"}, "private rows")

    def test_PRIVATE_REGISTRY_AC01_nested_alias_hides_no_direct(self) -> None:
        package = json.dumps({"name": "web", "dependencies": {"lodash": "^4.17.21", "other": "^1"}})
        lock = json.dumps(
            {
                "name": "web",
                "lockfileVersion": 3,
                "packages": {
                    "": {"name": "web", "dependencies": json.loads(package)["dependencies"]},
                    "node_modules/lodash": {
                        "version": "4.17.21",
                        "resolved": "https://registry.npmjs.org/lodash/-/lodash-4.17.21.tgz",
                    },
                    "node_modules/other": {
                        "version": "1.0.0",
                        "resolved": "https://registry.npmjs.org/other/-/other-1.0.0.tgz",
                        "dependencies": {"lodash": "npm:@acme/lodash@4.17.21"},
                    },
                    "node_modules/other/node_modules/lodash": {
                        "name": "@acme/lodash",
                        "version": "4.17.21",
                        "resolved": f"https://{PRIVATE_HOST}/@acme/lodash/-/lodash-4.17.21.tgz",
                    },
                },
            }
        )
        pairs, payload = self.names_sent(
            {"web/package.json": package, "web/package-lock.json": lock}
        )
        self.assertTrue(("lodash", "4.17.21") in pairs, "public direct dependency hidden")
        self.assertEqual(self.private_rows(payload), {}, "public direct dependency listed private")

    def test_PRIVATE_REGISTRY_AC01_alias_twin_marked_transitive(self) -> None:
        from specone import audit
        from specone.stack.detect import detect

        root = self.project({"web/package.json": TWIN_PACKAGE, "web/package-lock.json": TWIN_LOCK})
        detection = detect(root)
        trees, _warnings, private = audit._trees(root, detection)
        marks = audit.transitive_marks(detection, trees, None, private)
        mark = marks.get(audit.Query("npm", "lodash", "4.17.21")) or {}
        self.assertEqual(mark.get("transitive"), True, "public twin marked direct")
        self.assertEqual(mark.get("via"), ["other"], "public twin has no parents")

    def test_PRIVATE_REGISTRY_AC01_workspace_alias(self) -> None:
        # web's own alias is hoisted to the root; another root alias must not
        # hide web's own public lodash at the same version.
        deps = {"billing": "npm:@acme/billing@^1.0.0", "lodash": "^4.17.21"}
        lock = json.dumps(
            {
                "name": "root",
                "lockfileVersion": 3,
                "packages": {
                    "": {"name": "root", "workspaces": ["web"]},
                    "web": {"name": "web", "dependencies": deps},
                    "node_modules/web": {"resolved": "web", "link": True},
                    "node_modules/billing": {
                        "name": "@acme/billing",
                        "version": "1.0.0",
                        "resolved": BILLING_URL,
                    },
                    "node_modules/lodash": {
                        "name": "@acme/lodash",
                        "version": "4.17.21",
                        "resolved": f"https://{PRIVATE_HOST}/@acme/lodash/-/lodash-4.17.21.tgz",
                    },
                    "web/node_modules/lodash": {
                        "version": "4.17.21",
                        "resolved": "https://registry.npmjs.org/lodash/-/lodash-4.17.21.tgz",
                    },
                },
            }
        )
        files = {
            "package.json": json.dumps({"name": "root", "workspaces": ["web"]}),
            "package-lock.json": lock,
            "web/package.json": json.dumps({"name": "web", "dependencies": deps}),
        }
        pairs, payload = self.names_sent(files)
        names = {n for n, _v in pairs}
        self.assertFalse({"billing", "@acme/billing", "@acme/lodash"} & names, "private sent")
        # A malformed own entry is skipped by the reader: the root alias counts.
        broken = json.loads(lock)
        broken["packages"]["web/node_modules/billing"] = "broken"
        pairs, _payload = self.names_sent({**files, "package-lock.json": json.dumps(broken)})
        self.assertFalse("billing" in {n for n, _v in pairs}, "alias sent past a broken entry")
        pairs, payload = self.names_sent(files)
        self.assertTrue(("lodash", "4.17.21") in pairs, "own public package hidden")
        self.assertEqual(set(self.private_rows(payload)), {"billing"}, "private rows")

    def test_PRIVATE_REGISTRY_AC01_yarn_alias_not_sent(self) -> None:
        yarn = (
            "# yarn lockfile v1\n\n\n"
            '"billing@npm:@acme/billing@^1.0.0":\n'
            '  version "1.0.0"\n'
            f'  resolved "{BILLING_URL}#bbbb"\n'
        )
        pairs, _payload = self.names_sent(
            {"web/package.json": ALIAS_PACKAGE, "web/yarn.lock": yarn}
        )
        self.assertFalse({"billing", "@acme/billing"} & {n for n, _v in pairs}, "alias sent")

    def test_PRIVATE_REGISTRY_AC01_each_version_judged_alone(self) -> None:
        pairs, payload = self.names_sent(
            {"web/package.json": MIXED_PACKAGE, "web/package-lock.json": MIXED_LOCK}
        )
        self.assertTrue({("lodash", "4.17.20"), ("ms", "2.1.3")} <= pairs, "public not sent")
        self.assertFalse(("ms", "2.0.0") in pairs, "private version sent")
        self.assertFalse("@acme/inner" in {n for n, _v in pairs}, "private transitive sent")
        self.assertEqual(self.private_rows(payload), {}, "transitive private got a row")

    def test_PRIVATE_REGISTRY_AC01_backslash_url_is_private(self) -> None:
        url = f"https://{PRIVATE_HOST}\\@registry.npmjs.org/@acme/billing/-/billing-1.0.0.tgz"
        files = {"web/package.json": NPM_PACKAGE, "web/package-lock.json": npm_lock_v3(url)}
        pairs, _payload = self.names_sent(files)
        self.assertFalse("@acme/billing" in {n for n, _v in pairs}, "backslash URL sent")

    def test_PRIVATE_REGISTRY_AC01_deep_v1_tree(self) -> None:
        from specone.stack import locks

        deps: dict[str, Any] = {"deep": {"version": "1.0.0", "resolved": BILLING_URL}}
        top = deps
        for depth in range(5000):
            deps = {f"p{depth}": {"version": "1.0.0", "dependencies": deps}}
        found: set[tuple[str, str]] = set()
        locks._npm_v1_private(deps, locks.PUBLIC_HOSTS, found)
        self.assertEqual(found, {("deep", "1.0.0")}, "deep private entry missed")
        self.assertTrue(top, "fixture")

    def test_PRIVATE_REGISTRY_AC02_pipfile_first_source_and_unknown_index(self) -> None:
        pairs, payload = self.names_sent(
            {"api/Pipfile": PIPFILE_FALLBACK, "api/Pipfile.lock": PIPFILE_FALLBACK_LOCK}
        )
        names = {name for name, _v in pairs}
        self.assertTrue("requests" in names, "public package not sent")
        self.assertFalse({"acme-billing", "acme-x"} & names, "private package sent")
        self.assertEqual(set(self.private_rows(payload)), {"acme-billing", "acme-x"}, "rows")

    def test_PRIVATE_REGISTRY_AC03_empty_list_and_no_table(self) -> None:
        for config in ("[audit]\npublic_registries = []\n", 'audit = ["npm.acme.example"]\n'):
            with self.subTest(config=config):
                files = {**NPM_CASES["package-lock v3"], ".specone/config.toml": config}
                pairs, _payload = self.names_sent(files)
                self.assertFalse("@acme/billing" in {n for n, _v in pairs}, "private sent")


class GoReviewFixesTest(GoAC04Test):
    """Review fixes for GOPRIVATE (F3, F12)."""

    def test_PRIVATE_REGISTRY_AC04_trailing_slash_ignored(self) -> None:
        code, _payload, fake, _all = self.run_audit("github.com/acme/")
        self.assertEqual(code, 0, "audit failed")
        names = {name for _eco, name, _v in sent(fake)}
        self.assertFalse("github.com/acme/billing" in names, "GOPRIVATE module sent")

    def test_PRIVATE_REGISTRY_AC04_path_match_rules(self) -> None:
        for pattern, refused in (("github.com/[-a]cme", True), ("github.com/[a-]", True)):
            with self.subTest(pattern=pattern):
                code, _payload, _fake, _all = self.run_audit(pattern)
                self.assertEqual(code, 1 if refused else 0, "path.Match rules not followed")
        code, _payload, fake, _all = self.run_audit("github.com/[z-a]x,github.com/[^x]cme")
        self.assertEqual(code, 0, "valid pattern refused")
        names = {name for _eco, name, _v in sent(fake)}
        self.assertFalse("github.com/acme/billing" in names, "negated class did not match")
