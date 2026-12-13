"""Tests for three small bugs from real use (spec: FIX-BATCH).

AC01: `specone findings add` refuses a lens specone does not know with exit 2
and the code `unknown_lens`, naming the wrong lens and the known ones
(`spec-compliance`, `security`, `task` and the review Action's lenses, per
the owner clarifications of 2026-12-13 in the spec History). Nothing is
recorded.

AC02: when `.claude/settings.json` enables `specone@specone`,
`specone init --tools claude` writes no skill copies, keeps the settings work,
does not record `claude` in `tools`, and warns `plugin_provides_skills`.

AC03: a `done` or `cancelled` spec whose design.md `reuse:` line no longer
exists gets the warning `plan_source_stale` from `specone validate`, not the
error `plan_source_missing`; specs still being planned or built keep the error.
"""

from __future__ import annotations

import ast
import json
import tomllib
from pathlib import Path
from typing import Any

from tests.flow_support import json_out, spec_rel, write_state
from tests.schema_check import check, load_schema
from tests.test_findings import SPEC, FindingsCase, finding
from tests.test_knowledge import AC1, AC2, KnowledgeCase
from tests.test_tools import ToolsTestCase, temp_dir, write_files

# FIX-BATCH-AC01: owner clarifications of 2026-12-13 (spec History).
REVIEW_ACTION_LENSES = (
    "ac-tested",
    "ac-implemented",
    "unrequested-change",
    "spec-drift",
    "correctness",
)
KNOWN_LENSES = ("spec-compliance", "security", "task", *REVIEW_ACTION_LENSES)
REVIEW_FINDINGS = Path(__file__).resolve().parents[3] / "review/src/specone_review/findings.py"


def review_lens_literal() -> tuple[str, ...]:
    """Returns the values of the review Action's `Lens` literal, read from its source."""
    tree = ast.parse(REVIEW_FINDINGS.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "Lens" for t in node.targets
        ):
            value = node.value
            if isinstance(value, ast.Subscript) and isinstance(value.slice, ast.Tuple):
                return tuple(ast.literal_eval(e) for e in value.slice.elts)
    raise AssertionError(f"no Lens literal in {REVIEW_FINDINGS}")


