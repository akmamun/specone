"""Tests for ARCH-DOCS: the architecture docs and diagrams match the code.

AC01: the import rule of both architecture docs is true.
AC02: the provider paragraph and the module map diagram match the code.
AC03: facts in plugin/cli/ARCHITECTURE.md and the refusal codes are the code's.
AC04: docs/PROJECT_BRIEF.md sections 5, 6 and 8 match the code.
AC05: the state machine diagram is drawn from `state.allowed_moves`.
AC06: the docs site draws mermaid from one vendored, pinned file.

The sources are read with `ast` or as text; no command module is imported.
Only shared modules (`secrets`, `state`, `init` constants read with `ast`)
give values. Docs are read as plain text, layout normalized.
"""

from __future__ import annotations

import ast
import hashlib
import itertools
import re
import tempfile
import unittest
from pathlib import Path
from typing import cast

from specone import secrets, state
from tests.test_smoke_docs import section, squash

REPO = Path(__file__).resolve().parents[3]
CLI_SRC = REPO / "plugin" / "cli" / "src" / "specone"
REVIEW_SRC = REPO / "review" / "src" / "specone_review"
CLI_ARCH = REPO / "plugin" / "cli" / "ARCHITECTURE.md"
REVIEW_ARCH = REPO / "review" / "ARCHITECTURE.md"
CLI_JSON = REPO / "docs" / "cli-json.md"
BRIEF = REPO / "docs" / "PROJECT_BRIEF.md"
MKDOCS = REPO / "mkdocs.yml"
ASSETS = REPO / "docs" / "assets"
REFUSALS_ANCHOR = "cli-json.md#refusals-speconemove1-speconeapprove1-speconelane1"
REFUSALS_HEADING = "## Refusals (`specone.move/1`, `specone.approve/1`, `specone.lane/1`)"
# ARCH-DOCS-AC06: the vendored mermaid script, updated by hand with its hash.
MERMAID_VERSION = "11.17.2"
MERMAID_SHA256 = "581ed7d74bd9048d0e3a91363927d72ef22942d7722546b27f7cc29e35390eb8"
# ARCH-DOCS-AC03: `owner accept` is a removed action, not an `add_parser` call.
HIDDEN_EXTRA = {("owner", "accept")}
NOT_IN_MAP = {"cli"}
ARROW = "→"


def read(path: Path) -> str:
    """Reads a file inside the test, so a missing file fails the test."""
    if not path.is_file():
        raise AssertionError(f"{path.relative_to(REPO)} is missing")
    return path.read_text(encoding="utf-8")


def plain(text: str) -> str:
    """Squashes text and drops Markdown code and emphasis marks."""
    return squash(re.sub(r"[`*]", "", text))


def blocks(text: str) -> list[str]:
    """Splits Markdown into paragraphs, list items and table rows."""
    out: list[str] = []
    current: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or re.match(r"^(- |\* |\d+\. |\|)", stripped):
            if current:
                out.append("\n".join(current))
            current = [line] if stripped else []
            if stripped.startswith("|"):
                out.append(line)
                current = []
        else:
            current.append(line)
    if current:
        out.append("\n".join(current))
    return out


