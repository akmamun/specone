"""Product search for the shop front."""

import sqlite3


def find_products(conn: sqlite3.Connection, term: str) -> list[tuple]:
    """Returns up to 50 products whose name contains the term."""
    term = term[:100]
    for char in "\\%_":
        term = term.replace(char, "\\" + char)
    return conn.execute(
        "SELECT id, name FROM products WHERE name LIKE ? ESCAPE '\\' ORDER BY name LIMIT 50",
        (f"%{term}%",),
    ).fetchall()
