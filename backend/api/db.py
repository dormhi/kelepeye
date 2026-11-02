from __future__ import annotations

import sqlite3
from pathlib import Path

from .config import ROOT

SCHEMA = ROOT / "shared" / "db" / "schema.sql"


def connect(path: str) -> sqlite3.Connection:
    if path != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA.read_text(encoding="utf-8"))
    return conn