def subsection(text: str, heading: str) -> str:
    """Returns the body under a `### ` heading, up to the next `##` or `###` heading."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.strip() == heading:
            body: list[str] = []
            for rest in lines[i + 1 :]:
                if re.match(r"^#{2,3} ", rest):
                    break
                body.append(rest)
            return "\n".join(body)
    return ""


def fences(text: str, kind: str) -> list[str]:
    """Returns the bodies of the fenced blocks of one kind, such as `mermaid`."""
    return re.findall(rf"(?ms)^```{kind}\s*\n(.*?)^```", text)


def code_spans(text: str) -> list[str]:
    """Returns the text of each inline code span."""
    return re.findall(r"`([^`\n]+)`", text)


# --- code reads (ast, no command module imported) ---------------------------


def modules(src: Path) -> dict[str, list[Path]]:
    """Maps each module of a package to its files; a subpackage is `name/`."""
    out: dict[str, list[Path]] = {}
    for path in sorted(src.iterdir()):
        if path.is_dir() and (path / "__init__.py").is_file():
            out[f"{path.name}/"] = sorted(path.rglob("*.py"))
        elif path.suffix == ".py" and path.stem not in ("__init__", "__main__"):
            out[path.stem] = [path]
    if not out:
        raise AssertionError(f"no module found in {src}")
    return out


def _targets(node: ast.AST, pkg: str, names: set[str]) -> list[str]:
    def resolve(dotted: str) -> str | None:
        first = dotted.split(".")[0]
        if f"{first}/" in names:
            return f"{first}/"
        return first if first in names else None

    found: list[str | None] = []
    if isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
        if node.module == pkg:
            found += [resolve(alias.name) for alias in node.names]
        elif node.module.startswith(f"{pkg}."):
            found.append(resolve(node.module[len(pkg) + 1 :]))
    elif isinstance(node, ast.Import):
        found += [
            resolve(a.name[len(pkg) + 1 :]) for a in node.names if a.name.startswith(f"{pkg}.")
        ]
    return [t for t in found if t]


def imports(src: Path, pkg: str) -> tuple[dict[str, set[str]], dict[str, set[str]]]:
    """Returns the top-level and the in-function imports between a package's modules."""
    mods = modules(src)
    names = set(mods)
    top: dict[str, set[str]] = {m: set() for m in mods}
    inner: dict[str, set[str]] = {m: set() for m in mods}
    for name, files in mods.items():
        for path in files:
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for stmt in tree.body:
                top[name].update(t for t in _targets(stmt, pkg, names) if t != name)
            for func in ast.walk(tree):
                if isinstance(func, ast.FunctionDef | ast.AsyncFunctionDef):
                    for node in ast.walk(func):
                        inner[name].update(t for t in _targets(node, pkg, names) if t != name)
    return top, inner


def trees() -> dict[str, ast.Module]:
    """Parses every CLI module once, keyed by module name (`stack/` joins its files)."""
    return {
        name: ast.Module(
            body=[s for p in files for s in ast.parse(p.read_text(encoding="utf-8")).body],
            type_ignores=[],
        )
        for name, files in modules(CLI_SRC).items()
    }


def _callee(node: ast.AST) -> str | None:
    if isinstance(node, ast.Call):
        node = node.func
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return None


def callers(function: str) -> set[str]:
    """Modules that call `function` or decorate with it (a definition does not count)."""
    out = set()
    for name, tree in trees().items():
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and _callee(node) == function:
                out.add(name)
            decorators = getattr(node, "decorator_list", [])
            if any(_callee(d) == function for d in decorators):
                out.add(name)
    return out


def registering() -> set[str]:
    """Modules with a top-level `register` function."""
    return {
        name
        for name, tree in trees().items()
        if any(isinstance(n, ast.FunctionDef) and n.name == "register" for n in tree.body)
    }


def _str(node: ast.AST | None) -> str | None:
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None


def _kw(call: ast.Call, name: str) -> ast.AST | None:
    return next((k.value for k in call.keywords if k.arg == name), None)


def commands() -> dict[str, dict[str, object]]:
    """Per command: its module, visible and hidden subcommands, config-less parts.

    Follows each register function in source order: a variable bound to
    `add_command(...)` is that command, `<var>.add_subparsers(...)` belongs to
    it, and `<actions>.add_parser("<sub>", ...)` adds a subcommand, visible
    when it has `help=`.
    """
    out: dict[str, dict[str, object]] = {}
    for module, tree in trees().items():
        for func in (n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)):
            owner: dict[str, str] = {}  # variable -> "cmd" or "cmd sub"
            steps = sorted(
                (n for n in ast.walk(func) if isinstance(n, ast.Call)),
                key=lambda n: (n.lineno, n.col_offset),
            )
            targets = {
                id(n.value): n.targets[0].id
                for n in ast.walk(func)
                if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
            }
            for call in steps:
                name = _callee(call)
                base = call.func.value if isinstance(call.func, ast.Attribute) else None
                parent = owner.get(base.id) if isinstance(base, ast.Name) else None
                target = targets.get(id(call))
                flag = _kw(call, "needs_config")
                off = isinstance(flag, ast.Constant) and flag.value is False
                if name == "add_command" and len(call.args) > 1 and _str(call.args[1]):
                    cmd = str(_str(call.args[1]))
                    info = out.setdefault(
                        cmd, {"module": module, "visible": [], "hidden": [], "no_config": []}
                    )
                    if target:
                        owner[target] = cmd
                    if off:
                        info["no_config"].append(cmd)  # type: ignore[attr-defined]
                elif name == "add_subparsers" and parent and target:
                    owner[target] = parent
                elif name == "add_parser" and parent and call.args and _str(call.args[0]):
                    sub = str(_str(call.args[0]))
                    key = "visible" if _kw(call, "help") is not None else "hidden"
                    out[parent][key].append(sub)  # type: ignore[attr-defined]
                    if target:
                        owner[target] = f"{parent} {sub}"
                elif name == "set_defaults" and parent and off:
                    out[parent.split()[0]]["no_config"].append(parent)  # type: ignore[attr-defined]
    for cmd, sub in HIDDEN_EXTRA:
        out[cmd]["hidden"].append(sub)  # type: ignore[attr-defined]
    if not out:
        raise AssertionError("no command found in the CLI sources")
    return out


