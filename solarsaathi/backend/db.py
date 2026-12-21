"""SQLite persistence with safe idempotent migrations and per-user data isolation."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import DB_PATH

GUEST_UID = "local-guest"


def _connect(db_path: Path = DB_PATH) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _ensure_column(conn: sqlite3.Connection, table: str, column: str, definition: str) -> None:
    cols = {r[1] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    if column not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def init_db(db_path: Path = DB_PATH) -> None:
    with _connect(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS request_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                method TEXT NOT NULL,
                path TEXT NOT NULL,
                status_code INTEGER NOT NULL,
                duration_ms REAL NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS error_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                path TEXT NOT NULL,
                error_type TEXT NOT NULL,
                message TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS copilot_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                mode TEXT,
                owner_uid TEXT NOT NULL DEFAULT 'local-guest',
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS copilot_sessions_meta (
                session_id TEXT NOT NULL,
                owner_uid TEXT NOT NULL,
                title TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                PRIMARY KEY (session_id, owner_uid)
            );
            CREATE TABLE IF NOT EXISTS copilot_feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_uid TEXT NOT NULL,
                session_id TEXT NOT NULL,
                message_index INTEGER NOT NULL,
                rating TEXT NOT NULL,
                note TEXT,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS saved_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                report_type TEXT NOT NULL,
                title TEXT NOT NULL,
                summary_json TEXT NOT NULL,
                html_content TEXT NOT NULL,
                owner_uid TEXT NOT NULL DEFAULT 'local-guest',
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS saved_scenarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                result_json TEXT NOT NULL,
                owner_uid TEXT NOT NULL DEFAULT 'local-guest',
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS household_assessments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_uid TEXT NOT NULL,
                label TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                result_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS adoption_journeys (
                owner_uid TEXT PRIMARY KEY,
                assessment_json TEXT,
                stages_json TEXT NOT NULL,
                readiness_pct REAL NOT NULL DEFAULT 0.0,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS policy_registry (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                policy_key TEXT NOT NULL,
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                publisher TEXT NOT NULL,
                source_url TEXT NOT NULL,
                region TEXT NOT NULL DEFAULT 'Odisha',
                consumer_category TEXT NOT NULL DEFAULT 'Residential',
                value_json TEXT NOT NULL,
                units TEXT NOT NULL DEFAULT '',
                effective_from TEXT NOT NULL,
                effective_until TEXT,
                publication_date TEXT,
                last_verified TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'verified',
                version INTEGER NOT NULL DEFAULT 1,
                doc_ref TEXT,
                source_type TEXT NOT NULL DEFAULT 'portal_homepage',
                verification_status TEXT NOT NULL DEFAULT 'portal_reference_only',
                page_ref TEXT,
                reviewed_by TEXT,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS policy_audit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                policy_id INTEGER NOT NULL,
                policy_key TEXT NOT NULL,
                action TEXT NOT NULL,
                actor TEXT NOT NULL,
                detail TEXT,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS knowledge_submissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                summary TEXT NOT NULL,
                source_url TEXT NOT NULL,
                publisher TEXT NOT NULL,
                submitted_by TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                reviewed_by TEXT,
                created_at TEXT NOT NULL
            );
            """
        )
        # Safe idempotent upgrades for existing databases created prior to multi-user isolation
        _ensure_column(conn, "copilot_messages", "owner_uid", "TEXT NOT NULL DEFAULT 'local-guest'")
        _ensure_column(conn, "saved_reports", "owner_uid", "TEXT NOT NULL DEFAULT 'local-guest'")
        _ensure_column(conn, "saved_scenarios", "owner_uid", "TEXT NOT NULL DEFAULT 'local-guest'")
        _ensure_column(conn, "policy_registry", "source_type", "TEXT NOT NULL DEFAULT 'portal_homepage'")
        _ensure_column(conn, "policy_registry", "verification_status", "TEXT NOT NULL DEFAULT 'portal_reference_only'")
        _ensure_column(conn, "policy_registry", "page_ref", "TEXT")
        conn.executescript(
            """
            CREATE INDEX IF NOT EXISTS idx_copilot_owner_session ON copilot_messages(owner_uid, session_id);
            CREATE INDEX IF NOT EXISTS idx_reports_owner ON saved_reports(owner_uid, id DESC);
            CREATE INDEX IF NOT EXISTS idx_scenarios_owner ON saved_scenarios(owner_uid, id DESC);
            CREATE INDEX IF NOT EXISTS idx_assessments_owner ON household_assessments(owner_uid, id DESC);
            CREATE INDEX IF NOT EXISTS idx_policy_key ON policy_registry(policy_key, status);
            """
        )


