"""Память агента на SQLite: эпизодический лог диалога + факты (key/value).

Простая, самодостаточная реализация. Для семантического поиска (RAG) можно
подключить векторное хранилище — см. соседний проект rag-assistant.
"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone


class Memory:
    def __init__(self, db_path: str) -> None:
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self._init()

    def _init(self) -> None:
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS episodes (
                id INTEGER PRIMARY KEY,
                session TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                ts TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS facts (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                ts TEXT NOT NULL
            );
            """
        )
        self.conn.commit()

    # --- Эпизодический лог ---

    def log(self, session: str, role: str, content: str) -> None:
        self.conn.execute(
            "INSERT INTO episodes(session, role, content, ts) VALUES (?,?,?,?)",
            (session, role, content, datetime.now(timezone.utc).isoformat()),
        )
        self.conn.commit()

    def recent(self, session: str, limit: int = 20) -> list[dict]:
        """Последние сообщения сессии в хронологическом порядке."""
        rows = self.conn.execute(
            "SELECT role, content FROM episodes WHERE session=? ORDER BY id DESC LIMIT ?",
            (session, limit),
        ).fetchall()
        return [{"role": r["role"], "content": r["content"]} for r in reversed(rows)]

    # --- Факты (долговременная память) ---

    def set_fact(self, key: str, value: str) -> None:
        self.conn.execute(
            "INSERT INTO facts(key, value, ts) VALUES (?,?,?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value, ts=excluded.ts",
            (key, value, datetime.now(timezone.utc).isoformat()),
        )
        self.conn.commit()

    def get_fact(self, key: str) -> str | None:
        row = self.conn.execute("SELECT value FROM facts WHERE key=?", (key,)).fetchone()
        return row["value"] if row else None

    def close(self) -> None:
        self.conn.close()
