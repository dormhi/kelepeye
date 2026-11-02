"""Forum bilgi tabanından (FTS5/BM25) ürünle ilgili kanıt parçalarını getirir."""
from __future__ import annotations

import re
import sqlite3

from karar.catalog import Product
from karar.models import Evidence
from karar.text import fts_token

# Ürünle birlikte aranacak sorun odaklı terimler (BM25 sıralamasına katkı)
ISSUE_TERMS = ["sorun", "ariza", "isinma", "sicaklik", "fan", "artifact", "coil", "whine", "driver",
               "surucu", "mining", "garanti", "tavsiye", "pisman", "memnun", "darbogaz", "bios"]



def search(conn: sqlite3.Connection, product: Product, limit: int = 8) -> list[Evidence]:
    # 1) ürün id'si ile etiketlenmiş parçalar, sorun terimleriyle sıralı
    issue_q = " OR ".join(ISSUE_TERMS)
    rows = conn.execute(
        f"""SELECT c.id, c.source, c.url, c.thread_title, c.text, bm25(forum_chunks_fts) AS score
            FROM forum_chunks_fts f JOIN forum_chunks c ON c.id = f.rowid
            WHERE forum_chunks_fts MATCH ?
            ORDER BY score LIMIT ?""",
        (f"product_tokens:{fts_token(product.id)} AND ({issue_q})", limit),
    ).fetchall()
    if len(rows) < limit:
        seen = {r["id"] for r in rows}
        more = conn.execute(
            """SELECT c.id, c.source, c.url, c.thread_title, c.text, bm25(forum_chunks_fts) AS score
               FROM forum_chunks_fts f JOIN forum_chunks c ON c.id = f.rowid
               WHERE forum_chunks_fts MATCH ? ORDER BY score LIMIT ?""",
            (f"product_tokens:{fts_token(product.id)}", limit * 2),
        ).fetchall()
        rows = list(rows) + [r for r in more if r["id"] not in seen][: limit - len(rows)]

    out = []
    for i, r in enumerate(rows, 1):
        snippet = re.sub(r"\s+", " ", r["text"]).strip()
        if len(snippet) > 600:
            snippet = snippet[:600].rsplit(" ", 1)[0] + "…"
        out.append(Evidence(id=f"e{i}", source=r["source"], url=r["url"], title=r["thread_title"], snippet=snippet))
    return out
