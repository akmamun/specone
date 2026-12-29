"""Password storage and sign-in for shop customers."""

import hashlib
import hmac
import logging
import sqlite3
import time
from secrets import token_bytes

logger = logging.getLogger("signin")
MAX_ATTEMPTS = 10  # one address on one account
MAX_PER_ADDRESS = 50  # one address on all accounts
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


def sign_in(conn: sqlite3.Connection, email: str, password: str, address: str) -> int | None:
    """Returns the customer's ID, or None for a wrong login or too many tries.

    The address is the client's, taken from the connection.
    """
    if len(password) > MAX_LENGTH or len(email) > 254:
        return None
    email, now = email.strip().lower(), time.time()
    with conn:
        conn.execute("DELETE FROM attempts WHERE at < ?", (now - WINDOW_SECONDS,))
        conn.execute("INSERT INTO attempts VALUES (?, ?, ?)", (email, address, now))
        here, everywhere = conn.execute(
            "SELECT COALESCE(SUM(email = ?), 0), COUNT(*) FROM attempts WHERE address = ?",
            (email, address),
        ).fetchone()
    if here > MAX_ATTEMPTS or everywhere > MAX_PER_ADDRESS:
        logger.warning("sign-in paused for address %r", address)
        return None
    row = conn.execute("SELECT id, password FROM customers WHERE email = ?", (email,)).fetchone()
    # An unknown email takes as long as a wrong password.
    if not _matches(password, row[1] if row else NO_CUSTOMER) or row is None:
        logger.warning(
            "failed sign-in for customer %s from %r", row[0] if row else "unknown", address
        )
        return None
    with conn:
        conn.execute("DELETE FROM attempts WHERE email = ? AND address = ?", (email, address))
    return int(row[0])
