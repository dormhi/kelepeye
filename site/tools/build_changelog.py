"""CHANGELOG.md -> site/changelog/index.html

Sitedeki değişiklik günlüğü sayfasını depodaki CHANGELOG.md'den üretir (tek kaynak).
Yalnızca standart kütüphane kullanır; çıktı deterministiktir (CI aynılığını denetler).

Kullanım (depo kökünden):
  python3 site/tools/build_changelog.py              # sayfayı üret
  python3 site/tools/build_changelog.py --out X.html # başka yere üret (yayın betiği)
  python3 site/tools/build_changelog.py --pending    # günlüğe yazılmamış olabilecek commit'ler

Desteklenen biçim: "## YYYY-MM-DD" tarih başlığı, "### Bölüm" başlığı, "- " ile başlayan maddeler
(sonraki girintili satırlar maddeye eklenir), satır içi **kalın**, `kod` ve [metin](https://...) bağlantı.
"""
from __future__ import annotations

import argparse
import html
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "CHANGELOG.md"
OUT = ROOT / "site" / "changelog" / "index.html"

AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
# Bölüm adı -> etiket rengi (landing.css / base.css belirteçleri)
TAGS = {"eklenti": "t-ext", "site": "t-site", "yaklaşım": "t-plan", "proje": "t-plan", "çekirdek": "t-core",
        "karar motoru": "t-core", "sunucu": "t-core", "ilk sürüm": "t-first", "düzeltme": "t-fix"}


def tr_date(iso: str) -> str:
    y, m, d = iso.split("-")
    return f"{int(d)} {AYLAR[int(m) - 1]} {y}"


def inline(text: str) -> str:
    """Satır içi biçim: önce kaçış, sonra **kalın**, `kod`, [metin](url)."""
    out = html.escape(text, quote=False)
    out = re.sub(r"`([^`]+)`", r"<code>\1</code>", out)
    out = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", out)

    def link(m: re.Match) -> str:
        label, url = m.group(1), html.unescape(m.group(2))
        if not re.match(r"^(https?://|/|\.\./|\./|#)", url):
            return label  # güvensiz/tanımsız şema: bağlantı verilmez
        return f'<a href="{html.escape(url)}">{label}</a>'

    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, out)


def parse(md: str) -> list[dict]:
    """[{date, sections: [{title, items: [str]}]}]"""
    entries: list[dict] = []
    cur_entry = cur_sec = None
    last_item_idx = None
    for raw in md.splitlines():
        line = raw.rstrip()
        m = re.match(r"^##\s+(\d{4}-\d{2}-\d{2})\s*$", line)
        if m:
            cur_entry = {"date": m.group(1), "sections": []}
            entries.append(cur_entry)
            cur_sec = None
            continue
        if cur_entry is None:
            continue  # tarih başlığından önceki giriş metni sayfaya girmez
        m = re.match(r"^###\s+(.+)$", line)
        if m:
            cur_sec = {"title": m.group(1).strip(), "items": []}
            cur_entry["sections"].append(cur_sec)
            continue
        if line.startswith("- "):
            if cur_sec is None:
                cur_sec = {"title": "Genel", "items": []}
                cur_entry["sections"].append(cur_sec)
            cur_sec["items"].append(line[2:].strip())
            last_item_idx = len(cur_sec["items"]) - 1
            continue
        if line.startswith("  ") and cur_sec and cur_sec["items"] and last_item_idx is not None:
            cur_sec["items"][last_item_idx] += " " + line.strip()
            continue
        if not line.strip():
            last_item_idx = None
    dates = [e["date"] for e in entries]
    if dates != sorted(dates, reverse=True):
        raise SystemExit("CHANGELOG.md: tarihler yeniden eskiye sıralı olmalı")
    if len(set(dates)) != len(dates):
        raise SystemExit("CHANGELOG.md: aynı tarih iki kez başlık olmuş")
    return entries


def render(entries: list[dict]) -> str:
    toc = "\n".join(
        f'          <li><a href="#d-{e["date"]}"><time datetime="{e["date"]}">{tr_date(e["date"])}</time>'
        f'<span>{sum(len(s["items"]) for s in e["sections"])} değişiklik</span></a></li>'
        for e in entries)
    blocks = []
    for e in entries:
        secs = []
        for s in e["sections"]:
            cls = TAGS.get(s["title"].lower(), "t-other")
            items = "\n".join(f"            <li>{inline(i)}</li>" for i in s["items"])
            secs.append(f'          <section class="cl-sec">\n            <h3><span class="cl-tag {cls}">{html.escape(s["title"])}</span></h3>\n'
                        f'            <ul>\n{items}\n            </ul>\n          </section>')
        blocks.append(f'        <article class="cl-entry" id="d-{e["date"]}">\n'
                      f'          <h2><a href="#d-{e["date"]}"><time datetime="{e["date"]}">{tr_date(e["date"])}</time></a></h2>\n'
                      + "\n".join(secs) + "\n        </article>")
    latest = tr_date(entries[0]["date"]) if entries else "—"
    return TEMPLATE.replace("{{TOC}}", toc).replace("{{ENTRIES}}", "\n".join(blocks)).replace("{{LATEST}}", latest)


