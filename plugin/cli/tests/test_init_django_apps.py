"""Tests for CLI-INIT-AC08: a package folder inside a Python app is part of it.

A Django app folder (`orders/` with `__init__.py`, `migrations/` and
`tests/test_*.py`) under a folder with a Python manifest must not become an
app of its own. `specone.stack.apps` is loaded inside the tests, so a missing
module fails the tests instead of the whole file.
"""

from __future__ import annotations

import importlib
import json
import tempfile
import unittest
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from tests.support import run_cli

DJANGO_APPS = ("orders", "billing", "accounts")


def django_files(prefix: str = "") -> dict[str, str]:
    """Builds a Django project's files: three app folders plus `core/`.

    Args:
        prefix: A folder to put the project in (`""` for the root).

    Returns:
        POSIX paths relative to the project root mapped to their content.
    """
    files: dict[str, str] = {
        f"{prefix}manage.py": "import django\n",
        f"{prefix}core/__init__.py": "",
        f"{prefix}core/settings.py": "INSTALLED_APPS = []\n",
        f"{prefix}core/urls.py": "",
        f"{prefix}core/wsgi.py": "",
    }
    for app in DJANGO_APPS:
        files[f"{prefix}{app}/__init__.py"] = ""
        files[f"{prefix}{app}/models.py"] = ""
        files[f"{prefix}{app}/migrations/__init__.py"] = ""
        files[f"{prefix}{app}/tests/__init__.py"] = ""
        files[f"{prefix}{app}/tests/test_models.py"] = "def test_x():\n    pass\n"
    return files


def stdlib_package_files(folder: str) -> dict[str, str]:
    """Builds a stdlib package folder with `tests/test_*.py` (AC01 shape).

    Args:
        folder: The folder, root-relative POSIX.

    Returns:
        POSIX paths mapped to their content.
    """
    return {
        f"{folder}/pkg/__init__.py": "",
        f"{folder}/pkg/core.py": "",
        f"{folder}/tests/__init__.py": "",
        f"{folder}/tests/test_core.py": "import unittest\n",
    }


@contextmanager
def project(files: Mapping[str, str]) -> Iterator[Path]:
    """Writes files into a new temporary project folder named `proj`.

    Args:
        files: POSIX paths relative to the project mapped to their content.

    Yields:
        The resolved project root.
    """
    with tempfile.TemporaryDirectory() as name:
        root = Path(name).resolve() / "proj"
        root.mkdir()
        for rel, content in files.items():
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        yield root


class DjangoAppsTests(unittest.TestCase):
    """CLI-INIT-AC08: folders inside a Python app are part of it."""

    def find_apps(self, root: Path) -> dict[str, str]:
        """Runs `find_apps` on a project and maps app paths to names."""
        try:
            apps: Any = importlib.import_module("specone.stack.apps")
            files_mod: Any = importlib.import_module("specone.stack.files")
        except ImportError:
            self.fail("specone.stack.apps or specone.stack.files missing")
        found = apps.find_apps(root, files_mod.list_files(root))
        return {ref.path: ref.name for ref in found}

    def cli_apps(self, root: Path, *argv: str) -> dict[str, str]:
        """Runs a CLI command with `--json` and maps app paths to names."""
        code, out, _err = run_cli(["--root", str(root), *argv, "--json"])
        self.assertEqual(code, 0, f"{' '.join(argv)} failed: {out}")
        payload: dict[str, Any] = json.loads(out)
        return {app["path"]: app["name"] for app in payload["apps"]}

    def assert_apps_everywhere(self, root: Path, expected: dict[str, str]) -> None:
        """Checks find_apps, `init --dry-run` and `stack detect` give the same apps."""
        self.assertEqual(self.find_apps(root), expected, "find_apps")
        self.assertEqual(self.cli_apps(root, "init", "--dry-run"), expected, "init --dry-run")
        self.assertEqual(self.cli_apps(root, "stack", "detect"), expected, "stack detect")
        self.assertFalse((root / ".specone").exists(), "dry run wrote files")

    def test_CLI_INIT_AC08_django_under_root_requirements_is_one_app(self) -> None:
        # CLI-INIT-AC08: orders/, billing/, accounts/ and core/ belong to the root app.
        files = {"requirements.txt": "Django==5.0\n", **django_files()}
        with project(files) as root:
            self.assert_apps_everywhere(root, {".": "proj"})

    def test_CLI_INIT_AC08_django_under_root_pyproject_is_one_app(self) -> None:
        # CLI-INIT-AC08: a pyproject.toml root holds the Django app folders too.
        files = {
            "pyproject.toml": '[project]\nname = "shop"\nversion = "0.1.0"\n',
            **django_files(),
        }
        with project(files) as root:
            self.assert_apps_everywhere(root, {".": "proj"})

    def test_CLI_INIT_AC08_django_in_backend_folder_is_one_app(self) -> None:
        # CLI-INIT-AC08: backend/requirements.txt holds backend/orders/ etc.
        files = {"backend/requirements.txt": "Django==5.0\n", **django_files("backend/")}
        with project(files) as root:
            self.assert_apps_everywhere(root, {"backend": "backend"})

    def test_CLI_INIT_AC08_nested_folder_with_own_manifest_stays_an_app(self) -> None:
        # CLI-INIT-AC08 only drops folders with no manifest; tools/x has its own.
        files = {
            "requirements.txt": "Django==5.0\n",
            **django_files(),
            "tools/x/pyproject.toml": '[project]\nname = "x"\nversion = "0.1.0"\n',
            **stdlib_package_files("tools/x"),
        }
        with project(files) as root:
            self.assert_apps_everywhere(root, {".": "proj", "tools/x": "x"})

    def test_CLI_INIT_AC08_stdlib_package_without_python_holder_stays_an_app(self) -> None:
        # CLI-INIT-AC08 / AC01: with no Python manifest above, the folder is an app.
        node_root = {"package.json": '{"name": "web"}\n', **stdlib_package_files("lib")}
        with project(node_root) as root:
            # CLI-INIT-AC01: the root takes the folder name.
            self.assert_apps_everywhere(root, {".": "proj", "lib": "lib"})
        with project(stdlib_package_files("lib")) as root:
            self.assert_apps_everywhere(root, {"lib": "lib"})


if __name__ == "__main__":
    unittest.main()
