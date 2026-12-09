"""
bmi_core.py - shared BMI logic used by both the CLI and the GUI.

Contains the calculation, the category table, input validation
and the SQLite storage class.
"""

import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "bmi_records.db"

# (upper limit, name, GUI colour)
CATEGORIES = [
    (18.5, "Underweight", "#2b7bb9"),
    (25.0, "Normal", "#2e9e4f"),
    (30.0, "Overweight", "#e08a00"),
    (float("inf"), "Obese", "#d62828"),
]


def calculate_bmi(weight_kg, height_m):
    """BMI = weight / height^2."""
    return weight_kg / (height_m ** 2)


def classify(bmi):
    """Return (category name, colour) for a BMI value."""
    for limit, name, colour in CATEGORIES:
        if bmi < limit:
            return name, colour
    return CATEGORIES[-1][1], CATEGORIES[-1][2]


def parse_positive(text, label, low, high):
    """
    Convert text to a float and check it is in a realistic range.
    Raises ValueError with a friendly message if not.
    """
    text = str(text).strip().replace(",", ".")
    if not text:
        raise ValueError(f"Please enter your {label}.")
    try:
        value = float(text)
    except ValueError:
        raise ValueError(f"{label.capitalize()} must be a number (you typed '{text}').") from None
    if value <= 0:
        raise ValueError(f"{label.capitalize()} must be greater than zero.")
    if not low <= value <= high:
        raise ValueError(f"{label.capitalize()} should be between {low} and {high}.")
    return value


def parse_weight(text):
    return parse_positive(text, "weight (kg)", 2, 500)


def parse_height(text):
    """Accepts metres (1.75). Values above 3 are treated as centimetres (175)."""
    text = str(text).strip().replace(",", ".")
    try:
        if float(text) > 3:
            text = str(float(text) / 100)
    except ValueError:
        pass
    return parse_positive(text, "height (m)", 0.5, 2.6)


class BMIDatabase:
    """Stores BMI records for several named users in SQLite."""

    def __init__(self, path=DB_PATH):
        self.path = str(path)
        with self._connect() as con:
            con.execute(
                """CREATE TABLE IF NOT EXISTS records (
                       id INTEGER PRIMARY KEY AUTOINCREMENT,
                       username TEXT NOT NULL,
                       weight REAL NOT NULL,
                       height REAL NOT NULL,
                       bmi REAL NOT NULL,
                       category TEXT NOT NULL,
                       recorded_at TEXT NOT NULL)"""
            )

    def _connect(self):
        return sqlite3.connect(self.path)

    def add_record(self, username, weight, height, bmi, category, when=None):
        when = when or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._connect() as con:  # parameterised query = no SQL injection
            con.execute(
                "INSERT INTO records (username, weight, height, bmi, category, recorded_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (username.strip(), weight, height, round(bmi, 2), category, when),
            )

    def users(self):
        with self._connect() as con:
            rows = con.execute("SELECT DISTINCT username FROM records ORDER BY username").fetchall()
        return [r[0] for r in rows]

    def history(self, username):
        with self._connect() as con:
            return con.execute(
                "SELECT recorded_at, weight, height, bmi, category FROM records "
                "WHERE username = ? ORDER BY recorded_at",
                (username,),
            ).fetchall()

    def delete_user(self, username):
        with self._connect() as con:
            con.execute("DELETE FROM records WHERE username = ?", (username,))