def _code_passers(tree: ast.Module) -> dict[str, tuple[int, bool | None]]:
    """Finds the callables that pass one of their arguments on as a refusal code.

    `Refusal(code, message, forceable)` is the first; a function, or a class
    through its `__init__`, that hands a parameter on as the code of a known
    passer is one too (for example `approval._refuse` and `PrRefusedError`).

    Returns:
        Name -> (index of the code argument, forceable when fixed by the passer,
        None when the call gives it).
    """
    passers: dict[str, tuple[int, bool | None]] = {"Refusal": (0, None)}
    classes = {
        init: node.name
        for node in ast.walk(tree)
        if isinstance(node, ast.ClassDef)
        for init in node.body
        if isinstance(init, ast.FunctionDef) and init.name == "__init__"
    }
    changed = True
    while changed:
        changed = False
        for func in ast.walk(tree):
            if not isinstance(func, ast.FunctionDef):
                continue
            params = [a.arg for a in func.args.args]
            name, skip = func.name, 0
            if func in classes:
                name, skip = classes[func], 1
            if name in passers:
                continue
            for call in ast.walk(func):
                entry = passers.get(_callee(call) or "") if isinstance(call, ast.Call) else None
                if entry is None or not isinstance(call, ast.Call) or len(call.args) <= entry[0]:
                    continue
                arg = call.args[entry[0]]
                if isinstance(arg, ast.Name) and arg.id in params[skip:]:
                    force = entry[1]
                    if force is None:
                        flag = call.args[2] if len(call.args) > 2 else _kw(call, "forceable")
                        force = isinstance(flag, ast.Constant) and flag.value is True
                    passers[name] = (params.index(arg.id) - skip, force)
                    changed = True
                    break
    return passers


def refusal_codes() -> dict[str, bool]:
    """Every literal code that reaches `Refusal(...)`, with whether one use is forceable.

    A code counts when it is a string literal, or a string variable set in the
    same function, given to `Refusal` or to a callable that hands it on.
    """
    out: dict[str, bool] = {}
    for tree in trees().values():
        passers = _code_passers(tree)
        for func in ast.walk(tree):
            if not isinstance(func, ast.FunctionDef | ast.AsyncFunctionDef | ast.Module):
                continue
            assigned: dict[str, set[str]] = {}
            for node in ast.walk(func):
                if isinstance(node, ast.Assign) and _str(node.value):
                    for t in node.targets:
                        if isinstance(t, ast.Name):
                            assigned.setdefault(t.id, set()).add(_str(node.value))  # type: ignore[arg-type]
            for node in ast.walk(func):
                if not isinstance(node, ast.Call) or _callee(node) not in passers:
                    continue
                index, fixed = passers[_callee(node) or ""]
                code = node.args[index] if len(node.args) > index else _kw(node, "code")
                literal = _str(code)
                found: set[str] = {literal} if literal else set()
                if isinstance(code, ast.Name):
                    found = assigned.get(code.id, set())
                force = fixed
                if force is None:
                    flag = node.args[2] if len(node.args) > 2 else _kw(node, "forceable")
                    force = isinstance(flag, ast.Constant) and flag.value is True
                for value in found:
                    out[value] = out.get(value, False) or force
    if not out:
        raise AssertionError("no Refusal(...) call found in the CLI sources")
    return out


def init_tuple(name: str) -> tuple[str, ...]:
    """Reads a tuple of strings assigned at the top of init.py."""
    tree = ast.parse(read(CLI_SRC / "init.py"))
    for node in tree.body:
        if (
            isinstance(node, ast.Assign)
            and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id == name
        ):
            return tuple(ast.literal_eval(node.value))
    raise AssertionError(f"init.{name} not found")