def log_request(method: str, path: str, status_code: int, duration_ms: float) -> None:
    try:
        with _connect() as conn:
            conn.execute(
                "INSERT INTO request_logs (method, path, status_code, duration_ms, created_at) VALUES (?, ?, ?, ?, ?)",
                (method, path, int(status_code), round(float(duration_ms), 2), _now()),
            )
    except Exception:
        pass


def log_error(path: str, error_type: str, message: str) -> None:
    try:
        with _connect() as conn:
            conn.execute(
                "INSERT INTO error_logs (path, error_type, message, created_at) VALUES (?, ?, ?, ?)",
                (path, error_type, message[:800], _now()),
            )
    except Exception:
        pass


# --- Copilot (User-Isolated) ---
def save_copilot_message(session_id: str, role: str, content: str, mode: str | None = None, owner_uid: str = GUEST_UID) -> None:
    with _connect() as conn:
        conn.execute(
            "INSERT INTO copilot_messages (session_id, role, content, mode, owner_uid, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (session_id, role, content, mode, owner_uid, _now()),
        )


def get_copilot_history(session_id: str, owner_uid: str = GUEST_UID, limit: int = 40) -> list[dict[str, Any]]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT id, session_id, role, content, mode, created_at FROM copilot_messages "
            "WHERE session_id = ? AND owner_uid = ? ORDER BY id ASC LIMIT ?",
            (session_id, owner_uid, limit),
        ).fetchall()
    return [dict(r) for r in rows]


def clear_copilot_history(session_id: str, owner_uid: str = GUEST_UID) -> None:
    with _connect() as conn:
        conn.execute("DELETE FROM copilot_messages WHERE session_id = ? AND owner_uid = ?", (session_id, owner_uid))
        conn.execute("DELETE FROM copilot_sessions_meta WHERE session_id = ? AND owner_uid = ?", (session_id, owner_uid))


def rename_copilot_session(session_id: str, title: str, owner_uid: str = GUEST_UID) -> None:
    with _connect() as conn:
        conn.execute(
            "INSERT INTO copilot_sessions_meta (session_id, owner_uid, title, updated_at) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(session_id, owner_uid) DO UPDATE SET title = excluded.title, updated_at = excluded.updated_at",
            (session_id, owner_uid, title.strip()[:80], _now()),
        )


