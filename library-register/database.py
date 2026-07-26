"""
database.py
Sets up the SQLite database for the Library Book Circulation Register
and seeds it with a sample dataset of 20 issue records.

Run directly to (re)create library.db from scratch:
    python database.py
"""

import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "library.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS issues (
    issue_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id       TEXT    NOT NULL,
    title         TEXT    NOT NULL,
    member_name   TEXT,                 -- nullable on purpose: awkward case #1 (missing value)
    issue_date    TEXT    NOT NULL,     -- ISO format YYYY-MM-DD
    due_date      TEXT    NOT NULL,     -- ISO format YYYY-MM-DD
    return_date   TEXT                  -- NULL while still out
);
"""

# 20 sample records.
# Awkward cases deliberately included (see README for where each one is and why):
#   1. Missing value      -> record 7 has member_name = NULL
#   2. Unusually old date  -> record 13 was issued in 1998
#   3. Duplicate name      -> "Ravi Kumar" appears on records 1 and 9 (two different books)
# Loan period assumed: 14 days from issue_date to due_date (stated as an assumption in README).
SEED_RECORDS = [
    # (book_id, title, member_name, issue_date, due_date, return_date)
    ("BK-101", "The Alchemist",                 "Ravi Kumar",     "2026-06-01", "2026-06-15", "2026-06-14"),
    ("BK-102", "Wings of Fire",                  "Anjali Devi",    "2026-06-03", "2026-06-17", None),
    ("BK-103", "Sapiens",                        "Meera Nair",     "2026-06-05", "2026-06-19", "2026-06-20"),
    ("BK-104", "The Hobbit",                     "Suresh Babu",    "2026-06-08", "2026-06-22", None),
    ("BK-105", "Introduction to Algorithms",     "Divya Prakash",  "2026-06-10", "2026-06-24", "2026-06-23"),
    ("BK-106", "A Brief History of Time",        "Karthik Raja",   "2026-06-12", "2026-06-26", None),
    ("BK-107", "1984",                           None,             "2026-06-14", "2026-06-28", None),  # awkward: missing member_name
    ("BK-108", "The Silent Patient",             "Pooja Iyer",     "2026-06-15", "2026-06-29", "2026-06-27"),
    ("BK-109", "Freakonomics",                   "Ravi Kumar",     "2026-06-18", "2026-07-02", None),  # duplicate name (see BK-101)
    ("BK-110", "Atomic Habits",                  "Nisha Reddy",    "2026-06-20", "2026-07-04", "2026-07-01"),
    ("BK-111", "The Kite Runner",                "Arjun Menon",    "2026-06-22", "2026-07-06", None),
    ("BK-112", "Clean Code",                     "Vikram Sethi",   "2026-06-25", "2026-07-09", None),
    ("BK-113", "Malgudi Days",                   "Lakshmi Rao",    "1998-03-14", "1998-03-28", "1998-04-02"),  # awkward: unusually old date
    ("BK-114", "The Da Vinci Code",               "Farhan Ali",     "2026-06-28", "2026-07-12", None),
    ("BK-115", "Thinking, Fast and Slow",         "Sneha Kapoor",   "2026-07-01", "2026-07-15", None),
    ("BK-116", "Harry Potter and the Goblet of Fire", "Rohit Sharma", "2026-07-03", "2026-07-17", "2026-07-16"),
    ("BK-117", "The Immortals of Meluha",         "Deepa Krishnan", "2026-07-05", "2026-07-19", None),
    ("BK-118", "Zero to One",                     "Aditya Verma",   "2026-07-10", "2026-07-24", None),
    ("BK-119", "The Google Story",                "Priya Menon",    "2026-07-14", "2026-07-28", None),
    ("BK-120", "Rich Dad Poor Dad",                "Manoj Tiwari",   "2026-07-18", "2026-08-01", None),
]


def init_db(reset: bool = False):
    """Create the database and table. If reset=True, drop and reseed everything."""
    if reset and os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    conn = sqlite3.connect(DB_PATH)
    conn.execute(SCHEMA)

    count = conn.execute("SELECT COUNT(*) FROM issues").fetchone()[0]
    if count == 0:
        conn.executemany(
            """INSERT INTO issues (book_id, title, member_name, issue_date, due_date, return_date)
               VALUES (?, ?, ?, ?, ?, ?)""",
            SEED_RECORDS,
        )
        conn.commit()

    conn.close()


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


if __name__ == "__main__":
    init_db(reset=True)
    print(f"Database created at {DB_PATH} with {len(SEED_RECORDS)} seed records.")
