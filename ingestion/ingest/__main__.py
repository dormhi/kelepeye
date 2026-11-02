"""Ingestion CLI.

  python -m ingest status
  python -m ingest crawl <kaynak>
  python -m ingest import-dump <kaynak> <dosya.jsonl>     # forum sahibinin verdiği veri dökümü (önerilen yol)
  python -m ingest market-prices <dosya.csv>             # product_id,price,source,url
  python -m ingest purge <kaynak>                         # izin geri çekilirse tüm veriyi sil

JSONL döküm formatı (satır başına bir konu):
  {"url": "...", "thread_title": "...", "posted_at": "2024-05-01", "posts": ["mesaj 1", "mesaj 2", ...]}
"""
from __future__ import annotations

import argparse
import csv
import json
import logging
import os
import sys
from pathlib import Path

from karar.catalog import get as get_product

from .crawler import Crawler
from .sources import PermissionError_, load_sources
from .store import connect, delete_source, insert_thread

DEFAULT_DB = os.environ.get("DB_PATH", str(Path(__file__).resolve().parents[2] / "data" / "app.db"))


def _start_run(conn, source):
    cur = conn.execute("INSERT INTO ingestion_runs(source, status) VALUES (?, 'running')", (source,))
    conn.commit()
    return cur.lastrowid


def _finish_run(conn, run_id, status, pages=0, chunks=0, note=None):
    conn.execute("UPDATE ingestion_runs SET finished_at=datetime('now'), status=?, pages=?, chunks=?, note=? WHERE id=?",
                 (status, pages, chunks, note, run_id))
    conn.commit()


def cmd_status(conn, args):
    sources = load_sources()
    counts = {r[0]: r[1] for r in conn.execute("SELECT source, count(*) FROM forum_chunks GROUP BY source")}
    for s in sources.values():
        state = "İZİN VAR" if s.granted else "izin bekleniyor"
        print(f"{s.name:16} {s.display_name:22} {state:16} mod={s.mode:6} parça={counts.get(s.name, 0)}")


def cmd_crawl(conn, args):
    src = load_sources()[args.source]
    run = _start_run(conn, src.name)
    try:
        res = Crawler(src, conn).run(run)
    except PermissionError_ as e:
        _finish_run(conn, run, "refused", note=str(e))
        sys.exit(f"HATA: {e}")
    _finish_run(conn, run, "ok", res["threads"], res["chunks"])
    print(res)


def cmd_import_dump(conn, args):
    src = load_sources()[args.source]
    try:
        src.require_permission()
    except PermissionError_ as e:
        sys.exit(f"HATA: {e}")
    run = _start_run(conn, src.name)
    threads = chunks = 0
    with open(args.file, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            t = json.loads(line)
            posts = t.get("posts") or ([t["text"]] if t.get("text") else [])
            chunks += insert_thread(conn, src.name, t["url"], t.get("thread_title"), t.get("posted_at"), posts)
            threads += 1
    _finish_run(conn, run, "ok", threads, chunks)
    print({"threads": threads, "chunks": chunks})


def cmd_market_prices(conn, args):
    n, bad = 0, []
    with open(args.file, encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if not get_product(row["product_id"]):
                bad.append(row["product_id"])
                continue
            conn.execute("INSERT INTO market_prices(product_id, price, currency, source, url) VALUES (?,?,?,?,?)",
                         (row["product_id"], float(row["price"]), row.get("currency") or "TRY", row["source"], row.get("url")))
            n += 1
    conn.commit()
    print({"added": n, "unknown_product_ids": bad})


def cmd_purge(conn, args):
    print({"deleted": delete_source(conn, args.source)})


def main(argv=None):
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    p = argparse.ArgumentParser(prog="ingest")
    p.add_argument("--db", default=DEFAULT_DB)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    c = sub.add_parser("crawl"); c.add_argument("source")  # noqa: E702
    d = sub.add_parser("import-dump"); d.add_argument("source"); d.add_argument("file")  # noqa: E702
    m = sub.add_parser("market-prices"); m.add_argument("file")  # noqa: E702
    g = sub.add_parser("purge"); g.add_argument("source")  # noqa: E702
    args = p.parse_args(argv)
    conn = connect(args.db)
    {"status": cmd_status, "crawl": cmd_crawl, "import-dump": cmd_import_dump,
     "market-prices": cmd_market_prices, "purge": cmd_purge}[args.cmd](conn, args)


if __name__ == "__main__":
    main()
