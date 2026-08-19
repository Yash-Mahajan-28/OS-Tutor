import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from config import DATABASE_NAME, RESPONSE_VERSION


BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / DATABASE_NAME


def get_connection() -> sqlite3.Connection:
    connection = sqlite3.connect(
        DATABASE_PATH,
        check_same_thread=False
    )

    connection.row_factory = sqlite3.Row

    return connection


def initialize_database() -> None:
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS interactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                question TEXT NOT NULL,
                topic TEXT NOT NULL,
                intent TEXT NOT NULL,
                response TEXT NOT NULL,
                response_time REAL NOT NULL,
                blocked INTEGER NOT NULL,
                response_version TEXT NOT NULL
            )
            """
        )

        connection.commit()

    finally:
        connection.close()


def log_interaction(
    question: str,
    topic: str,
    intent: str,
    response: str,
    response_time: float,
    blocked: bool
) -> None:

    initialize_database()

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO interactions (
                timestamp,
                question,
                topic,
                intent,
                response,
                response_time,
                blocked,
                response_version
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                datetime.now().isoformat(timespec="seconds"),
                question,
                topic,
                intent,
                response,
                response_time,
                int(blocked),
                RESPONSE_VERSION
            )
        )

        connection.commit()

    finally:
        connection.close()


def get_recent_interactions(
    limit: int = 50
) -> List[Dict[str, Any]]:

    initialize_database()

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                id,
                timestamp,
                question,
                topic,
                intent,
                response,
                response_time,
                blocked,
                response_version
            FROM interactions
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,)
        )

        rows = cursor.fetchall()

        return [dict(row) for row in rows]

    finally:
        connection.close()


def get_interaction_count() -> int:
    initialize_database()

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            "SELECT COUNT(*) AS count FROM interactions"
        )

        result = cursor.fetchone()

        return int(result["count"])

    finally:
        connection.close()


def get_blocked_count() -> int:
    initialize_database()

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT COUNT(*) AS count
            FROM interactions
            WHERE blocked = 1
            """
        )

        result = cursor.fetchone()

        return int(result["count"])

    finally:
        connection.close()

        
def clear_interactions() -> None:
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("DELETE FROM interactions")
        connection.commit()
    finally:
        connection.close()

