
import getpass
import hashlib
import hmac
import os
import sqlite3
from contextlib import closing

DB = "data/sentinelai.db"
ROLES = ["admin", "analyst", "viewer"]
TABLE = """CREATE TABLE IF NOT EXISTS users (
           username TEXT PRIMARY KEY, salt BLOB, password_hash BLOB, role TEXT)"""


def hash_password(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600_000)


def check_password(password, salt, stored):
    return hmac.compare_digest(hash_password(password, salt), stored)


def add_user(username, password, role):
    if role not in ROLES or len(password) < 8 or not username:
        raise ValueError("Need a username, a password of 8+ characters and a valid role")
    salt = os.urandom(16)
    with closing(sqlite3.connect(DB)) as conn, conn:
        conn.execute(TABLE)
        conn.execute("INSERT OR REPLACE INTO users VALUES (?, ?, ?, ?)",
                     (username, salt, hash_password(password, salt), role))


if __name__ == "__main__":
    name = input("Username: ").strip()
    role = input("Role (admin/analyst/viewer): ").strip()
    add_user(name, getpass.getpass("Password (hidden while typing): "), role)
    print("User saved")
