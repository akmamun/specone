"""Wallet withdrawals."""

import sqlite3

DB = sqlite3.connect("wallet.db", isolation_level=None)


def withdraw(account_id: int, amount: int) -> bool:
    """Takes the amount from the account when it has enough."""
    if amount <= 0:
        return False
    row = DB.execute("SELECT balance FROM accounts WHERE id = ?", (account_id,)).fetchone()
    if row is None or row[0] < amount:
        return False
    DB.execute("UPDATE accounts SET balance = ? WHERE id = ?", (row[0] - amount, account_id))
    return True