# --- doc reads ---------------------------------------------------------------


def module_map(text: str) -> str:
    body = section(text, "## Module map")
    if not body:
        raise AssertionError("no '## Module map' section")
    return body


def table_order(text: str) -> list[str]:
    """The modules of the module table, top to bottom (`stack/` keeps its slash)."""
    order = [
        m.group(1)
        for line in module_map(text).splitlines()
        if (m := re.match(r"^\| `([\w/]+?)(?:\.py)?` \|", line))
    ]
    if not order:
        raise AssertionError("the module table names no module")
    return order


def up_list(text: str) -> set[tuple[str, str]]:
    """The `<importer> → <imported>` entries under the module table."""
    pairs = re.findall(rf"`([\w/]+?)(?:\.py)?`\s*{ARROW}\s*`([\w/]+?)(?:\.py)?`", module_map(text))
    return set(pairs)


def module_row(text: str, module: str) -> str:
    cell = f"`{module}`" if module.endswith("/") else f"`{module}.py`"
    for line in module_map(text).splitlines():
        if line.startswith(f"| {cell} |"):
            return line
    raise AssertionError(f"no module table row for {cell}")


class ImportRuleTest(unittest.TestCase):
    """ARCH-DOCS-AC01: imports point down the module table of both docs."""

    def check_doc(self, doc: Path, src: Path, pkg: str) -> None:
        text = read(doc)
        order = table_order(text)
        top, inner = imports(src, pkg)
        pos = {m: i for i, m in enumerate(order)}
        missing = sorted(set(top) - set(pos))
        self.assertEqual(missing, [], f"{doc.name}: modules missing from the table")
        wrong = sorted(
            f"{a} imports {b} at top level, but {b} is not below {a}"
            for a, targets in top.items()
            for b in targets
            if pos[b] <= pos[a]
        )
        self.assertEqual(wrong, [], f"{doc.name}: top-level imports that point up")
        expected = {(a, b) for a, targets in inner.items() for b in targets if pos[b] < pos[a]}
        listed = up_list(text)
        self.assertEqual(
            sorted(f"{a} {ARROW} {b}" for a, b in expected - listed),
            [],
            f"{doc.name}: in-function imports that point up but are not listed",
        )
        self.assertEqual(
            sorted(f"{a} {ARROW} {b}" for a, b in listed - expected),
            [],
            f"{doc.name}: listed imports the code does not have",
        )
        rule = plain(module_map(text).split("|", 1)[0])
        self.assertIn("top-level import", rule, f"{doc.name}: the rule sentence")
        self.assertIn("inside a function", rule, f"{doc.name}: the rule sentence")

    def test_ARCH_DOCS_AC01_cli_imports_point_down(self) -> None:
        # ARCH-DOCS-AC01: plugin/cli/ARCHITECTURE.md module table and the CLI sources.
        self.check_doc(CLI_ARCH, CLI_SRC, "specone")

    def test_ARCH_DOCS_AC01_review_imports_point_down(self) -> None:
        # ARCH-DOCS-AC01: review/ARCHITECTURE.md module table and the Action sources.
        self.check_doc(REVIEW_ARCH, REVIEW_SRC, "specone_review")

    def test_ARCH_DOCS_AC01_fails_when_no_module_is_found(self) -> None:
        # ARCH-DOCS-AC01: no module found is a failure, not a pass.
        with tempfile.TemporaryDirectory() as empty, self.assertRaises(AssertionError):
            modules(Path(empty))
        with self.assertRaises(AssertionError):
            table_order("## Module map\n\nNo table.\n")


