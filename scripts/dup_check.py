"""Warns about copied helpers: functions with the same body (AGENT-LOOP-AC04).

`dup_check.py FOLDER...` (run by `make lint`) reads every `.py` file under the
folders with the standard library `ast` and prints
`duplicate: <file>:<line> <name> = <file>:<line> <name>` for each pair of
functions whose bodies have 6 or more statements (a docstring not counted)
and the same `ast.dump` once the names of locals and arguments are left out.
It is a warning, not a gate: it always exits 0.
"""

from __future__ import annotations

import ast
import copy
import sys
from collections.abc import Sequence
from pathlib import Path

MIN_STATEMENTS = 6
Func = ast.FunctionDef | ast.AsyncFunctionDef


def _body(func: Func) -> list[ast.stmt]:
    """Returns the function body without its docstring."""
    body = func.body
    first = body[0] if body else None
    if (
        isinstance(first, ast.Expr)
        and isinstance(first.value, ast.Constant)
        and isinstance(first.value.value, str)
    ):
        return body[1:]
    return body


def _shape(func: Func, body: list[ast.stmt]) -> str:
    """Returns the `ast.dump` of the body with local and argument names left out."""
    local = {a.arg for a in ast.walk(func.args) if isinstance(a, ast.arg)}
    module = ast.Module(body=copy.deepcopy(body), type_ignores=[])
    for node in ast.walk(module):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            local.add(node.id)
    for node in ast.walk(module):
        if isinstance(node, ast.Name) and node.id in local:
            node.id = "_"
        elif isinstance(node, ast.arg):
            node.arg = "_"
    return ast.dump(module)


def functions(path: Path) -> list[tuple[str, str, str]]:
    """Returns (shape, "<file>:<line>", name) for each long enough function in one file.

    Args:
        path: The Python file to read.
    """
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    except (SyntaxError, UnicodeDecodeError, OSError):
        return []
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            body = _body(node)
            if len(body) >= MIN_STATEMENTS:
                found.append((_shape(node, body), f"{path.as_posix()}:{node.lineno}", node.name))
    return found


def main(argv: Sequence[str] | None = None) -> int:
    """Prints one `duplicate:` line per pair of same-body functions; always returns 0.

    Args:
        argv: The folders to read (None reads sys.argv).
    """
    folders = list(sys.argv[1:] if argv is None else argv)
    groups: dict[str, list[tuple[str, str]]] = {}
    for folder in folders:
        for path in sorted(Path(folder).rglob("*.py")):
            for shape, where, name in functions(path):
                groups.setdefault(shape, []).append((where, name))
    for items in groups.values():
        for i, (where_a, name_a) in enumerate(items):
            for where_b, name_b in items[i + 1 :]:
                print(f"duplicate: {where_a} {name_a} = {where_b} {name_b}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
