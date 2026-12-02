"""
AI Mock Interview Coach - Database Persistence Layer (SQLite3)
ALTA BUILDER 30 - Track B: Day 23 (Users, history and saved results)
"""

import sqlite3
import json
import time
from typing import Dict, Any, List, Optional
from config import DB_PATH

def get_db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False, timeout=15.0)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initializes all tables, indexes, and initial default configuration."""
    conn = get_db()
    cursor = conn.cursor()

    # Sessions table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS sessions (
        id TEXT PRIMARY KEY,
        user_id TEXT DEFAULT 'anonymous',
        role TEXT NOT NULL,
        level TEXT NOT NULL,
        topic TEXT NOT NULL,
        num_questions INTEGER NOT NULL DEFAULT 3,
        current_index INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'active', -- 'active', 'completed', 'abandoned'
        overall_score REAL DEFAULT 0.0,
        verdict TEXT DEFAULT '',
        summary_json TEXT DEFAULT '{}',
        created_at REAL NOT NULL,
        completed_at REAL
    )
    """)

    # Questions table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS questions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id TEXT NOT NULL,
        question_index INTEGER NOT NULL,
        question_text TEXT NOT NULL,
        category TEXT DEFAULT 'Technical',
        difficulty TEXT DEFAULT 'Mid',
        expected_criteria_json TEXT DEFAULT '[]',
        created_at REAL NOT NULL,
        FOREIGN KEY(session_id) REFERENCES sessions(id) ON DELETE CASCADE
    )
    """)

    # Evaluations table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS evaluations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id TEXT NOT NULL,
        question_index INTEGER NOT NULL,
        user_answer TEXT NOT NULL,
        score REAL NOT NULL,
        accuracy_score REAL NOT NULL,
        depth_score REAL NOT NULL,
        comm_score REAL NOT NULL,
        strengths_json TEXT DEFAULT '[]',
        gaps_json TEXT DEFAULT '[]',
        feedback TEXT NOT NULL,
        ideal_answer TEXT NOT NULL,
        created_at REAL NOT NULL,
        FOREIGN KEY(session_id) REFERENCES sessions(id) ON DELETE CASCADE
    )
    """)

    # Usage and Token Cost Logs (Day 27)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS usage_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id TEXT,
        action TEXT NOT NULL,
        model TEXT NOT NULL,
        prompt_tokens INTEGER DEFAULT 0,
        candidate_tokens INTEGER DEFAULT 0,
        latency_ms INTEGER DEFAULT 0,
        created_at REAL NOT NULL
    )
    """)

    # Response Cache Table (Day 27)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS cache_entries (
        cache_key TEXT PRIMARY KEY,
        response_json TEXT NOT NULL,
        created_at REAL NOT NULL,
        expires_at REAL NOT NULL
    )
    """)

    # Indexes for fast lookup
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_questions_session ON questions(session_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_evals_session ON evaluations(session_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_sessions_created ON sessions(created_at DESC)")

    conn.commit()
    conn.close()

def create_session(session_id: str, role: str, level: str, topic: str, num_questions: int = 3, user_id: str = "anonymous") -> Dict[str, Any]:
    conn = get_db()
    now = time.time()
    try:
        conn.execute(
            """
            INSERT INTO sessions (id, user_id, role, level, topic, num_questions, current_index, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, 0, 'active', ?)
            """,
            (session_id, user_id, role, level, topic, num_questions, now)
        )
        conn.commit()
    finally:
        conn.close()
    return get_session(session_id)

def get_session(session_id: str) -> Optional[Dict[str, Any]]:
    conn = get_db()
    row = conn.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
    if not row:
        conn.close()
        return None
    session_dict = dict(row)
    if session_dict.get("summary_json"):
        try:
            session_dict["summary"] = json.loads(session_dict["summary_json"])
        except Exception:
            session_dict["summary"] = {}

    # Get questions
    q_rows = conn.execute("SELECT * FROM questions WHERE session_id = ? ORDER BY question_index ASC", (session_id,)).fetchall()
    session_dict["questions"] = []
    for q in q_rows:
        qd = dict(q)
        try:
            qd["expected_criteria"] = json.loads(qd.get("expected_criteria_json", "[]"))
        except Exception:
            qd["expected_criteria"] = []
        session_dict["questions"].append(qd)

    # Get evaluations
    e_rows = conn.execute("SELECT * FROM evaluations WHERE session_id = ? ORDER BY question_index ASC", (session_id,)).fetchall()
    session_dict["evaluations"] = []
    for e in e_rows:
        ed = dict(e)
        try:
            ed["strengths"] = json.loads(ed.get("strengths_json", "[]"))
            ed["gaps"] = json.loads(ed.get("gaps_json", "[]"))
        except Exception:
            ed["strengths"] = []
            ed["gaps"] = []
        session_dict["evaluations"].append(ed)

    conn.close()
    return session_dict

def save_question(session_id: str, question_index: int, question_text: str, category: str, difficulty: str, criteria: List[str]):
    conn = get_db()
    conn.execute(
        """
        INSERT INTO questions (session_id, question_index, question_text, category, difficulty, expected_criteria_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (session_id, question_index, question_text, category, difficulty, json.dumps(criteria), time.time())
    )
    conn.commit()
    conn.close()

def save_evaluation(
    session_id: str,
    question_index: int,
    user_answer: str,
    score: float,
    accuracy_score: float,
    depth_score: float,
    comm_score: float,
    strengths: List[str],
    gaps: List[str],
    feedback: str,
    ideal_answer: str
):
    conn = get_db()
    conn.execute(
        """
        INSERT INTO evaluations (
            session_id, question_index, user_answer, score,
            accuracy_score, depth_score, comm_score,
            strengths_json, gaps_json, feedback, ideal_answer, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            session_id, question_index, user_answer, score,
            accuracy_score, depth_score, comm_score,
            json.dumps(strengths), json.dumps(gaps), feedback, ideal_answer, time.time()
        )
    )
    # Increment current_index
    conn.execute("UPDATE sessions SET current_index = current_index + 1 WHERE id = ?", (session_id,))
    conn.commit()
    conn.close()

def complete_session(session_id: str, overall_score: float, verdict: str, summary: Dict[str, Any]):
    conn = get_db()
    now = time.time()
    conn.execute(
        """
        UPDATE sessions
        SET status = 'completed',
            overall_score = ?,
            verdict = ?,
            summary_json = ?,
            completed_at = ?
        WHERE id = ?
        """,
        (overall_score, verdict, json.dumps(summary), now, session_id)
    )
    conn.commit()
    conn.close()

def get_history(limit: int = 50) -> List[Dict[str, Any]]:
    conn = get_db()
    rows = conn.execute(
        """
        SELECT id, role, level, topic, num_questions, current_index, status, overall_score, verdict, created_at, completed_at
        FROM sessions
        ORDER BY created_at DESC
        LIMIT ?
        """,
        (limit,)
    ).fetchall()
    history = [dict(r) for r in rows]
    conn.close()
    return history

def delete_session(session_id: str) -> bool:
    """Deletes a single interview session and its related child records."""
    conn = get_db()
    try:
        row = conn.execute("SELECT id FROM sessions WHERE id = ?", (session_id,)).fetchone()
        if not row:
            return False
        conn.execute("DELETE FROM evaluations WHERE session_id = ?", (session_id,))
        conn.execute("DELETE FROM questions WHERE session_id = ?", (session_id,))
        conn.execute("DELETE FROM usage_logs WHERE session_id = ?", (session_id,))
        conn.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
        conn.commit()
        return True
    finally:
        conn.close()

def clear_history() -> int:
    """Deletes all interview sessions and returns the number of removed sessions."""
    conn = get_db()
    try:
        count_row = conn.execute("SELECT COUNT(*) AS c FROM sessions").fetchone()
        deleted_count = count_row["c"] if count_row else 0
        conn.execute("DELETE FROM evaluations")
        conn.execute("DELETE FROM questions")
        conn.execute("DELETE FROM usage_logs")
        conn.execute("DELETE FROM sessions")
        conn.commit()
        return deleted_count
    finally:
        conn.close()

def log_usage(session_id: Optional[str], action: str, model: str, prompt_tokens: int, candidate_tokens: int, latency_ms: int):
    conn = get_db()
    conn.execute(
        """
        INSERT INTO usage_logs (session_id, action, model, prompt_tokens, candidate_tokens, latency_ms, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (session_id, action, model, prompt_tokens, candidate_tokens, latency_ms, time.time())
    )
    conn.commit()
    conn.close()

def get_cache(cache_key: str) -> Optional[str]:
    conn = get_db()
    now = time.time()
    row = conn.execute("SELECT response_json FROM cache_entries WHERE cache_key = ? AND expires_at > ?", (cache_key, now)).fetchone()
    conn.close()
    if row:
        return row["response_json"]
    return None

def set_cache(cache_key: str, response_json: str, ttl_seconds: int = 86400 * 7):
    conn = get_db()
    now = time.time()
    expires_at = now + ttl_seconds
    conn.execute(
        """
        INSERT OR REPLACE INTO cache_entries (cache_key, response_json, created_at, expires_at)
        VALUES (?, ?, ?, ?)
        """,
        (cache_key, response_json, now, expires_at)
    )
    conn.commit()
    conn.close()

def get_analytics() -> Dict[str, Any]:
    conn = get_db()
    total_sessions = conn.execute("SELECT COUNT(*) AS c FROM sessions").fetchone()["c"]
    completed_sessions = conn.execute("SELECT COUNT(*) AS c FROM sessions WHERE status = 'completed'").fetchone()["c"]
    avg_score_row = conn.execute("SELECT AVG(overall_score) AS a FROM sessions WHERE status = 'completed'").fetchone()
    avg_score = round(avg_score_row["a"] or 0.0, 1)

    top_roles = [
        {"role": r["role"], "count": r["c"]}
        for r in conn.execute("SELECT role, COUNT(*) AS c FROM sessions GROUP BY role ORDER BY c DESC LIMIT 5").fetchall()
    ]

    total_tokens_row = conn.execute("SELECT SUM(prompt_tokens + candidate_tokens) AS s FROM usage_logs").fetchone()
    total_tokens = total_tokens_row["s"] or 0

    conn.close()
    return {
        "total_sessions": total_sessions,
        "completed_sessions": completed_sessions,
        "average_score": avg_score,
        "top_roles": top_roles,
        "total_tokens_processed": total_tokens
    }

# Run init_db automatically on import
init_db()
