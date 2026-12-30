
import sqlite3
from pathlib import Path

DATABASE_NAME = str(Path(__file__).resolve().parent.parent / "examguard.db")


def get_connection():
    connection = sqlite3.connect(DATABASE_NAME)
    connection.row_factory = sqlite3.Row
    return connection


def create_tables():
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS candidates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            status TEXT DEFAULT 'registered'
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS exam_attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            candidate_id INTEGER NOT NULL,
            score INTEGER NOT NULL,
            total_questions INTEGER NOT NULL,
            percentage REAL NOT NULL,
            submitted_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (candidate_id) REFERENCES candidates(id)
        )
    """)
    existing_columns = {
        row["name"] for row in cursor.execute("PRAGMA table_info(exam_attempts)").fetchall()
    }
    if "violations" not in existing_columns:
        cursor.execute(
            "ALTER TABLE exam_attempts ADD COLUMN violations INTEGER NOT NULL DEFAULT 0"
        )

    connection.commit()
    connection.close()


def get_database():
    connection = get_connection()
    return connection
