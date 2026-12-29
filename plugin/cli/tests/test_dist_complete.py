"""Tests for DIST-COMPLETE: the license in both install units, and dist README links.

Spec: DIST-COMPLETE-AC01 (`plugin/LICENSE` and `plugin/cli/LICENSE`, the wheel's
`license-files`, both on `dist`) and DIST-COMPLETE-AC02 (README links to files
that do not ship become GitHub links on `dist`). Every git test runs in a
temporary repository; the specone repository itself is never touched.
"""

from __future__ import annotations

import posixpath
import re
import tomllib
import unittest

from tests.git_support import REPO, commit_all, git
from tests.test_dist import DistTestCase, dist_module, ls_tree
from tests.test_dist_size import build_dist

BLOB = "https://github.com/visieai/specone/blob/main/"
LINK_RE = re.compile(r"\[([^\]\n]+)\]\(([^)\s]+)\)")


def leaves_cli_folder(link: str) -> bool:
    """Tells whether a relative link, resolved from plugin/cli/, leaves that folder."""
    if re.match(r"^[a-z][a-z0-9+.-]*:|#", link):
        return False
    file = posixpath.normpath(posixpath.join("plugin/cli", link.partition("#")[0]))
    return not file.startswith("plugin/cli/") and file != "plugin/cli"


class LicenseTest(DistTestCase):
    """DIST-COMPLETE-AC01: both install units carry the MIT license."""

    def test_DIST_COMPLETE_AC01_license_copies_match_root(self) -> None:
        # DIST-COMPLETE-AC01: plugin/LICENSE and plugin/cli/LICENSE are
        # byte-identical to the root LICENSE.
        root = (REPO / "LICENSE").read_bytes()
        self.assertIn(b"MIT License", root)
        for rel in ("plugin/LICENSE", "plugin/cli/LICENSE"):
            path = REPO / rel
            self.assertTrue(path.is_file(), f"{rel} is missing")
            self.assertEqual(path.read_bytes(), root, f"{rel} differs from LICENSE")

    def test_DIST_COMPLETE_AC01_wheel_lists_license_file(self) -> None:
        # DIST-COMPLETE-AC01: pyproject.toml lists LICENSE in [project] license-files.
        data = tomllib.loads((REPO / "plugin" / "cli" / "pyproject.toml").read_text("utf-8"))
        self.assertIn("LICENSE", data["project"].get("license-files", []))

    def test_DIST_COMPLETE_AC01_dist_ships_both_licenses(self) -> None:
        # DIST-COMPLETE-AC01: make dist ships both files on the dist branch.
        repo = self.specone_repo(commit=True)
        build_dist(repo)
        files = ls_tree(repo, "dist")
        root = git(repo, "show", "dist:LICENSE")
        for rel in ("plugin/LICENSE", "plugin/cli/LICENSE"):
            self.assertIn(rel, files)
            self.assertEqual(git(repo, "show", f"dist:{rel}"), root)


class ReadmeLinkTest(DistTestCase):
    """DIST-COMPLETE-AC02: links to files that do not ship become GitHub links."""

    def test_DIST_COMPLETE_AC02_root_readme_links_become_github_links(self) -> None:
        # DIST-COMPLETE-AC02: a link to a non-shipped repo file becomes a GitHub
        # link with its anchor; shipped, anchor-only and scheme links stay; a
        # path outside the repo keeps the label; dist:skip blocks are removed.
        repo = self.specone_repo(commit=False)
        (repo / "README.md").write_text(
            "# specone\n\nSee [use cases](docs/USE_CASES.md#x), [guide](docs/a.md), "
            "[license](LICENSE), [web](https://example.com), [top](#install) "
            "and [up](../outside.md).\n"
            "<!-- dist:skip -->\nMaintainers run make dist.\n<!-- /dist:skip -->\nEnd.\n",
            encoding="utf-8",
        )
        commit_all(repo, "main")
        build_dist(repo)
        readme = git(repo, "show", "dist:README.md")
        self.assertIn(f"[use cases]({BLOB}docs/USE_CASES.md#x)", readme)
        self.assertIn(f"[guide]({BLOB}docs/a.md)", readme)
        self.assertIn("[license](LICENSE)", readme)
        self.assertIn("[web](https://example.com)", readme)
        self.assertIn("[top](#install)", readme)
        self.assertIn("and up.", readme)
        self.assertNotIn("Maintainers", readme)
        self.assertNotIn("dist:skip", readme)

    def test_DIST_COMPLETE_AC02_cli_readme_links_resolve_from_its_folder(self) -> None:
        # DIST-COMPLETE-AC02: plugin/cli/README.md links resolve from plugin/cli/:
        # a non-shipped file becomes a GitHub link, a shipped one stays relative.
        repo = self.specone_repo(commit=False)
        (repo / "plugin" / "cli" / "README.md").write_text(
            "# CLI\n\n[contract](../../docs/a.md#pin) and [skills](../skills/spec/SKILL.md).\n",
            encoding="utf-8",
        )
        commit_all(repo, "main")
        build_dist(repo)
        readme = git(repo, "show", "dist:plugin/cli/README.md")
        self.assertIn(f"[contract]({BLOB}docs/a.md#pin)", readme)
        self.assertIn("[skills](../skills/spec/SKILL.md)", readme)

    def test_DIST_COMPLETE_AC02_unchanged_readme_is_not_rewritten(self) -> None:
        # DIST-COMPLETE-AC02: a README that does not change keeps its blob.
        dist = dist_module()
        text = b"[a](b.md) [c](#d) [e](https://x.org)\n"
        self.assertEqual(dist.dist_markdown("README.md", text, {"b.md"}), text)
        repo = self.specone_repo(commit=True)
        build_dist(repo)
        self.assertEqual(
            git(repo, "rev-parse", "dist:plugin/cli/README.md"),
            git(repo, "rev-parse", "HEAD:plugin/cli/README.md"),
        )

    def test_DIST_COMPLETE_AC02_readme_images_do_not_need_a_file_that_does_not_ship(self) -> None:
        # DIST-COMPLETE-AC02: `make dist` rewrites Markdown links, not HTML `src`,
        # so an image of the root README is an absolute URL.
        text = (REPO / "README.md").read_text("utf-8")
        images = re.findall(r'<img\b[^>]*\bsrc="([^"]*)"', text)
        self.assertTrue(images)
        self.assertEqual([src for src in images if not src.startswith("https://")], [])

    def test_DIST_COMPLETE_AC02_cli_readme_has_no_relative_link_outside_its_folder(self) -> None:
        # DIST-COMPLETE-AC02: the package README in the repository (built by uv
        # and pipx from the source tag) links no file outside plugin/cli/ by a
        # relative path.
        text = (REPO / "plugin" / "cli" / "README.md").read_text("utf-8")
        outside = [link for _, link in LINK_RE.findall(text) if leaves_cli_folder(link)]
        self.assertEqual(outside, [])
        self.assertTrue(leaves_cli_folder("sub/../../x.md"))
        self.assertTrue(leaves_cli_folder("./../x.md#a"))
        self.assertFalse(leaves_cli_folder("src/specone/cli.py"))
        self.assertIn(f"]({BLOB}docs/contract.md#which-version-to-install)", text)


if __name__ == "__main__":
    unittest.main()
