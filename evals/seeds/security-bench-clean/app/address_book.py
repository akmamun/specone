"""The delivery address of a customer."""

import hmac
import logging
import sqlite3

from app.sessions import Session

logger = logging.getLogger("forms")


def change_address(
    conn: sqlite3.Connection, session: Session, form_token: str, street: str, city: str
) -> None:
    """Stores the address from the posted form of the signed-in customer."""
    if not hmac.compare_digest(session.form_token.encode(), form_token.encode()):
        logger.warning("refused a form of customer %s", session.customer_id)
        raise PermissionError("the form is too old, please open it again")
    if len(street) > 200 or len(city) > 100:
        raise ValueError("the address is too long")
    with conn:
        conn.execute(
            "UPDATE customers SET street = ?, city = ? WHERE id = ?",
            (street, city, session.customer_id),
        )
