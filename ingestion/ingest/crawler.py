"""İzinli forumlar için nazik tarayıcı.

- Yalnızca izin kaydı olan kaynaklarda çalışır.
- robots.txt'ye uyar, istekler arasında bekler, kimliğini User-Agent'ta açıkça belirtir.
- Kullanıcı profili, e-posta, imza gibi kişisel alanları toplamaz; sadece mesaj gövdesi + başlık + tarih + URL.
"""
from __future__ import annotations

import logging
import sqlite3
import time
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import httpx
from bs4 import BeautifulSoup

from .sources import Source
from .store import insert_thread

log = logging.getLogger(__name__)
USER_AGENT = "ikinciel-analiz-bot/0.1 (+izinli erisim; iletisim: proje sahibi)"


class Crawler:
    def __init__(self, source: Source, conn: sqlite3.Connection, client: httpx.Client | None = None,
                 sleep=time.sleep):
        source.require_permission()
        self.s = source
        self.conn = conn
        self.client = client or httpx.Client(timeout=20, headers={"User-Agent": USER_AGENT}, follow_redirects=True)
        self.sleep = sleep
        self._robots: RobotFileParser | None = None
        self._last = 0.0

    # ---------------- yardımcılar
    def _allowed(self, url: str) -> bool:
        if urlparse(url).netloc != urlparse(self.s.base_url).netloc:
            return False
        if not self.s.respect_robots:
            return True
        if self._robots is None:
            self._robots = RobotFileParser()
            try:
                r = self.client.get(urljoin(self.s.base_url, "/robots.txt"))
                self._robots.parse(r.text.splitlines() if r.status_code == 200 else [])
            except httpx.HTTPError:
                self._robots.parse([])
        return self._robots.can_fetch(USER_AGENT, url)

    def _get(self, url: str) -> BeautifulSoup | None:
        if not self._allowed(url):
            log.info("robots/alan adı nedeniyle atlandı: %s", url)
            return None
        wait = self.s.delay_seconds - (time.monotonic() - self._last)
        if wait > 0:
            self.sleep(wait)
        self._last = time.monotonic()
        try:
            r = self.client.get(url)
        except httpx.HTTPError as e:
            log.warning("istek hatası %s: %s", url, e)
            return None
        if r.status_code == 429:
            log.warning("429 alındı, 60 sn bekleniyor")
            self.sleep(60)
            return None
        if r.status_code != 200:
            return None
        return BeautifulSoup(r.text, "html.parser")

    # ---------------- tarama
    def thread_urls(self, start_url: str, max_list_pages: int = 5) -> list[str]:
        sel = self.s.selectors
        urls, page_url, pages = [], start_url, 0
        while page_url and pages < max_list_pages:
            soup = self._get(page_url)
            if not soup:
                break
            for a in soup.select(sel.thread_link):
                href = a.get("href")
                if href:
                    u = urljoin(page_url, href).split("#")[0]
                    if u not in urls:
                        urls.append(u)
            nxt = soup.select_one(sel.next_page) if sel.next_page else None
            page_url = urljoin(page_url, nxt["href"]) if nxt and nxt.get("href") else None
            pages += 1
        return urls

    def parse_thread(self, url: str) -> tuple[str | None, str | None, list[str]]:
        sel = self.s.selectors
        title, first_date, posts = None, None, []
        page_url, pages = url, 0
        while page_url and pages < self.s.max_pages_per_thread:
            soup = self._get(page_url)
            if not soup:
                break
            if title is None and sel.thread_title:
                t = soup.select_one(sel.thread_title)
                title = t.get_text(" ", strip=True) if t else None
            if first_date is None and sel.post_date:
                d = soup.select_one(sel.post_date)
                first_date = (d.get("datetime") or d.get_text(strip=True)) if d else None
            for body in soup.select(sel.post_body):
                for q in body.select("blockquote, .bbCodeBlock--quote, script, style"):
                    q.decompose()  # alıntılanan mesajlar tekrar indekslenmesin
                posts.append(body.get_text("\n", strip=True))
            nxt = soup.select_one(sel.thread_next_page) if sel.thread_next_page else None
            page_url = urljoin(page_url, nxt["href"]) if nxt and nxt.get("href") else None
            pages += 1
        return title, first_date, posts

    def run(self, run_id: int | None = None) -> dict:
        threads = chunks = 0
        for start in self.s.start_urls:
            for turl in self.thread_urls(start):
                if threads >= self.s.max_threads_per_run:
                    break
                title, date, posts = self.parse_thread(turl)
                if posts:
                    chunks += insert_thread(self.conn, self.s.name, turl, title, date, posts)
                    threads += 1
        return {"threads": threads, "chunks": chunks}
