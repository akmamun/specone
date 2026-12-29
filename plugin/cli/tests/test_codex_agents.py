"""Native Codex roles, routing and linked checkout setup (CODEX-AGENTS)."""

from __future__ import annotations

import shutil
import tomllib
from pathlib import Path
from unittest import mock

from tests.git_support import git, git_env, run
from tests.support import run_cli
from tests.test_init import (
    CLI_DIR,
    CONFIG,
    LAUNCHER,
    TEMPLATES,
    InitTestCase,
    temp_dir,
    write_files,
)

ROLES = (
    "architect",
    "implementer",
    "knowledge-curator",
    "reviewer-security",
    "reviewer-spec-compliance",
    "spec-reviewer",
    "test-writer",
)
AGENTS = ".codex/agents"
CODEX = ("--tools", "codex")


def flat(text: str) -> str:
    return " ".join(text.replace("`", "").split())


class CodexAgents(InitTestCase):
    def test_CODEX_AGENTS_AC01_symlinked_codex_folder_gets_nothing(self) -> None:
        # CODEX-AGENTS-AC01 (amended): no role and no guard hook through a link or a
        # file, and a warning that names it.
        for case in ("codex link", "codex file", "agents link"):
            with self.subTest(case=case), temp_dir() as root, temp_dir() as elsewhere:
                if case == "codex link":
                    (root / ".codex").symlink_to(elsewhere, target_is_directory=True)
                elif case == "codex file":
                    (root / ".codex").write_text("x", "utf-8")
                else:
                    (root / ".codex").mkdir()
                    (root / AGENTS).symlink_to(elsewhere, target_is_directory=True)
                result = self.init_ok(root, *CODEX)
                self.assertEqual(list(elsewhere.iterdir()), [])
                codes = {w["code"] for w in result["warnings"]}
                self.assertIn("codex_agent_not_added", codes)
                if case != "agents link":
                    self.assertIn("guard_hook_not_added", codes)
                    hooks = [h for h in result["guard_hooks"] if h["tool"] == "codex"]
                    self.assertEqual([h["action"] for h in hooks], ["not_added"])

    def test_CODEX_AGENTS_AC01_git_add_names_written_roles(self) -> None:
        # CODEX-AGENTS-AC01 (amended): the printed `git add` names each role file.
        with temp_dir() as root:
            git(root, "init", "-q")
            (root / "app.py").touch()
            code, out, err = run_cli(["--root", str(root), "init", "--tools", "codex"])
            self.assertEqual(code, 0, err)
            add = next(ln for ln in out.splitlines() if "git add" in ln)
            for role in ROLES:
                self.assertIn(f"{AGENTS}/specone-{role}.toml", add)

    def test_CODEX_AGENTS_AC01_preview_install_repeat(self) -> None:
        with temp_dir() as root:
            (root / "app.py").touch()
            for args, action in [(("--dry-run",), "create"), ((), "create"), ((), "unchanged")]:
                result = self.init_ok(root, *CODEX, *args)
                if args:
                    self.assertEqual(list(root.iterdir()), [root / "app.py"])
                self.assertCountEqual(
                    result.get("codex_agents", []),
                    [
                        dict(name=f"specone-{r}", path=f"{AGENTS}/specone-{r}.toml", action=action)
                        for r in ROLES
                    ],
                )
            code, text, _ = run_cli(["--root", str(root), "init", *CODEX])
            self.assertEqual(code, 0, text)
            for role in ROLES:
                path = f"{AGENTS}/specone-{role}.toml"
                self.assertIn(path, text)
                agent = tomllib.loads((root / path).read_text(encoding="utf-8"))
                self.assertEqual(agent["name"], f"specone-{role}")
                self.assertTrue(agent["description"].strip())
                ref = next((TEMPLATES / "skills").glob(f"*/references/{role}.md"))
                body = ref.read_text(encoding="utf-8").split("---", 2)[2]
                self.assertIn(flat(body), flat(agent["developer_instructions"]))

    def test_CODEX_AGENTS_AC01_preserve_edits_and_avoid_duplicate_names(self) -> None:
        with temp_dir() as root:
            edited = f"{AGENTS}/specone-architect.toml"
            other = f"{AGENTS}/custom.toml"
            files = {edited: 'name = "local"\n', other: 'name = "specone-implementer"\n'}
            write_files(root, files)
            self.assertFalse(self.init_ok(root, "--tools", "cursor").get("codex_agents"))
            self.assertEqual(len(list((root / AGENTS).iterdir())), 2)
            result = self.init_ok(root, *CODEX)
            skipped = {
                r["name"] for r in result.get("codex_agents", []) if r["action"] == "not_added"
            }
            self.assertEqual(skipped, {"specone-architect", "specone-implementer"})
            self.assertIn(edited, str(result["warnings"]))
            self.assertFalse((root / AGENTS / "specone-implementer.toml").exists())
            for path, content in files.items():
                self.assertEqual((root / path).read_text(encoding="utf-8"), content)

    def test_CODEX_AGENTS_AC01_roles_in_place_line_names_only_matching_files(self) -> None:
        # CODEX-AGENTS-AC01: the text report lists only roles whose file holds the
        # expected text; a changed file stays a warning, never "in place".
        with temp_dir() as root:
            (root / "app.py").touch()
            self.init_ok(root, *CODEX)
            edited = root / AGENTS / "specone-architect.toml"
            edited.write_text('name = "specone-architect"\n', encoding="utf-8")
            code, text, _ = run_cli(["--root", str(root), "init", *CODEX])
            self.assertEqual(code, 0, text)
            line = next(x for x in text.splitlines() if x.startswith("Codex roles in place: "))
            self.assertNotIn("specone-architect", line)
            self.assertIn(f"{AGENTS}/specone-implementer.toml", line)
            self.assertIn(f"{AGENTS}/specone-architect.toml left alone", text)
            self.assertEqual(edited.read_text(encoding="utf-8"), 'name = "specone-architect"\n')

    def test_CODEX_AGENTS_AC01_missing_role_reference_skips_that_role(self) -> None:
        # CODEX-AGENTS-AC01: a role whose bundled reference is missing is not
        # added (a warning), and init still writes the other roles.
        with temp_dir() as tmp:
            skills = tmp / "skills"
            shutil.copytree(TEMPLATES / "skills", skills)
            (skills / "specone-plan" / "references" / "architect.md").unlink()
            root = write_files(tmp / "proj", {"app.py": ""})
            with mock.patch("specone.tools.portable_skills_dir", return_value=Path(skills)):
                result = self.init_ok(root, *CODEX)
            rows = {r["name"]: r["action"] for r in result["codex_agents"]}
            self.assertEqual(rows.pop("specone-architect"), "not_added")
            self.assertEqual(set(rows.values()), {"create"})
            self.assertFalse((root / AGENTS / "specone-architect.toml").exists())
            self.assertTrue((root / AGENTS / "specone-implementer.toml").is_file())
            codes = [w["code"] for w in result["warnings"] if AGENTS in str(w["files"])]
            self.assertEqual(codes, ["codex_agent_not_added"])

    def test_CODEX_AGENTS_AC02_installed_dispatch(self) -> None:
        with temp_dir() as root:
            self.init_ok(root, *CODEX)
            docs = [root / "AGENTS.md", *root.glob(".agents/skills/*/SKILL.md")]
            guidance = flat(" ".join(p.read_text(encoding="utf-8") for p in docs)).lower()
            for role in ROLES:
                self.assertTrue(f"specone-{role}" in guidance, f"Missing native routing for {role}")
            # CODEX-AGENTS-AC02: including the stop on stale approval.
            terms = ("authoriz", "inline", "parent", "read-only", "owner", "next <id> --json")
            for term in (*terms, "stop on stale approval"):
                self.assertTrue(term in guidance, f"Missing dispatch guidance for {term}")
            # CODEX-AGENTS-AC02: without a role, Codex's review falls back to each
            # lens's inline checklist, one lens after the other.
            review = (root / ".agents/skills/specone-review/SKILL.md").read_text(encoding="utf-8")
            codex = next(p for p in flat(review).split("- ") if p.startswith("Codex: for each"))
            for lens in ("spec-compliance", "security"):
                self.assertIn(f"references/reviewer-{lens}.md", codex)
            self.assertIn("spec-compliance first", codex)

    def test_CODEX_AGENTS_AC03_linked_checkout(self) -> None:
        with temp_dir() as tmp:
            root = write_files(tmp / "main", {"app.py": "", "AGENTS.md": "Local instructions\n"})
            git(root, "init", "-q")
            self.init_ok(root, *CODEX)
            git(root, "add", "app.py", "AGENTS.md", CONFIG)
            git(root, "commit", "-qm", "fixture")
            linked = tmp / "new checkout"
            git(root, "worktree", "add", "-q", "--detach", str(linked))
            (linked / "app.py").write_text("# pending", encoding="utf-8")
            home = tmp / "codex home"
            env = git_env({"CODEX_HOME": str(home)})
            for index in range(2):
                code, out = run([str(CLI_DIR / "bin/specone"), "init", *CODEX], linked, env)
                self.assertEqual(code, 0, out)
                if index == 0:
                    self.assertIn("/hooks", out)
            code, out = run([LAUNCHER, "--version"], linked, env)
            self.assertEqual(code, 0, out)
            self.assertFalse(home.exists())
            self.assertEqual((linked / "app.py").read_text(encoding="utf-8"), "# pending")
            self.assertEqual((root / "app.py").read_bytes(), b"")
            self.assertEqual((root / "AGENTS.md").read_bytes(), (linked / "AGENTS.md").read_bytes())
            self.assertEqual((root / CONFIG).read_bytes(), (linked / CONFIG).read_bytes())
            skills = {p.parent.name for p in linked.glob(".agents/skills/*/SKILL.md")}
            self.assertEqual(len(skills), 11)
            self.assertEqual(skills, {p.parent.name for p in TEMPLATES.glob("skills/*/SKILL.md")})
            paths = list((linked / AGENTS).glob("*.toml"))
            self.assertEqual({p.stem for p in paths}, {f"specone-{r}" for r in ROLES})
            for path in paths:
                self.assertTrue(path.resolve().is_relative_to(linked))
