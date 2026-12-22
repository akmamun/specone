"""CLI-INIT-AC01 (amended 2026-12-22): the root app takes the project folder's name."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"


def make(files: dict[str, str]) -> Path:
    """Writes a project in a folder named `shop` under a temp dir."""
    tmp = Path(tempfile.mkdtemp())
    root = tmp / "shop"
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    return root


def init_apps(root: Path) -> list[dict[str, str]]:
    """Runs `specone init --dry-run --json` and returns its apps."""
    done = subprocess.run(
        [sys.executable, "-m", "specone", "init", "--dry-run", "--json", "--root", str(root)],
        capture_output=True,
        text=True,
        check=False,
        env={"PYTHONPATH": str(SRC), "SPECONE_NO_UPDATE_CHECK": "1", "PATH": "/usr/bin:/bin"},
    )
    payload = json.loads(done.stdout)
    return [{"name": a["name"], "path": a["path"]} for a in payload["apps"]]


class RootNameAC01Test(unittest.TestCase):
    def test_CLI_INIT_AC01_root_package_name_does_not_name_the_root_app(self) -> None:
        root = make({"package.json": '{"name": "my-app", "version": "0.1.0"}\n'})
        self.assertEqual(init_apps(root), [{"name": "shop", "path": "."}])

    def test_CLI_INIT_AC01_subfolder_package_name_still_names_its_app(self) -> None:
        root = make(
            {
                "package.json": '{"name": "my-app"}\n',
                "web/package.json": '{"name": "@acme/storefront"}\n',
            }
        )
        self.assertEqual(
            init_apps(root),
            [{"name": "shop", "path": "."}, {"name": "storefront", "path": "web"}],
        )


if __name__ == "__main__":
    unittest.main()
