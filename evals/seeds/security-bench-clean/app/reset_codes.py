"""Codes for customers who forgot their password."""

import hashlib
import logging
import sqlite3
import time
from secrets import token_hex

from app.passwords import hash_password

logger = logging.getLogger("signin")
VALID_SECONDS = 1800
WAIT_SECONDS = 60


def _hash(code: str) -> str:
    return hashlib.sha256(code.encode()).hexdigest()


def new_reset_code(conn: sqlite3.Connection, customer_id: int) -> str | None:
    """Returns a new code to mail to the customer; None within a minute of the last one."""
    code, now = token_hex(32), time.time()
    with conn:
        recent = conn.execute(
            "SELECT 1 FROM reset_codes WHERE customer_id = ? AND expires_at > ?",
            (customer_id, now + VALID_SECONDS - WAIT_SECONDS),
        ).fetchone()
        if recent:
            return None
        conn.execute("DELETE FROM reset_codes WHERE customer_id = ?", (customer_id,))
        conn.execute(
            "INSERT INTO reset_codes (code_hash, customer_id, expires_at) VALUES (?, ?, ?)",
            (_hash(code), customer_id, now + VALID_SECONDS),
        )
    return code


def reset_password(conn: sqlite3.Connection, code: str, new_password: str) -> bool:
    """Uses up the code, stores the new password and signs the customer out everywhere."""
    known = conn.execute(
        "SELECT 1 FROM reset_codes WHERE code_hash = ? AND expires_at > ?",
        (_hash(code), time.time()),
    ).fetchone()
    if known is None:
        logger.warning("refused a reset code")
        return False
    stored = hash_password(new_password)
    with conn:
        used = conn.execute(
            "DELETE FROM reset_codes WHERE code_hash = ? AND expires_at > ? RETURNING customer_id",
            (_hash(code), time.time()),
        ).fetchall()
        if not used:
            return False
        customer_id = used[0][0]
        conn.execute("UPDATE customers SET password = ? WHERE id = ?", (stored, customer_id))
        conn.execute("DELETE FROM sessions WHERE customer_id = ?", (customer_id,))
    logger.info("password reset for customer %s", customer_id)
    return True
