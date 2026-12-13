"""Model çağrılarının kullanım kaydı. İlan metni, alıntı veya kişisel veri yazılmaz."""
from __future__ import annotations

import sqlite3
import threading
from dataclasses import dataclass
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS core_usage (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  at TEXT NOT NULL DEFAULT (datetime('now')),
  step TEXT NOT NULL,
  model TEXT,
  input_tokens INTEGER,
  output_tokens INTEGER,
  duration_ms INTEGER NOT NULL,
  outcome TEXT NOT NULL,          -- ok | invalid_output | error
  error TEXT
);
CREATE INDEX IF NOT EXISTS core_usage_at ON core_usage(at);
"""


@dataclass
class Usage:
    step: str
    model: str | None
    input_tokens: int | None
    output_tokens: int | None
    duration_ms: int
    outcome: str
    error: str | None = None


class UsageStore:
    def __init__(self, path: str):
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.executescript(SCHEMA)
        self.lock = threading.Lock()

    def record(self, u: Usage) -> None:
        with self.lock:
            self.conn.execute(
                "INSERT INTO core_usage(step, model, input_tokens, output_tokens, duration_ms, outcome, error) VALUES (?,?,?,?,?,?,?)",
                (u.step, u.model, u.input_tokens, u.output_tokens, u.duration_ms, u.outcome, (u.error or "")[:200] or None))
            self.conn.commit()

    def summary(self) -> dict:
        with self.lock:
            rows = self.conn.execute(
                """SELECT step, outcome, count(*), coalesce(sum(input_tokens),0), coalesce(sum(output_tokens),0),
                          cast(avg(duration_ms) AS INTEGER)
                   FROM core_usage GROUP BY step, outcome ORDER BY step, outcome""").fetchall()
        return {"by_step": [{"step": r[0], "outcome": r[1], "calls": r[2], "input_tokens": r[3],
                             "output_tokens": r[4], "avg_ms": r[5]} for r in rows]}