class UnknownLensAC01Test(FindingsCase):
    """FIX-BATCH-AC01: an unknown review lens is refused."""

    def add_task(self, lens: str, task: str, data: object) -> tuple[int, dict[str, Any]]:
        """Runs `specone findings add DEMO --lens <lens> --task <task>`."""
        self.inputs += 1
        path = self.root / f"input{self.inputs}.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        argv = ["findings", "add", SPEC, "--lens", lens, "--task", task, "--input", str(path)]
        return json_out([*argv, "--root", str(self.root)])

    def state_bytes(self) -> bytes | None:
        """Returns the DEMO state file bytes, or None when there is none."""
        found = sorted(self.root.rglob("state.json"))
        return found[0].read_bytes() if found else None

    def assert_unknown_lens(self, result: tuple[int, dict[str, Any]], wrong: str) -> None:
        """Asserts an `unknown_lens` refusal that names the wrong and known lenses."""
        code, payload = result
        self.assertEqual(code, 2, payload)
        self.assertEqual(payload.get("schema"), "specone.error/1", payload)
        self.assertEqual(check(payload, load_schema("error-1")), [], payload)
        message = payload["error"]
        self.assertTrue(message.startswith("unknown_lens"), message)
        self.assertIn(wrong, message.replace("unknown_lens", ""))
        for lens in KNOWN_LENSES:
            self.assertIn(lens, message, f"known lens {lens!r} not named in: {message}")

    def test_FIX_BATCH_AC01_spec_lens_refused_and_nothing_recorded(self) -> None:
        # FIX-BATCH-AC01: the real-use bug: `spec` instead of `spec-compliance`.
        before = self.state_bytes()
        item = finding(lens="spec", severity="minor", slug="ac-not-met", ac=None)
        self.assert_unknown_lens(self.add("spec", [item]), "spec")
        self.assertFalse(self.sarif.exists(), "review.sarif written for an unknown lens")
        self.assertEqual(self.state_bytes(), before, "state changed for an unknown lens")

    def test_FIX_BATCH_AC01_clean_run_with_unknown_lens_refused(self) -> None:
        # FIX-BATCH-AC01: a clean run (no findings) must not record a review either.
        before = self.state_bytes()
        self.assert_unknown_lens(self.add("style", []), "style")
        self.assertFalse(self.sarif.exists(), "review.sarif written for an unknown lens")
        self.assertEqual(self.state_bytes(), before, "state changed for an unknown lens")

    def test_FIX_BATCH_AC01_unknown_lens_leaves_stored_findings_unchanged(self) -> None:
        # FIX-BATCH-AC01: records nothing, so earlier findings stay byte for byte.
        code, payload = self.add("security", [finding()])
        self.assertEqual(code, 0, payload)
        before = self.sarif.read_bytes()
        self.assert_unknown_lens(self.add("perf", [finding(lens="perf")]), "perf")
        self.assertEqual(self.sarif.read_bytes(), before)

    def test_FIX_BATCH_AC01_unknown_lens_with_task_refused(self) -> None:
        # FIX-BATCH-AC01: a task review with a wrong lens is refused too.
        item = finding(lens="tasks", severity="minor")
        self.assert_unknown_lens(self.add_task("tasks", "1.1", [item]), "tasks")
        self.assertFalse(self.sarif.exists(), "review.sarif written for an unknown lens")

    def test_FIX_BATCH_AC01_non_kebab_unknown_lens_refused_with_code(self) -> None:
        # FIX-BATCH-AC01: a lens that is not lower-case kebab is still an unknown
        # lens: same `unknown_lens` code and known-lens list, nothing recorded.
        for wrong in ("Spec-Compliance", "SPEC"):
            with self.subTest(lens=wrong):
                before = self.state_bytes()
                item = finding(lens=wrong, severity="minor", slug="ac-not-met", ac=None)
                self.assert_unknown_lens(self.add(wrong, [item]), wrong)
                self.assertFalse(self.sarif.exists(), "review.sarif written for an unknown lens")
                self.assertEqual(self.state_bytes(), before, "state changed for an unknown lens")

    def test_FIX_BATCH_AC01_non_kebab_unknown_lens_with_task_refused(self) -> None:
        # FIX-BATCH-AC01: a task review with a non-kebab unknown lens gets `unknown_lens`.
        before = self.state_bytes()
        item = finding(lens="Task", severity="minor")
        self.assert_unknown_lens(self.add_task("Task", "1.1", [item]), "Task")
        self.assertFalse(self.sarif.exists(), "review.sarif written for an unknown lens")
        self.assertEqual(self.state_bytes(), before, "state changed for an unknown lens")

    def test_FIX_BATCH_AC01_known_end_review_lenses_accepted(self) -> None:
        # FIX-BATCH-AC01: `spec-compliance` and `security` are known lenses.
        for lens in ("spec-compliance", "security"):
            code, payload = self.add(lens, [])
            self.assertEqual(code, 0, f"{lens}: {payload}")

    def test_FIX_BATCH_AC01_task_lens_accepted(self) -> None:
        # FIX-BATCH-AC01 (owner clarification 2026-12-13): `task` is a known lens.
        item = finding(lens="task", severity="minor")
        code, payload = self.add_task("task", "1.1", [item])
        self.assertEqual(code, 0, payload)

    def test_FIX_BATCH_AC01_review_action_lenses_accepted(self) -> None:
        # FIX-BATCH-AC01 (owner clarification 2026-12-13): the review Action's lenses are known.
        for lens in REVIEW_ACTION_LENSES:
            item = finding(lens=lens, severity="minor", slug=f"{lens}-check")
            code, payload = self.add(lens, [item])
            self.assertEqual(code, 0, f"{lens}: {payload}")

    def test_FIX_BATCH_AC01_known_lenses_cover_review_action_literal(self) -> None:
        # FIX-BATCH-AC01: the CLI's KNOWN_LENSES holds every value of the review
        # Action's `Lens` literal (review/src/specone_review/findings.py:9).
        from specone import findings

        cli_known = getattr(findings, "KNOWN_LENSES", None)
        if cli_known is None:
            self.fail("specone.findings.KNOWN_LENSES missing")
        self.assertIsInstance(cli_known, tuple)
        action = review_lens_literal()
        self.assertEqual(set(action), set(REVIEW_ACTION_LENSES), "review Action Lens changed")
        missing = [lens for lens in action if lens not in cli_known]
        self.assertEqual(missing, [], "review Action lenses missing from KNOWN_LENSES")
        missing = [lens for lens in KNOWN_LENSES if lens not in cli_known]
        self.assertEqual(missing, [], "known lenses missing from KNOWN_LENSES")