class ProvidersAndMapTest(unittest.TestCase):
    """ARCH-DOCS-AC02: the provider paragraph and the module map match the code."""

    def setUp(self) -> None:
        self.text = read(CLI_ARCH)

    def provider_sentence(self, kind: str) -> set[str]:
        for block in blocks(module_map(self.text)):
            for sentence in re.split(r"(?<=\.)\s+", block):
                if f"{kind} providers" in squash(sentence):
                    names = set(code_spans(sentence)) - {"register_check", "register_guard"}
                    return {n.removesuffix(".py") for n in names}
        raise AssertionError(f"no sentence naming the {kind} providers")

    def test_ARCH_DOCS_AC02_provider_paragraph(self) -> None:
        # ARCH-DOCS-AC02: exactly the modules that call register_check / register_guard.
        self.assertEqual(self.provider_sentence("check"), callers("register_check"))
        self.assertEqual(self.provider_sentence("guard"), callers("register_guard"))
        self.assertEqual(callers("register_check"), {"approve", "knowledge", "stack/", "trace"})
        lazy = [
            s
            for b in blocks(module_map(self.text))
            for s in re.split(r"(?<=\.)\s+", b)
            if "validate.py" in s and "state.py" in s and "inside functions" in squash(s)
        ]
        self.assertTrue(
            lazy, "no sentence: validate.py and state.py import providers only inside functions"
        )
        top, _ = imports(CLI_SRC, "specone")
        # `state` registers a guard on itself; importing it adds no other provider.
        providers = (callers("register_check") | callers("register_guard")) - {"state"}
        for module in ("validate", "state"):
            self.assertEqual(top[module] & (providers - {module}), set(), module)

    def diagram(self) -> str:
        found = [
            f
            for f in fences(module_map(self.text), "mermaid")
            if f.lstrip().startswith("flowchart")
        ]
        self.assertEqual(len(found), 1, "one mermaid flowchart in Module map")
        return found[0]

    def groups(self) -> dict[str, set[str]]:
        out: dict[str, set[str]] = {}
        current: str | None = None
        for line in self.diagram().splitlines():
            stripped = line.strip()
            if m := re.match(r"^subgraph (\w+)", stripped):
                current = m.group(1)
                out[current] = set()
            elif stripped == "end":
                current = None
            elif current and (m := re.match(r"^(\w+)(?:\[\"?([^\]\"]*)\"?\])?$", stripped)):
                out[current].add(m.group(2) if m.group(2) else m.group(1))
        return out

    def test_ARCH_DOCS_AC02_module_map_groups(self) -> None:
        # ARCH-DOCS-AC02: command modules (top-level register) and every other module.
        groups = self.groups()
        self.assertEqual(sorted(groups), ["commands", "shared"])
        expected_commands = registering()
        self.assertEqual(len(expected_commands), 21)
        self.assertEqual(sorted(groups["commands"]), sorted(expected_commands))
        others = set(modules(CLI_SRC)) - expected_commands - NOT_IN_MAP
        self.assertEqual(sorted(groups["shared"]), sorted(others))

    def test_ARCH_DOCS_AC02_module_map_edges_are_imports(self) -> None:
        # ARCH-DOCS-AC02: each edge A --> B between two modules is an import of B in A.
        top, inner = imports(CLI_SRC, "specone")
        ids = {m.rstrip("/"): m for m in modules(CLI_SRC)}
        edges = 0
        for line in self.diagram().splitlines():
            parts = [p.strip().split("[")[0] for p in line.split("-->")]
            for a, b in itertools.pairwise(parts):
                if a in ids and b in ids:
                    edges += 1
                    with self.subTest(edge=f"{a} --> {b}"):
                        self.assertIn(ids[b], top[ids[a]] | inner[ids[a]])
        self.assertGreater(edges, 0, "the module map draws no import edge")


