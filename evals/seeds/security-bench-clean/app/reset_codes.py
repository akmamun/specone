"""Codes for customers who forgot their password."""

import hashlib
import sqlite3
import time
from secrets import token_hex

from app.passwords import hash_password

VALID_SECONDS = 1800


def _hash(code: str) -> str:
    return hashlib.sha256(code.encode()).hexdigest()


def new_reset_code(conn: sqlite3.Connection, customer_id: int) -> str:
    """Returns a new code to mail to the customer; an older one stops working."""
    code = token_hex(32)
    with conn:
        conn.execute("DELETE FROM reset_codes WHERE customer_id = ?", (customer_id,))
        conn.execute(
            "INSERT INTO reset_codes (code_hash, customer_id, expires_at) VALUES (?, ?, ?)",
            (_hash(code), customer_id, time.time() + VALID_SECONDS),
        )
    return code


def reset_password(conn: sqlite3.Connection, code: str, new_password: str) -> bool:
    """Uses up the code, stores the new password and signs the customer out everywhere."""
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
    return True
