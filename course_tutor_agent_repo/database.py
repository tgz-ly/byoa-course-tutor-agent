"""SQLite storage for learning profiles and agent observations."""
from __future__ import annotations

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "data" / "agent.db"


def get_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS learning_profile (
                username TEXT NOT NULL,
                course_type TEXT NOT NULL,
                weakness_summary TEXT NOT NULL DEFAULT '',
                learning_strategy TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
                PRIMARY KEY (username, course_type)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS learning_event (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                course_type TEXT NOT NULL,
                observation TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
            )
            """
        )


def seed_demo_data() -> None:
    init_db()
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO learning_profile(username, course_type, weakness_summary, learning_strategy)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(username, course_type) DO UPDATE SET
                weakness_summary=excluded.weakness_summary,
                learning_strategy=excluded.learning_strategy,
                updated_at=datetime('now', 'localtime')
            """,
            (
                "liyuan",
                "os",
                "容易混淆进程与线程；英文术语 Process、Thread 不够熟悉。",
                "先做概念对比，再给考试标准答法，并补充英文关键词。",
            ),
        )
