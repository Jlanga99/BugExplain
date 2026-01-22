import json
from database import get_connection


def save_history(username, title, body, summary, severity, confidence, references=None, breakdown=None):
    references = references or []
    breakdown = breakdown or {}

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO history (username, title, body, summary, severity, confidence, references_json, breakdown_json)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        username,
        title,
        body,
        summary,
        severity,
        int(confidence),
        json.dumps(references),
        json.dumps(breakdown)
    ))

    conn.commit()
    conn.close()


def load_history(username):
    """
    Returns rows:
    (id, title, severity, confidence, created_at, summary, body, references_json, breakdown_json)
    """
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT id, title, severity, confidence, created_at, summary, body, references_json, breakdown_json
        FROM history
        WHERE username=?
        ORDER BY created_at DESC
    """, (username,))

    rows = cur.fetchall()
    conn.close()
    return rows


def delete_history_item(username, item_id: int):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM history WHERE id=? AND username=?", (int(item_id), username))
    conn.commit()
    conn.close()


def clear_history(username):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM history WHERE username=?", (username,))
    conn.commit()
    conn.close()