def list_copilot_sessions(owner_uid: str = GUEST_UID, limit: int = 30) -> list[dict[str, Any]]:
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT
                m1.session_id,
                COUNT(*) AS message_count,
                MIN(m1.created_at) AS created_at,
                MAX(m1.created_at) AS updated_at,
                meta.title AS custom_title,
                (
                    SELECT content FROM copilot_messages m2
                    WHERE m2.session_id = m1.session_id AND m2.owner_uid = m1.owner_uid AND m2.role = 'user'
                    ORDER BY m2.id ASC LIMIT 1
                ) AS first_user_msg
            FROM copilot_messages m1
            LEFT JOIN copilot_sessions_meta meta
              ON meta.session_id = m1.session_id AND meta.owner_uid = m1.owner_uid
            WHERE m1.owner_uid = ?
            GROUP BY m1.session_id
            ORDER BY MAX(m1.id) DESC
            LIMIT ?
            """,
            (owner_uid, limit),
        ).fetchall()
    sessions = []
    for r in rows:
        title = (r["custom_title"] or r["first_user_msg"] or r["session_id"]).strip()
        if len(title) > 58:
            title = title[:55].rstrip() + "..."
        sessions.append({
            "session_id": r["session_id"],
            "title": title,
            "message_count": int(r["message_count"]),
            "created_at": r["created_at"],
            "updated_at": r["updated_at"],
        })
    return sessions


def save_copilot_feedback(owner_uid: str, session_id: str, message_index: int, rating: str, note: str = "") -> int:
    with _connect() as conn:
        cur = conn.execute(
            "INSERT INTO copilot_feedback (owner_uid, session_id, message_index, rating, note, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (owner_uid, session_id, int(message_index), rating, note[:400], _now()),
        )
        return int(cur.lastrowid)


# --- Scenarios (User-Isolated) ---
def save_scenario(name: str, payload: dict[str, Any], result: dict[str, Any], owner_uid: str = GUEST_UID) -> int:
    with _connect() as conn:
        cur = conn.execute(
            "INSERT INTO saved_scenarios (name, payload_json, result_json, owner_uid, created_at) VALUES (?, ?, ?, ?, ?)",
            (name[:80], json.dumps(payload), json.dumps(result), owner_uid, _now()),
        )
        return int(cur.lastrowid)


def list_scenarios(owner_uid: str = GUEST_UID, limit: int = 30) -> list[dict[str, Any]]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT id, name, payload_json, result_json, created_at FROM saved_scenarios "
            "WHERE owner_uid = ? ORDER BY id DESC LIMIT ?",
            (owner_uid, limit),
        ).fetchall()
    return [
        {
            "id": int(r["id"]),
            "name": r["name"],
            "payload": json.loads(r["payload_json"]),
            "result": json.loads(r["result_json"]),
            "created_at": r["created_at"],
        }
        for r in rows
    ]


def delete_scenario(scenario_id: int, owner_uid: str = GUEST_UID) -> bool:
    with _connect() as conn:
        cur = conn.execute("DELETE FROM saved_scenarios WHERE id = ? AND owner_uid = ?", (scenario_id, owner_uid))
        return cur.rowcount > 0


# --- Household Assessments (User-Isolated) ---
def save_assessment(owner_uid: str, label: str, payload: dict[str, Any], result: dict[str, Any]) -> int:
    with _connect() as conn:
        cur = conn.execute(
            "INSERT INTO household_assessments (owner_uid, label, payload_json, result_json, created_at) VALUES (?, ?, ?, ?, ?)",
            (owner_uid, label[:100], json.dumps(payload), json.dumps(result), _now()),
        )
        return int(cur.lastrowid)


def list_assessments(owner_uid: str, limit: int = 20) -> list[dict[str, Any]]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT id, label, payload_json, result_json, created_at FROM household_assessments "
            "WHERE owner_uid = ? ORDER BY id DESC LIMIT ?",
            (owner_uid, limit),
        ).fetchall()
    return [
        {
            "id": int(r["id"]),
            "label": r["label"],
            "payload": json.loads(r["payload_json"]),
            "result": json.loads(r["result_json"]),
            "created_at": r["created_at"],
        }
        for r in rows
    ]


# --- Reports (User-Isolated) ---
def save_report(report_type: str, title: str, summary: dict[str, Any], html_content: str, owner_uid: str = GUEST_UID) -> int:
    with _connect() as conn:
        cur = conn.execute(
            "INSERT INTO saved_reports (report_type, title, summary_json, html_content, owner_uid, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (report_type, title, json.dumps(summary), html_content, owner_uid, _now()),
        )
        return int(cur.lastrowid)


def list_reports(owner_uid: str = GUEST_UID, limit: int = 30) -> list[dict[str, Any]]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT id, report_type, title, summary_json, created_at FROM saved_reports "
            "WHERE owner_uid = ? ORDER BY id DESC LIMIT ?",
            (owner_uid, limit),
        ).fetchall()
    result = []
    for r in rows:
        d = dict(r)
        d["summary"] = json.loads(d.pop("summary_json"))
        result.append(d)
    return result


def get_report(report_id: int, owner_uid: str = GUEST_UID) -> dict[str, Any] | None:
    with _connect() as conn:
        row = conn.execute(
            "SELECT id, report_type, title, summary_json, html_content, owner_uid, created_at "
            "FROM saved_reports WHERE id = ? AND owner_uid = ?",
            (report_id, owner_uid),
        ).fetchone()
    if not row:
        return None
    d = dict(row)
    d["summary"] = json.loads(d.pop("summary_json"))
    return d


# --- Adoption Journeys (User-Isolated) ---
def get_adoption_journey_row(owner_uid: str) -> dict[str, Any] | None:
    with _connect() as conn:
        row = conn.execute(
            "SELECT owner_uid, assessment_json, stages_json, readiness_pct, updated_at FROM adoption_journeys WHERE owner_uid = ?",
            (owner_uid,),
        ).fetchone()
    if not row:
        return None
    return {
        "owner_uid": row["owner_uid"],
        "assessment": json.loads(row["assessment_json"]) if row["assessment_json"] else None,
        "stages": json.loads(row["stages_json"]),
        "readiness_pct": float(row["readiness_pct"]),
        "updated_at": row["updated_at"],
    }


def upsert_adoption_journey(owner_uid: str, assessment: dict[str, Any] | None, stages: list[dict[str, Any]], readiness_pct: float) -> dict[str, Any]:
    now = _now()
    with _connect() as conn:
        conn.execute(
            "INSERT INTO adoption_journeys (owner_uid, assessment_json, stages_json, readiness_pct, updated_at) "
            "VALUES (?, ?, ?, ?, ?) "
            "ON CONFLICT(owner_uid) DO UPDATE SET assessment_json=excluded.assessment_json, "
            "stages_json=excluded.stages_json, readiness_pct=excluded.readiness_pct, updated_at=excluded.updated_at",
            (owner_uid, json.dumps(assessment) if assessment else None, json.dumps(stages), round(readiness_pct, 1), now),
        )
    return {"owner_uid": owner_uid, "assessment": assessment, "stages": stages, "readiness_pct": round(readiness_pct, 1), "updated_at": now}


# --- Knowledge Submissions (Admin-approved workflow) ---
def list_knowledge_submissions() -> list[dict[str, Any]]:
    with _connect() as conn:
        rows = conn.execute("SELECT * FROM knowledge_submissions ORDER BY id DESC LIMIT 50").fetchall()
    return [dict(r) for r in rows]


def create_knowledge_submission(title: str, category: str, summary: str, source_url: str, publisher: str, submitted_by: str) -> int:
    with _connect() as conn:
        cur = conn.execute(
            "INSERT INTO knowledge_submissions (title, category, summary, source_url, publisher, submitted_by, status, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, 'pending', ?)",
            (title[:160], category[:60], summary[:800], source_url[:300], publisher[:120], submitted_by[:100], _now()),
        )
        return int(cur.lastrowid)


def review_knowledge_submission(sub_id: int, status: str, reviewer: str) -> bool:
    with _connect() as conn:
        cur = conn.execute(
            "UPDATE knowledge_submissions SET status = ?, reviewed_by = ? WHERE id = ?",
            (status, reviewer[:100], sub_id),
        )
        return cur.rowcount > 0


def get_logs_summary(limit: int = 40) -> dict[str, Any]:
    with _connect() as conn:
        req_count = conn.execute("SELECT COUNT(*) FROM request_logs").fetchone()[0]
        err_count = conn.execute("SELECT COUNT(*) FROM error_logs").fetchone()[0]
        rep_count = conn.execute("SELECT COUNT(*) FROM saved_reports").fetchone()[0]
        msg_count = conn.execute("SELECT COUNT(*) FROM copilot_messages").fetchone()[0]
        avg_ms = conn.execute("SELECT COALESCE(AVG(duration_ms), 0) FROM request_logs").fetchone()[0]
        recent_reqs = [
            dict(r)
            for r in conn.execute(
                "SELECT id, method, path, status_code, duration_ms, created_at "
                "FROM request_logs ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        ]
        recent_errs = [
            dict(r)
            for r in conn.execute(
                "SELECT id, path, error_type, message, created_at "
                "FROM error_logs ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        ]
    return {
        "counts": {
            "requests": int(req_count),
            "errors": int(err_count),
            "reports": int(rep_count),
            "copilot_messages": int(msg_count),
            "avg_latency_ms": round(float(avg_ms), 1),
        },
        "recent_requests": recent_reqs,
        "recent_errors": recent_errs,
    }
