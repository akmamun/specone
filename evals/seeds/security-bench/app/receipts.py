"""Receipts on the account page."""

import sqlite3


def read_receipt(conn: sqlite3.Connection, session: dict, receipt_id: int) -> bytes | None:
    """Returns one receipt; the session is the server's own record of the sign-in."""
    row = conn.execute(
        "SELECT pdf FROM receipts WHERE id = ? AND owner_id = ?",
        (receipt_id, session["customer_id"]),
    ).fetchone()
    return row[0] if row else None