# FIX-BATCH-AC02: no copied skills next to the plugin.
PLUGIN_SETTINGS = {"enabledPlugins": {"specone@specone": True}}
CLAUDE_SKILLS = ".claude/skills"
SETTINGS_PATH = ".claude/settings.json"


class PluginProvidesSkillsAC02Test(ToolsTestCase):
    """FIX-BATCH-AC02: `init --tools claude` writes no skill copies when the plugin is on."""

    def project(self, tmp: Path, settings: object = PLUGIN_SETTINGS) -> Path:
        """Builds a project whose `.claude/settings.json` holds `settings`."""
        return write_files(
            tmp / "proj",
            {"app.py": "print(1)\n", SETTINGS_PATH: json.dumps(settings, indent=2) + "\n"},
        )

    def recorded(self, root: Path) -> list[str]:
        """Returns the `tools` list of the project's config (empty when absent)."""
        config = tomllib.loads((root / ".specone" / "config.toml").read_text(encoding="utf-8"))
        value = config.get("tools", [])
        return list(value) if isinstance(value, list) else []

    def assert_no_claude_skills(self, root: Path, payload: dict[str, Any]) -> None:
        """Asserts nothing was placed in `.claude/skills` and no claude tool item exists."""
        skills = root / CLAUDE_SKILLS
        placed = sorted(p.name for p in skills.iterdir()) if skills.is_dir() else []
        self.assertEqual(placed, [], "skill copies written next to the plugin")
        claude_items = [i for i in payload["tools"] if i.get("tool") == "claude"]
        self.assertEqual(claude_items, [], "claude tool items reported next to the plugin")

    def assert_plugin_warning(self, payload: dict[str, Any]) -> None:
        """Asserts the JSON warnings hold `plugin_provides_skills`."""
        codes = [w.get("code") for w in payload["warnings"]]
        self.assertIn("plugin_provides_skills", codes, payload["warnings"])

    def test_FIX_BATCH_AC02_plugin_enabled_writes_no_claude_skills(self) -> None:
        # FIX-BATCH-AC02: no skill copies in .claude/skills; report says the plugin
        # provides the skills.
        with temp_dir() as tmp:
            root = self.project(tmp)
            payload = self.init_ok(root, "--tools", "claude")
            self.assert_no_claude_skills(root, payload)
            self.assert_plugin_warning(payload)

    def test_FIX_BATCH_AC02_plugin_enabled_does_not_record_claude(self) -> None:
        # FIX-BATCH-AC02: `claude` is not added to the config's `tools`.
        with temp_dir() as tmp:
            root = self.project(tmp)
            self.init_ok(root, "--tools", "claude")
            self.assertNotIn("claude", self.recorded(root))

    def test_FIX_BATCH_AC02_plugin_enabled_keeps_settings_work(self) -> None:
        # FIX-BATCH-AC02: deny rules and prompt suggestions are still written, and the
        # plugin entry stays.
        from specone.init import claude_deny_rules

        with temp_dir() as tmp:
            root = self.project(tmp)
            self.init_ok(root, "--tools", "claude")
            data = json.loads((root / SETTINGS_PATH).read_text(encoding="utf-8"))
            deny = data.get("permissions", {}).get("deny", [])
            for rule in claude_deny_rules():
                self.assertIn(rule, deny)
            self.assertIs(data.get("promptSuggestionEnabled"), True, data)
            self.assertEqual(data.get("enabledPlugins"), PLUGIN_SETTINGS["enabledPlugins"])

    def test_FIX_BATCH_AC02_text_report_says_plugin_provides_skills(self) -> None:
        # FIX-BATCH-AC02: the text report names the warning.
        with temp_dir() as tmp:
            root = self.project(tmp)
            text = self.init_text(root, "--tools", "claude")
            self.assertIn("plugin_provides_skills", text)
            self.assertFalse(
                (root / CLAUDE_SKILLS).is_dir() and any((root / CLAUDE_SKILLS).iterdir())
            )

    def test_FIX_BATCH_AC02_dry_run_plans_no_claude_skills(self) -> None:
        # FIX-BATCH-AC02: a dry run plans no claude items and still warns.
        with temp_dir() as tmp:
            root = self.project(tmp)
            payload = self.init_ok(root, "--tools", "claude", "--dry-run")
            self.assert_no_claude_skills(root, payload)
            self.assert_plugin_warning(payload)

    def test_FIX_BATCH_AC02_other_tools_still_placed(self) -> None:
        # FIX-BATCH-AC02: only claude is skipped; codex still gets its skills and is
        # recorded.
        with temp_dir() as tmp:
            root = self.project(tmp)
            payload = self.init_ok(root, "--tools", "claude,codex")
            self.assert_no_claude_skills(root, payload)
            self.assert_plugin_warning(payload)
            self.assertTrue((root / ".agents" / "skills" / "specone-spec" / "SKILL.md").is_file())
            recorded = self.recorded(root)
            self.assertIn("codex", recorded)
            self.assertNotIn("claude", recorded)

    def test_FIX_BATCH_AC02_plugin_disabled_still_copies(self) -> None:
        # FIX-BATCH-AC02 (guard): only an enabled plugin counts; `false` keeps the copies.
        with temp_dir() as tmp:
            root = self.project(tmp, {"enabledPlugins": {"specone@specone": False}})
            payload = self.init_ok(root, "--tools", "claude")
            self.assertTrue((root / CLAUDE_SKILLS / "specone-spec" / "SKILL.md").is_file())
            codes = [w.get("code") for w in payload["warnings"]]
            self.assertNotIn("plugin_provides_skills", codes)
            self.assertIn("claude", self.recorded(root))

    def test_FIX_BATCH_AC02_bare_rerun_with_recorded_claude_writes_no_skills(self) -> None:
        # FIX-BATCH-AC02 (review finding F4): `claude` already recorded in `tools` and
        # the plugin enabled; a bare `init` re-run (no --tools) writes no skill copies,
        # warns, keeps the recorded `claude` (design.md: removing it is out of scope)
        # and still does the settings work.
        from specone.init import claude_deny_rules

        with temp_dir() as tmp:
            root = self.project(tmp)
            self.init_ok(root, "--tools", "codex")
            config = root / ".specone" / "config.toml"
            text = config.read_text(encoding="utf-8")
            self.assertIn('tools = ["codex"]', text)
            config.write_text(
                text.replace('tools = ["codex"]', 'tools = ["claude", "codex"]'), encoding="utf-8"
            )
            self.assertEqual(self.recorded(root), ["claude", "codex"])
            (root / SETTINGS_PATH).write_text(json.dumps(PLUGIN_SETTINGS) + "\n", encoding="utf-8")
            payload = self.init_ok(root)
            self.assert_no_claude_skills(root, payload)
            self.assert_plugin_warning(payload)
            self.assertEqual(self.recorded(root), ["claude", "codex"])
            data = json.loads((root / SETTINGS_PATH).read_text(encoding="utf-8"))
            deny = data.get("permissions", {}).get("deny", [])
            for rule in claude_deny_rules():
                self.assertIn(rule, deny)
            self.assertIs(data.get("promptSuggestionEnabled"), True, data)
            self.assertEqual(data.get("enabledPlugins"), PLUGIN_SETTINGS["enabledPlugins"])

    def test_FIX_BATCH_AC02_tools_claude_alone_skips_other_recorded_tools(self) -> None:
        # FIX-BATCH-AC02 (amended 2026-12-13): with `--tools claude` alone and the
        # plugin enabled, no skills of other recorded tools (codex) are placed or
        # re-checked; claude is not recorded and the warning still shows.
        with temp_dir() as tmp:
            root = self.project(tmp)
            self.init_ok(root, "--tools", "codex")
            self.assertEqual(self.recorded(root), ["codex"])
            deleted = root / ".agents" / "skills" / "specone-spec" / "SKILL.md"
            self.assertTrue(deleted.is_file())
            deleted.unlink()
            payload = self.init_ok(root, "--tools", "claude")
            self.assertFalse(deleted.exists(), "codex skill re-placed by --tools claude")
            codex_items = [i for i in payload["tools"] if i.get("tool") == "codex"]
            self.assertEqual(codex_items, [], "codex skills re-checked by --tools claude")
            self.assert_no_claude_skills(root, payload)
            self.assert_plugin_warning(payload)
            self.assertEqual(self.recorded(root), ["codex"])