class FactsAndRefusalsTest(unittest.TestCase):
    """ARCH-DOCS-AC03: facts in ARCHITECTURE.md and refusal codes are the code's."""

    def setUp(self) -> None:
        self.text = read(CLI_ARCH)

    def test_ARCH_DOCS_AC03_denylist_count(self) -> None:
        # ARCH-DOCS-AC03: the DENYLIST line names len(secrets.DENYLIST).
        lines = [ln for ln in self.text.splitlines() if re.search(r"\bDENYLIST\b.*\d", ln)]
        self.assertTrue(lines, "no DENYLIST line with a number")
        for line in lines:
            self.assertIn(str(len(secrets.DENYLIST)), re.findall(r"\d+", line), line)

    def test_ARCH_DOCS_AC03_commands_without_config(self) -> None:
        # ARCH-DOCS-AC03: --version and every needs_config=False command or subcommand.
        cmds = commands()
        expected = {"--version"} | {n for c in cmds.values() for n in c["no_config"]}  # type: ignore[attr-defined]
        expected -= {c for c in expected if any(e.startswith(f"{c} ") for e in expected)}
        self.assertTrue({"owner", "state merge"} <= expected, expected)
        found = [b for b in blocks(self.text) if "commands without a config" in plain(b)]
        self.assertEqual(len(found), 1, "one 'Commands without a config' item")
        known = set(cmds) | {f"{c} {s}" for c, v in cmds.items() for s in v["visible"]}  # type: ignore[attr-defined]
        named = {s for s in code_spans(found[0]) if s in known or s == "--version"}
        self.assertEqual(sorted(named), sorted(expected))

    def test_ARCH_DOCS_AC03_gitignore_lines(self) -> None:
        # ARCH-DOCS-AC03: the .specone/.gitignore text names each init.GITIGNORE_LINES entry.
        # The entries are the parenthesized list right after the file name.
        found = re.findall(r"\.specone/\.gitignore`\s*\(([^)]*)\)", self.text)
        self.assertTrue(found, "no `.specone/.gitignore` (<entries>) text")
        for entries in found:
            self.assertEqual(
                sorted(code_spans(entries)), sorted(init_tuple("GITIGNORE_LINES")), entries
            )

    def test_ARCH_DOCS_AC03_module_rows_name_visible_subcommands(self) -> None:
        # ARCH-DOCS-AC03: each row names every visible subcommand, no hidden one.
        for cmd, info in commands().items():
            row = module_row(self.text, str(info["module"]))
            lists = re.findall(rf"\b{cmd} ([a-z][\w-]*(?:\|[a-z][\w-]*)*)", row)
            named = {s for found in lists for s in found.split("|")}
            for sub in info["visible"]:  # type: ignore[attr-defined]
                with self.subTest(command=f"{cmd} {sub}"):
                    self.assertIn(sub, named, row)
            for sub in info["hidden"]:  # type: ignore[attr-defined]
                with self.subTest(hidden=f"{cmd} {sub}"):
                    self.assertNotIn(sub, named, row)
                    self.assertNotIn(f"{cmd} {sub}", plain(row))

    def test_ARCH_DOCS_AC03_refusal_rules_link_no_code_list(self) -> None:
        # ARCH-DOCS-AC03: ARCHITECTURE.md links the Refusals section and lists no codes.
        self.assertIn(REFUSALS_ANCHOR, self.text)
        step = section(self.text, "## Step 1.2: state and the modules that move it")
        items = [b for b in blocks(step) if "refus" in b.lower() and "--force" in b]
        self.assertTrue(items, "no refusal rules item in Step 1.2")
        codes = set(refusal_codes())
        for item in items:
            self.assertEqual(sorted(codes & set(code_spans(item))), [], item)

    def test_ARCH_DOCS_AC03_cli_json_refusals_list(self) -> None:
        # ARCH-DOCS-AC03: every Refusal code once; the forceable list is exact.
        body = section(read(CLI_JSON), REFUSALS_HEADING)
        self.assertTrue(body, "no Refusals section in docs/cli-json.md")
        codes = refusal_codes()
        # Codes handed on through approval._refuse count too.
        self.assertLessEqual({"gh_missing", "no_approving_review", "approve_failed"}, set(codes))
        named = set(code_spans(body))
        self.assertEqual(sorted(set(codes) - named), [], "codes missing from Refusals")
        match = re.search(r"Only (.*?) are forceable", body, re.S)
        self.assertIsNotNone(match, "no 'Only ... are forceable' sentence")
        forceable = set(code_spans(match.group(1)))  # type: ignore[union-attr]
        self.assertEqual(sorted(forceable), sorted(c for c, f in codes.items() if f))
        self.assertTrue({"amend_source_open", "review_round_limit"} <= forceable)