def pending() -> None:
    """CHANGELOG.md'nin son değiştiği commit'ten sonraki commit'ler: günlüğe yazılmamış olabilirler."""
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True, check=True).stdout.strip()  # noqa: E731
    last = git("log", "-1", "--format=%H", "--", "CHANGELOG.md")
    rng = f"{last}..HEAD" if last else "HEAD"
    log = git("log", "--format=%h %ad %s", "--date=short", rng)
    print(log or "Günlükte eksik görünen commit yok.")


TEMPLATE = """<!doctype html>
<html lang="tr">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>KelepEye Değişiklik Günlüğü</title>
  <meta name="description" content="KelepEye'da neyin, ne zaman değiştiği: eklenti, site, karar motoru ve yaklaşım güncellemeleri." />
  <meta name="theme-color" content="#0f1b3d" />
  <link rel="icon" href="../assets/logo.svg" type="image/svg+xml" />
  <link rel="stylesheet" href="../assets/base.css" />
  <link rel="stylesheet" href="../assets/landing.css" />
  <link rel="stylesheet" href="../assets/changelog.css" />
  <script src="../assets/theme.js"></script>
</head>
<body>
  <!-- Otomatik üretildi: site/tools/build_changelog.py (kaynak: CHANGELOG.md) — elle düzenlemeyin. -->
  <header class="site-header">
    <div class="wrap header-row">
      <a class="brand" href="../" aria-label="KelepEye ana sayfa"><img src="../assets/logo.svg" alt="" /><span>Kelep<b>Eye</b></span></a>
      <nav class="nav" aria-label="Bölümler">
        <a href="../#nasil">Nasıl çalışır</a>
        <a href="../#karar">Ne söyler</a>
        <a href="../#ilkeler">İlkeler</a>
        <a href="./" aria-current="page">Değişiklikler</a>
      </nav>
      <div class="header-actions">
        <button class="icon-btn" type="button" data-theme-toggle aria-label="Açık/koyu tema">
          <svg class="theme-light-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>
          <svg class="theme-dark-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg>
        </button>
        <a class="btn btn-primary btn-sm" href="../demo/">Demoyu dene</a>
      </div>
    </div>
  </header>

  <main class="wrap cl-page">
    <div class="cl-head">
      <p class="eyebrow"><span class="dot" aria-hidden="true"></span> Son güncelleme: {{LATEST}}</p>
      <h1>Değişiklik günlüğü</h1>
      <p class="section-lead">KelepEye'da neyin, ne zaman değiştiği. Proje geliştirme aşamasında; eklenti, site, karar motoru ve yaklaşımımızdaki her güncelleme burada.</p>
    </div>
    <div class="cl-layout">
      <nav class="cl-toc" aria-label="Tarihler">
        <ol>
{{TOC}}
        </ol>
      </nav>
      <div class="cl-entries">
{{ENTRIES}}
      </div>
    </div>
  </main>

  <footer class="site-footer">
    <div class="wrap footer-grid">
      <div>
        <a class="brand" href="../"><img src="../assets/logo.svg" alt="" /><span>Kelep<b>Eye</b></span></a>
        <p class="muted">Kelepir mi, kazık mı? KelepEye'a sor.</p>
      </div>
      <div class="legal">
        <p>KelepEye bağımsız, geliştirme aşamasında bir projedir. Herhangi bir ilan sitesi veya forumla bağlantısı, ortaklığı ya da onayı yoktur.</p>
        <p class="muted">© 2026 KelepEye · Kod: AGPL-3.0</p>
      </div>
    </div>
  </footer>
</body>
</html>
"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--pending", action="store_true")
    a = ap.parse_args()
    if a.pending:
        return pending()
    entries = parse(SRC.read_text(encoding="utf-8"))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(render(entries), encoding="utf-8")
    print(f"{a.out.relative_to(ROOT) if a.out.is_relative_to(ROOT) else a.out}: {len(entries)} tarih, "
          f"{sum(len(s['items']) for e in entries for s in e['sections'])} madde")


if __name__ == "__main__":
    main()
