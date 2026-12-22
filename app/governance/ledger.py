import json
import sqlite3
from pathlib import Path
from app.models.schemas import AskResponse


class AuditLedger:
    def __init__(self, db_path: str | Path = "rag_audit.db") -> None:
        self.db_path = str(db_path)
        self._mem_conn = sqlite3.connect(":memory:", check_same_thread=False) if self.db_path == ":memory:" else None
        if self._mem_conn is not None:
            self._mem_conn.row_factory = sqlite3.Row
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        if self._mem_conn is not None:
            return self._mem_conn
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS rag_audit_log (
                    decision_id TEXT PRIMARY KEY,
                    question TEXT NOT NULL,
                    status TEXT NOT NULL,
                    triggered_rules TEXT NOT NULL,
                    cited_chunk_ids TEXT NOT NULL,
                    ruleset_version TEXT NOT NULL,
                    audit_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )

    def record(self, question: str, response: AskResponse) -> None:
        cited_ids = [c.chunk_id for c in response.citations]
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO rag_audit_log (
                    decision_id, question, status, triggered_rules,
                    cited_chunk_ids, ruleset_version, audit_hash, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    response.decision_id,
                    question,
                    response.status,
                    json.dumps(response.triggered_rules),
                    json.dumps(cited_ids),
                    response.ruleset_version,
                    response.audit_hash,
                    response.created_at.isoformat(),
                ),
            )

    def list_recent(self, limit: int = 20) -> list[dict]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT decision_id, question, status, triggered_rules,
                       cited_chunk_ids, ruleset_version, audit_hash, created_at
                FROM rag_audit_log
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [
            {
                "decision_id": r["decision_id"],
                "question": r["question"],
                "status": r["status"],
                "triggered_rules": json.loads(r["triggered_rules"]),
                "cited_chunk_ids": json.loads(r["cited_chunk_ids"]),
                "ruleset_version": r["ruleset_version"],
                "audit_hash": r["audit_hash"],
                "created_at": r["created_at"],
            }
            for r in rows
        ]