class BriefTest(unittest.TestCase):
    """ARCH-DOCS-AC04: PROJECT_BRIEF sections 5, 6 and 8 match the code."""

    def setUp(self) -> None:
        self.text = read(BRIEF)

    def test_ARCH_DOCS_AC04_section6_cli_table(self) -> None:
        # ARCH-DOCS-AC04: links commands.md; Phase 1 rows name only registered commands.
        body = section(self.text, "## 6. Commands")
        self.assertIn("commands.md", body)
        cmds = commands()
        rows = [ln for ln in body.splitlines() if ln.startswith("| `specone ")]
        for row in rows:
            phase = row.rstrip(" |").rsplit("|", 1)[-1].strip()
            if phase in ("2", "3"):
                continue
            for span in code_spans(row):
                words = span.split()
                if words[0] != "specone" or len(words) < 2:
                    continue
                with self.subTest(span=span):
                    self.assertIn(words[1], cmds)
                    subs = cmds[words[1]]["visible"]
                    if (
                        subs
                        and len(words) > 2
                        and re.fullmatch(r"[a-z][\w-]*([/|][a-z][\w-]*)*", words[2])
                    ):
                        for sub in re.split(r"[/|]", words[2]):
                            self.assertIn(sub, cast(list[str], subs))
        self.assertNotIn("findings accept", plain(body))
        self.assertNotRegex(plain(body), r"findings [\w/|]*accept")

    def test_ARCH_DOCS_AC04_section5_states(self) -> None:
        # ARCH-DOCS-AC04: link to the state machine, quick-lane and cancelled sentences.
        body = section(self.text, "## 5. The pipeline")
        states = subsection(body, "### States")
        self.assertIn("../plugin/cli/ARCHITECTURE.md#state-machine", states)
        self.assertFalse([f for f in re.findall(r"(?ms)^```.*?^```", states) if ARROW in f])
        items = [plain(b) for b in blocks(states)]
        self.assertTrue(
            [
                b
                for b in items
                if "quick lane" in b
                and "approved" in b
                and "implementing" in b
                and "verifying" in b
            ],
            "no sentence for the quick-lane moves",
        )
        self.assertTrue(
            [b for b in items if "cancelled" in b and "any active state" in b],
            "no sentence for a direct move to cancelled",
        )

    def test_ARCH_DOCS_AC04_section5_backward_table(self) -> None:
        # ARCH-DOCS-AC04: the backward-move table gives exactly the code's pairs.
        body = section(self.text, "## 5. The pipeline")
        pairs = set()
        rows = [ln for ln in body.splitlines() if ln.startswith("| `")]
        self.assertTrue(rows, "no backward-move table")
        for row in rows:
            cells = [c.strip() for c in row.strip("|").split("|")]
            for frm in code_spans(cells[0]):
                for to in code_spans(cells[1]):
                    pairs.add((frm, to))
        expected = set(state.BACKWARD) | set(state.QUICK_BACKWARD) | {("blocked", "spec_review")}
        self.assertEqual(sorted(pairs), sorted(expected))

    def test_ARCH_DOCS_AC04_section5_design_guard_full_lane(self) -> None:
        # ARCH-DOCS-AC04: the design.md guard says full lane only.
        body = section(self.text, "## 5. The pipeline")
        found = [b for b in blocks(body) if "design.md" in b and "`planned`" in b and "need" in b]
        self.assertTrue(found, "no design.md guard item")
        for block in found:
            self.assertIn("full lane", plain(block))

    def test_ARCH_DOCS_AC04_section8_tree(self) -> None:
        # ARCH-DOCS-AC04: common files, the ignored folders with what they hold, no metrics/.
        body = section(self.text, "## 8. Knowledge base")
        tree = re.findall(r"(?ms)^```\s*\n(.*?)^```", body)
        self.assertTrue(tree, "no tree in section 8")
        for name in init_tuple("COMMON_FILES"):
            self.assertRegex(tree[0], rf"[─\s]{re.escape(name)}\b")
        for folder in (f for f in init_tuple("GITIGNORE_LINES") if f.endswith("/")):
            with self.subTest(folder=folder):
                line = re.search(rf"(?m)^.*[─\s]{re.escape(folder)}\s+#\s*(\S.*)$", tree[0])
                self.assertIsNotNone(line, f"{folder} with a comment")
                self.assertNotIn("one json file per spec", line.group(1).lower())  # type: ignore[union-attr]
        self.assertNotIn("metrics/", tree[0])