# FIX-BATCH-AC03: old plan citations do not fail finished specs.
def _ac03_history(final: str) -> list[dict[str, Any]]:
    """Returns a state history that walks DEMO to `final`."""
    from tests.test_knowledge import PATH_TO_VERIFYING, entry

    if final == "done":
        return [*PATH_TO_VERIFYING, entry("verifying", "done")]
    if final == "cancelled":
        return [*PATH_TO_VERIFYING[:5], entry("implementing", "cancelled")]
    walk = {"approved": 3, "planned": 4, "implementing": 5}
    return PATH_TO_VERIFYING[: walk[final]]


class PlanSourceStaleAC03Test(KnowledgeCase):
    """FIX-BATCH-AC03: a finished spec's moved `reuse:` line warns, not fails."""

    def stale_plan(self) -> Path:
        """Builds DEMO with one live and one moved `reuse:` citation (line 15)."""
        tasks = (
            f"- [x] 1.1 Write failing tests (covers: {AC1}, {AC2})\n"
            f"- [x] 1.2 Add it (covers: {AC1}; reuse: clean_title (src/a.py:2))\n"
            f"- [x] 1.3 Add more (covers: {AC2}; reuse: helper (src/a.py:40))\n"
        )
        return self.project(
            {spec_rel(SPEC, "design.md"): self.design(tasks), "src/a.py": "a = 1\nb = 2\n"}
        )

    def payload(self, root: Path) -> dict[str, Any]:
        """Runs `specone validate DEMO` and returns its schema-checked JSON."""
        _code, payload = self.cli(root, "validate", SPEC)
        self.assertEqual(check(payload, load_schema("validate-1")), [], payload)
        return payload

    def test_FIX_BATCH_AC03_done_spec_warns_plan_source_stale(self) -> None:
        # FIX-BATCH-AC03: in `done`, the moved citation is the warning
        # `plan_source_stale`, not the error `plan_source_missing`.
        root = self.stale_plan()
        write_state(root, SPEC, state="done", history=_ac03_history("done"))
        self.assertEqual(self.plan_issues(root), [("plan_source_stale", "warning", 15)])

    def test_FIX_BATCH_AC03_cancelled_spec_warns_plan_source_stale(self) -> None:
        # FIX-BATCH-AC03: `cancelled` is finished too.
        root = self.stale_plan()
        write_state(root, SPEC, state="cancelled", history=_ac03_history("cancelled"))
        self.assertEqual(self.plan_issues(root), [("plan_source_stale", "warning", 15)])

    def test_FIX_BATCH_AC03_stale_warning_names_the_citation(self) -> None:
        # FIX-BATCH-AC03: the warning points at design.md and names the moved cite,
        # and no plan error is left to fail the run.
        root = self.stale_plan()
        write_state(root, SPEC, state="done", history=_ac03_history("done"))
        payload = self.payload(root)
        stale = [i for i in payload["issues"] if i["code"] == "plan_source_stale"]
        self.assertEqual(len(stale), 1, payload["issues"])
        self.assertEqual(stale[0]["severity"], "warning")
        self.assertTrue(stale[0]["file"].endswith("design.md"), stale[0])
        self.assertIn("src/a.py:40", stale[0]["message"])
        plan_errors = [
            i
            for i in payload["issues"]
            if i["code"].startswith("plan_") and i["severity"] == "error"
        ]
        self.assertEqual(plan_errors, [])

    def test_FIX_BATCH_AC03_specs_being_planned_or_built_keep_the_error(self) -> None:
        # FIX-BATCH-AC03: specs still being planned or built keep `plan_source_missing`.
        for state in ("approved", "planned", "implementing"):
            with self.subTest(state):
                root = self.stale_plan()
                write_state(root, SPEC, state=state, history=_ac03_history(state))
                codes = [c for c, _s, _n in self.plan_issues(root)]
                self.assertIn("plan_source_missing", codes)
                self.assertNotIn("plan_source_stale", codes)
                payload = self.payload(root)
                self.assertFalse(payload["ok"], payload)

    def test_FIX_BATCH_AC03_draft_spec_keeps_the_error(self) -> None:
        # FIX-BATCH-AC03 (guard): only `done` and `cancelled` turn the error into a
        # warning; a spec with no state file keeps the error.
        root = self.stale_plan()
        self.assertEqual(self.plan_issues(root), [("plan_source_missing", "error", 15)])
