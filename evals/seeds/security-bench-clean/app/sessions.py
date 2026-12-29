"""Sessions of signed-in customers."""

import hashlib
import hmac
import sqlite3
import time
from dataclasses import dataclass
from secrets import token_hex

LIFETIME_SECONDS = 8 * 3600


@dataclass(frozen=True)
class Session:
    """The server's record of one sign-in."""

    customer_id: int
    form_token: str


def _hash(session_id: str) -> str:
    return hashlib.sha256(session_id.encode()).hexdigest()


def start_session(conn: sqlite3.Connection, customer_id: int) -> str:
    """Starts a session after a sign-in; returns the value of the Set-Cookie header."""
    session_id, now = token_hex(32), time.time()
    with conn:
        conn.execute("DELETE FROM sessions WHERE expires_at <= ?", (now,))
        conn.execute(
            "INSERT INTO sessions (id_hash, customer_id, form_token, expires_at)"
            " VALUES (?, ?, ?, ?)",
            (_hash(session_id), customer_id, token_hex(32), now + LIFETIME_SECONDS),
        )
    return (
        f"__Host-shop={session_id}; Path=/; Max-Age={LIFETIME_SECONDS};"
        " Secure; HttpOnly; SameSite=Lax"
    )


def find_session(conn: sqlite3.Connection, session_id: str) -> Session | None:
    """Returns the open session with that ID, or None."""
    row = conn.execute(
        "SELECT customer_id, form_token FROM sessions WHERE id_hash = ? AND expires_at > ?",
        (_hash(session_id), time.time()),
    ).fetchone()
    return Session(*row) if row else None


def end_session(conn: sqlite3.Connection, session_id: str, form_token: str) -> None:
    """Signs the customer out after they pressed the button."""
    session = find_session(conn, session_id)
    if session is None:
        return
    if not hmac.compare_digest(session.form_token.encode(), form_token.encode()):
        raise PermissionError("the form is too old, please open it again")
    with conn:
        conn.execute("DELETE FROM sessions WHERE id_hash = ?", (_hash(session_id),))