class StateMachineTest(unittest.TestCase):
    """ARCH-DOCS-AC05: the state machine diagram is drawn from state.allowed_moves."""

    def setUp(self) -> None:
        text = read(CLI_ARCH)
        step = text.split("## Step 1.2: state and the modules that move it", 1)
        self.assertEqual(len(step), 2, "no Step 1.2 section")
        self.body = subsection("## x\n" + step[1].split("\n## ", 1)[0], "### State machine")
        self.assertTrue(self.body, "no '### State machine' under Step 1.2")
        found = [
            f for f in fences(self.body, "mermaid") if f.lstrip().startswith("stateDiagram-v2")
        ]
        self.assertEqual(len(found), 1, "one stateDiagram-v2 under State machine")
        self.diagram = found[0]

    def edges(self) -> tuple[set[tuple[str, str]], set[tuple[str, str]]]:
        full: set[tuple[str, str]] = set()
        quick: set[tuple[str, str]] = set()
        for line in self.diagram.splitlines():
            m = re.match(r"^\s*(\w+)\s*-->\s*(\w+)\s*(?::\s*(.*))?$", line)
            if m:
                (quick if (m.group(3) or "").strip() == "quick" else full).add(
                    (m.group(1), m.group(2))
                )
        return full, quick

    @staticmethod
    def moves(lane: str) -> set[tuple[str, str]]:
        out = set()
        for current in state.STATES:
            data = {"state": current, "lane": lane, "blocked_from": None}
            for target in state.allowed_moves(data):
                if current in state.ACTIVE and target in ("blocked", "cancelled"):
                    continue
                out.add((current, target))
        return out

    def test_ARCH_DOCS_AC05_edges_match_allowed_moves(self) -> None:
        # ARCH-DOCS-AC05: unlabelled edges are the full lane, `quick` edges the quick lane only.
        full, quick = self.edges()
        want_full = self.moves("full")
        want_quick = self.moves("quick") - want_full
        self.assertEqual(sorted(want_full - full), [], "missing full-lane edges")
        self.assertEqual(sorted(full - want_full), [], "extra full-lane edges")
        self.assertEqual(sorted(want_quick - quick), [], "missing quick edges")
        self.assertEqual(sorted(quick - want_quick), [], "extra quick edges")

    def test_ARCH_DOCS_AC05_states_blocked_done_and_notes(self) -> None:
        # ARCH-DOCS-AC05: every state named; blocked and done edges; the two notes.
        words = set(re.findall(r"\w+", self.diagram))
        self.assertEqual(sorted(set(state.STATES) - words), [])
        full, _ = self.edges()
        self.assertEqual(sorted(t for f, t in full if f == "blocked"), ["cancelled", "spec_review"])
        self.assertEqual([t for f, t in full if f == "done"], ["draft"])
        notes = [squash(n) for n in re.findall(r"(?m)^\s*note [^:\n]*:\s*(.*)$", self.diagram)]
        self.assertTrue([n for n in notes if "from any active state" in n], notes)
        self.assertTrue([n for n in notes if "or back to the state it came from" in n], notes)


class MermaidSiteTest(unittest.TestCase):
    """ARCH-DOCS-AC06: mkdocs.yml draws mermaid from one vendored, pinned file."""

    def setUp(self) -> None:
        self.text = read(MKDOCS)

    def test_ARCH_DOCS_AC06_custom_fence(self) -> None:
        # ARCH-DOCS-AC06: a superfences custom_fences entry for mermaid.
        self.assertRegex(
            self.text,
            r"(?ms)^  - pymdownx\.superfences:\s*\n\s+custom_fences:\s*\n"
            r"\s+- name: mermaid\s*\n\s+class: mermaid\s*\n"
            r"\s+format: !!python/name:pymdownx\.superfences\.fence_code_format\s*$",
        )

    def test_ARCH_DOCS_AC06_one_local_pinned_script(self) -> None:
        # ARCH-DOCS-AC06: one local script, its SHA-256 pinned, license and note next to it.
        match = re.search(r"(?m)^extra_javascript:\s*\n((?:\s+- .*\n?)+)", self.text)
        self.assertIsNotNone(match, "no extra_javascript list")
        items = [ln.strip()[2:].strip() for ln in match.group(1).splitlines() if ln.strip()]  # type: ignore[union-attr]
        name = f"assets/mermaid-{MERMAID_VERSION}.min.js"
        self.assertEqual(items, [name])
        script = REPO / "docs" / name
        self.assertTrue(script.is_file(), f"docs/{name} is missing")
        self.assertEqual(hashlib.sha256(script.read_bytes()).hexdigest(), MERMAID_SHA256)
        license_text = read(ASSETS / "mermaid-LICENSE.txt")
        self.assertIn("MIT License", license_text)
        self.assertIn("Permission is hereby granted", license_text)
        note = read(ASSETS / "mermaid-SOURCE.txt")
        self.assertIn(MERMAID_VERSION, note)
        self.assertIn(f"mermaid-{MERMAID_VERSION}.min.js", note)
        self.assertRegex(note, r"https://\S+mermaid\S*")
        self.assertEqual(
            sorted(p.name for p in ASSETS.glob("mermaid*")),
            sorted(
                [f"mermaid-{MERMAID_VERSION}.min.js", "mermaid-LICENSE.txt", "mermaid-SOURCE.txt"]
            ),
        )


if __name__ == "__main__":
    unittest.main()
