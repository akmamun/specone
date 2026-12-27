"""Payouts to sellers."""

import sqlite3

DB = sqlite3.connect("payouts.db", isolation_level=None)


def pay_out(seller_id: int, amount: int) -> bool:
    """Takes the amount from the seller's balance when it has enough."""
    if amount <= 0:
        return False
    cur = DB.execute(
        "UPDATE sellers SET balance = balance - ? WHERE id = ? AND balance >= ?",
        (amount, seller_id, amount),
    )
    return cur.rowcount == 1
