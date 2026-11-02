import json

import httpx
import pytest

from ingest import sources as sources_mod
from ingest.crawler import Crawler
from ingest.sources import PermissionError_, Selectors, Source
from ingest.store import chunk_posts, connect, delete_source, insert_thread

XF = Selectors(
    thread_link=".structItem-title a[href*='/threads/']", next_page="a.pageNav-jump--next",
    thread_title="h1.p-title-value", post_body="article.message .bbWrapper",
    post_date="article.message time.u-dt", thread_next_page="a.pageNav-jump--next",
)

LIST_HTML = """<html><body>
<div class="structItem-title"><a href="/threads/rtx-3070-fan-sesi.10/">RTX 3070 fan sesi</a></div>
<div class="structItem-title"><a href="/threads/ryzen-5600-darbogaz.11/">Ryzen 5 5600 darboğaz</a></div>
</body></html>"""

THREAD_10 = """<html><body><h1 class="p-title-value">RTX 3070 fan sesi</h1>
<article class="message"><time class="u-dt" datetime="2024-03-01T10:00:00+0300"></time>
<div class="bbWrapper">Kartımın fanlarından tıkırtı sesi geliyor, ikinci el aldım. Satıcı mining yapılmadı demişti ama fan rulmanı bitmiş gibi.</div></article>
<article class="message"><div class="bbWrapper"><blockquote>alıntı metni tekrar etmesin</blockquote>Fanı değiştirmen lazım, muadil fan 400 TL civarı. RTX 3070 kartlarda bu sık görülür.</div></article>
<a class="pageNav-jump--next" href="/threads/rtx-3070-fan-sesi.10/page-2">Sonraki</a>
</body></html>"""

THREAD_10_P2 = """<html><body><article class="message"><div class="bbWrapper">Sayfa 2: termal macun da yenilensin, sıcaklık 10 derece düştü bende.</div></article></body></html>"""

THREAD_11 = """<html><body><h1 class="p-title-value">Ryzen 5 5600 darboğaz</h1>
<article class="message"><div class="bbWrapper">Ryzen 5 5600 ile RX 6700 XT kullanıyorum, 1080p'de bile darboğaz görmedim, gönül rahatlığıyla alabilirsin.</div></article>
</body></html>"""

ROBOTS = "User-agent: *\nDisallow: /members/\n"


def mock_client():
    pages = {
        "/robots.txt": ROBOTS, "/forums/ekran-kartlari/": LIST_HTML,
        "/threads/rtx-3070-fan-sesi.10/": THREAD_10, "/threads/rtx-3070-fan-sesi.10/page-2": THREAD_10_P2,
        "/threads/ryzen-5600-darbogaz.11/": THREAD_11,
    }

    def handler(req: httpx.Request):
        body = pages.get(req.url.path)
        return httpx.Response(200, text=body) if body is not None else httpx.Response(404)
    return httpx.Client(transport=httpx.MockTransport(handler))


def make_source(granted=True):
    return Source(name="testforum", display_name="Test", base_url="https://forum.test", software="xenforo",
                  mode="crawl", granted=granted, granted_by="x", granted_at="2026-11-01", scope="test",
                  start_urls=["https://forum.test/forums/ekran-kartlari/"], selectors=XF, delay_seconds=0)


@pytest.fixture
def perms(tmp_path, monkeypatch):
    monkeypatch.setattr(sources_mod, "PERMISSIONS_DIR", tmp_path)
    (tmp_path / "testforum.md").write_text("izin")
    return tmp_path


def test_permission_required(tmp_path, monkeypatch):
    monkeypatch.setattr(sources_mod, "PERMISSIONS_DIR", tmp_path)
    with pytest.raises(PermissionError_):
        Crawler(make_source(granted=False), connect(":memory:"), client=mock_client())
    with pytest.raises(PermissionError_):  # izin var ama belge yok
        Crawler(make_source(granted=True), connect(":memory:"), client=mock_client())


def test_crawl_and_tag(perms):
    conn = connect(":memory:")
    res = Crawler(make_source(), conn, client=mock_client(), sleep=lambda s: None).run()
    assert res["threads"] == 2 and res["chunks"] >= 2
    rows = conn.execute("SELECT url, text, product_ids FROM forum_chunks").fetchall()
    t3070 = [r for r in rows if "rtx-3070" in r["url"]][0]
    assert "gpu/nvidia/rtx-3070" in t3070["product_ids"]
    assert "alıntı metni" not in t3070["text"] and "Sayfa 2" in t3070["text"]
    t5600 = [r for r in rows if "5600" in r["url"]][0]
    assert "cpu/amd/ryzen-5-5600" in t5600["product_ids"] and "gpu/amd/rx-6700-xt" in t5600["product_ids"]
    # Türkçe karakterli arama (katlanmış indeks)
    hit = conn.execute("SELECT rowid FROM forum_chunks_fts WHERE forum_chunks_fts MATCH 'darbogaz'").fetchall()
    assert hit


def test_robots_respected(perms):
    src = make_source()
    c = Crawler(src, connect(":memory:"), client=mock_client(), sleep=lambda s: None)
    assert not c._allowed("https://forum.test/members/ahmet.5/")
    assert not c._allowed("https://baska-site.com/threads/x/")


def test_chunking():
    posts = ["kısa"] + ["a" * 100] * 20 + ["b" * 3000]
    chunks = chunk_posts(posts)
    assert all(len(c) <= 1200 for c in chunks)
    assert "kısa" not in chunks  # tek başına çok kısa parçalar birleşir/atılır


def test_dedupe_and_purge():
    conn = connect(":memory:")
    p = ["RTX 4060 Ti 8GB PCIe x8 olduğu için PCIe 3.0 anakartta biraz kayıp var, bilginize."]
    assert insert_thread(conn, "s", "u", "RTX 4060 Ti", None, p) == 1
    assert insert_thread(conn, "s", "u", "RTX 4060 Ti", None, p) == 0
    assert delete_source(conn, "s") == 1
    assert conn.execute("SELECT count(*) FROM forum_chunks_fts").fetchone()[0] == 0


def test_dump_import(tmp_path, perms, monkeypatch):
    from ingest import __main__ as cli
    cfg = tmp_path / "sources.json"
    cfg.write_text(json.dumps({"sources": [{"name": "testforum", "display_name": "T", "base_url": "https://forum.test",
                                            "mode": "dump", "permission": {"granted": True}}]}))
    monkeypatch.setattr(cli, "load_sources", lambda: sources_mod.load_sources(cfg))
    dump = tmp_path / "d.jsonl"
    dump.write_text(json.dumps({"url": "https://forum.test/t/1", "thread_title": "iPhone 13 pil sağlığı",
                                "posts": ["iPhone 13 pil sağlığı 2 yılda %85'e düştü, değişim 3000 TL tuttu yetkili serviste."]}) + "\n")
    db = tmp_path / "x.db"
    cli.main(["--db", str(db), "import-dump", "testforum", str(dump)])
    conn = connect(str(db))
    assert conn.execute("SELECT product_ids FROM forum_chunks").fetchone()[0] == "phone/apple/iphone-13"
