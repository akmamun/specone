"""The tables of the shop."""

import sqlite3

TABLES = """
CREATE TABLE IF NOT EXISTS customers (
    id INTEGER PRIMARY KEY, email TEXT NOT NULL UNIQUE, password TEXT NOT NULL,
    street TEXT NOT NULL DEFAULT '', city TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS attempts (
    email TEXT NOT NULL, address TEXT NOT NULL, at REAL NOT NULL);
CREATE INDEX IF NOT EXISTS attempts_by_address ON attempts (address, email);
CREATE TABLE IF NOT EXISTS sessions (
    id_hash TEXT PRIMARY KEY, customer_id INTEGER NOT NULL,
    form_token TEXT NOT NULL, expires_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS reset_codes (
    code_hash TEXT PRIMARY KEY, customer_id INTEGER NOT NULL UNIQUE, expires_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS products (id INTEGER PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL, total INTEGER NOT NULL);
"""


def create_tables(conn: sqlite3.Connection) -> None:
    """Creates the tables that are missing."""
    conn.executescript(TABLES)
