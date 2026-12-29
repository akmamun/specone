"""Orders on the account page."""

import sqlite3

from app.sessions import Session


def read_order(conn: sqlite3.Connection, session: Session, order_id: int) -> tuple | None:
    """Returns one of the signed-in customer's own orders, or None."""
    row: tuple | None = conn.execute(
        "SELECT id, total FROM orders WHERE id = ? AND customer_id = ?",
        (order_id, session.customer_id),
    ).fetchone()
    return row
