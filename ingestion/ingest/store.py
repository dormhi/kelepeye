"""Forum parçalarını ortak veritabanına yazar (ürün etiketleme + arama indeksi)."""
from __future__ import annotations

import hashlib
import re
import sqlite3
from pathlib import Path

from karar.catalog import find_all
from karar.text import fold, fts_token

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = ROOT / "shared" / "db" / "schema.sql"
MAX_CHUNK = 1200
MIN_CHUNK = 60


def connect(path: str) -> sqlite3.Connection:
    if path != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA.read_text(encoding="utf-8"))
    return conn


def clean(text: str) -> str:
    text = re.sub(r"[ \t\r\f\v]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def chunk_posts(posts: list[str]) -> list[str]:
    """Kısa mesajları birleştirir, uzunları böler (~MAX_CHUNK karakter)."""
    chunks, buf = [], ""
    for p in (clean(x) for x in posts):
        if not p:
            continue
        while len(p) > MAX_CHUNK:
            cut = p.rfind(". ", 0, MAX_CHUNK)
            cut = cut + 1 if cut > MAX_CHUNK // 2 else MAX_CHUNK
            chunks.append(p[:cut].strip())
            p = p[cut:].strip()
        if len(buf) + len(p) + 2 > MAX_CHUNK and buf:
            chunks.append(buf)
            buf = ""
        buf = f"{buf}\n\n{p}" if buf else p
    if buf:
        chunks.append(buf)
    return [c for c in chunks if len(c) >= MIN_CHUNK]


def tag_products(title: str, text: str) -> list[str]:
    """Başlıkta geçen ürünler her parçaya, gövdede geçenler sadece o parçaya etiketlenir."""
    ids = {m.product.id for m in find_all(title or "")}
    ids |= {m.product.id for m in find_all(text)}
    return sorted(ids)


def insert_chunk(conn: sqlite3.Connection, source: str, url: str, thread_title: str | None,
                 posted_at: str | None, text: str) -> bool:
    h = hashlib.sha256(f"{source}|{text}".encode()).hexdigest()
    pids = tag_products(thread_title or "", text)
    cur = conn.execute(
        """INSERT OR IGNORE INTO forum_chunks(source, url, thread_title, posted_at, text, product_ids, content_hash)
           VALUES (?,?,?,?,?,?,?)""",
        (source, url, thread_title, posted_at, text, " ".join(pids), h))
    if cur.rowcount == 0:
        return False
    conn.execute("INSERT INTO forum_chunks_fts(rowid, text, thread_title, product_tokens) VALUES (?,?,?,?)",
                 (cur.lastrowid, fold(text), fold(thread_title or ""), " ".join(fts_token(p) for p in pids)))
    return True


def insert_thread(conn: sqlite3.Connection, source: str, url: str, title: str | None,
                  posted_at: str | None, posts: list[str]) -> int:
    n = sum(insert_chunk(conn, source, url, title, posted_at, c) for c in chunk_posts(posts))
    conn.commit()
    return n


def delete_source(conn: sqlite3.Connection, source: str) -> int:
    """İzin geri çekilirse kaynağın tüm verisini siler."""
    ids = [r[0] for r in conn.execute("SELECT id FROM forum_chunks WHERE source = ?", (source,))]
    for i in ids:
        conn.execute("DELETE FROM forum_chunks_fts WHERE rowid = ?", (i,))
    conn.execute("DELETE FROM forum_chunks WHERE source = ?", (source,))
    conn.commit()
    return len(ids)
