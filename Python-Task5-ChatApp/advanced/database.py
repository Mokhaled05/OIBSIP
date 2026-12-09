"""
database.py - SQLite storage for users, rooms and message history.
All queries use ? placeholders (protects against SQL injection).
"""

import sqlite3
from datetime import datetime
from pathlib import Path

from werkzeug.security import check_password_hash, generate_password_hash

DB_PATH = Path(__file__).resolve().parent / "chat.db"


def connect(path=None):
    con = sqlite3.connect(str(path or DB_PATH))
    con.row_factory = sqlite3.Row
    return con


def init_db(path=None):
    with connect(path) as con:
        con.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS rooms (
                name TEXT PRIMARY KEY COLLATE NOCASE,
                created_by TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                room TEXT NOT NULL,
                username TEXT NOT NULL,
                body TEXT NOT NULL,
                sent_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_messages_room ON messages(room, id);
            """
        )
        con.execute(
            "INSERT OR IGNORE INTO rooms (name, created_by, created_at) VALUES (?, ?, ?)",
            ("general", "system", _now()),
        )


def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# ------------------------------------------------------------------ users
def create_user(username, password, path=None):
    """Return True if created, False if the username is taken."""
    try:
        with connect(path) as con:
            con.execute(
                "INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)",
                (username, generate_password_hash(password), _now()),
            )
        return True
    except sqlite3.IntegrityError:
        return False


def verify_user(username, password, path=None):
    """Return the stored username (correct case) if the login is valid, else None."""
    with connect(path) as con:
        row = con.execute(
            "SELECT username, password_hash FROM users WHERE username = ?", (username,)
        ).fetchone()
    if row and check_password_hash(row["password_hash"], password):
        return row["username"]
    # run a hash anyway so wrong usernames take as long as wrong passwords
    check_password_hash(generate_password_hash("dummy"), password)
    return None


# ------------------------------------------------------------------ rooms
def list_rooms(path=None):
    with connect(path) as con:
        return [r["name"] for r in con.execute("SELECT name FROM rooms ORDER BY name")]


def create_room(name, creator, path=None):
    with connect(path) as con:
        con.execute(
            "INSERT OR IGNORE INTO rooms (name, created_by, created_at) VALUES (?, ?, ?)",
            (name, creator, _now()),
        )


# --------------------------------------------------------------- messages
def save_message(room, username, body, path=None):
    sent_at = _now()
    with connect(path) as con:
        con.execute(
            "INSERT INTO messages (room, username, body, sent_at) VALUES (?, ?, ?, ?)",
            (room, username, body, sent_at),
        )
    return sent_at


def recent_messages(room, limit=50, path=None):
    with connect(path) as con:
        rows = con.execute(
            "SELECT username, body, sent_at FROM messages WHERE room = ? "
            "ORDER BY id DESC LIMIT ?",
            (room, limit),
        ).fetchall()
    return [dict(r) for r in reversed(rows)]
