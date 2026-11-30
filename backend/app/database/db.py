"""SQLite database management for JanVoice sessions, turns, and grievances."""

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Generator, Optional

from app.config import settings


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def init_db(db_path: Optional[str] = None) -> None:
    """Initialize SQLite tables if they do not exist."""
    path = Path(db_path or settings.database_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(str(path)) as conn:
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS sessions (
                session_id TEXT PRIMARY KEY,
                language TEXT NOT NULL,
                state TEXT NOT NULL,
                draft_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS conversation_turns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL,
                message TEXT NOT NULL,
                state TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS grievances (
                reference_id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL,
                language TEXT NOT NULL,
                complaint TEXT NOT NULL,
                category TEXT NOT NULL,
                state TEXT NOT NULL,
                district TEXT NOT NULL,
                village TEXT NOT NULL,
                citizen_name TEXT,
                department TEXT,
                contact_number TEXT,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )
        conn.commit()


@contextmanager
def get_db_connection(db_path: Optional[str] = None) -> Generator[sqlite3.Connection, None, None]:
    """Yield a SQLite connection with row_factory enabled."""
    path = db_path or settings.database_path
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def check_db_health(db_path: Optional[str] = None) -> bool:
    """Verify SQLite database is reachable."""
    try:
        with get_db_connection(db_path) as conn:
            conn.execute("SELECT 1;").fetchone()
        return True
    except sqlite3.Error:
        return False


def save_session(
    session_id: str,
    language: str,
    state: str,
    draft: Dict[str, Any],
    db_path: Optional[str] = None,
) -> None:
    """Insert or update a conversation session."""
    now = _utc_now_iso()
    draft_json = json.dumps(draft, ensure_ascii=False)
    with get_db_connection(db_path) as conn:
        existing = conn.execute(
            "SELECT session_id FROM sessions WHERE session_id = ?;",
            (session_id,),
        ).fetchone()
        if existing:
            conn.execute(
                """
                UPDATE sessions
                SET language = ?, state = ?, draft_json = ?, updated_at = ?
                WHERE session_id = ?;
                """,
                (language, state, draft_json, now, session_id),
            )
        else:
            conn.execute(
                """
                INSERT INTO sessions (session_id, language, state, draft_json, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?);
                """,
                (session_id, language, state, draft_json, now, now),
            )
        conn.commit()


def get_session(session_id: str, db_path: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Retrieve a conversation session by ID."""
    with get_db_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM sessions WHERE session_id = ?;",
            (session_id,),
        ).fetchone()
        if not row:
            return None
        return {
            "session_id": row["session_id"],
            "language": row["language"],
            "state": row["state"],
            "draft": json.loads(row["draft_json"]),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }


def add_conversation_turn(
    session_id: str,
    role: str,
    message: str,
    state: str,
    db_path: Optional[str] = None,
) -> None:
    """Record a single conversation turn."""
    now = _utc_now_iso()
    with get_db_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO conversation_turns (session_id, role, message, state, created_at)
            VALUES (?, ?, ?, ?, ?);
            """,
            (session_id, role, message, state, now),
        )
        conn.commit()


def insert_grievance(grievance: Dict[str, Any], db_path: Optional[str] = None) -> Dict[str, Any]:
    """Persist a confirmed grievance in the local demonstration database."""
    now = _utc_now_iso()
    record = {
        "reference_id": grievance["reference_id"],
        "session_id": grievance["session_id"],
        "language": grievance["language"],
        "complaint": grievance["complaint"],
        "category": grievance["category"],
        "state": grievance["state"],
        "district": grievance["district"],
        "village": grievance["village"],
        "citizen_name": grievance.get("citizen_name"),
        "department": grievance.get("department"),
        "contact_number": grievance.get("contact_number"),
        "status": "SAVED_LOCAL_DEMO",
        "created_at": now,
    }
    with get_db_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO grievances (
                reference_id, session_id, language, complaint, category,
                state, district, village, citizen_name, department,
                contact_number, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                record["reference_id"],
                record["session_id"],
                record["language"],
                record["complaint"],
                record["category"],
                record["state"],
                record["district"],
                record["village"],
                record["citizen_name"],
                record["department"],
                record["contact_number"],
                record["status"],
                record["created_at"],
            ),
        )
        conn.commit()
    return record


def get_grievance_by_reference(
    reference_id: str, db_path: Optional[str] = None
) -> Optional[Dict[str, Any]]:
    """Fetch a confirmed grievance by its JanVoice reference ID."""
    with get_db_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM grievances WHERE reference_id = ?;",
            (reference_id.strip().upper(),),
        ).fetchone()
        return dict(row) if row else None
