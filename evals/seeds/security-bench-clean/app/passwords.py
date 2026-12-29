"""Password storage and sign-in for shop customers."""

import hashlib
import hmac
import logging
import sqlite3
import time
from secrets import token_bytes

logger = logging.getLogger("signin")
MAX_ATTEMPTS = 10
WINDOW_SECONDS = 900
MIN_LENGTH = 12
MAX_LENGTH = 200


def _derive(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=5)


def hash_password(password: str) -> str:
    """Returns the salt and the slow hash to store."""
    if not MIN_LENGTH <= len(password) <= MAX_LENGTH:
        raise ValueError("the password must have 12 to 200 characters")
    salt = token_bytes(16)
    return f"{salt.hex()}${_derive(password, salt).hex()}"


NO_CUSTOMER = hash_password(token_bytes(16).hex())


def _matches(password: str, stored: str) -> bool:
    salt, expected = stored.split("$")
    return hmac.compare_digest(_derive(password, bytes.fromhex(salt)), bytes.fromhex(expected))


def sign_in(conn: sqlite3.Connection, email: str, password: str) -> int | None:
    """Returns the customer's ID, or None for a wrong login or too many tries."""
    if len(password) > MAX_LENGTH:
        return None
    email, now = email.strip().lower(), time.time()
    with conn:
        conn.execute("DELETE FROM attempts WHERE at < ?", (now - WINDOW_SECONDS,))
        conn.execute("INSERT INTO attempts (email, at) VALUES (?, ?)", (email, now))
        tries = conn.execute("SELECT COUNT(*) FROM attempts WHERE email = ?", (email,)).fetchone()
    if tries[0] > MAX_ATTEMPTS:
        logger.warning("sign-in paused after %d tries", tries[0])
        return None
    row = conn.execute("SELECT id, password FROM customers WHERE email = ?", (email,)).fetchone()
    # An unknown email takes as long as a wrong password.
    if not _matches(password, row[1] if row else NO_CUSTOMER) or row is None:
        logger.warning("failed sign-in for customer %s", row[0] if row else "unknown")
        return None
    with conn:
        conn.execute("DELETE FROM attempts WHERE email = ?", (email,))
    return int(row[0])
