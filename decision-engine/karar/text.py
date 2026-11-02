"""Türkçe metin normalizasyonu ve alıntı yardımcıları."""
from __future__ import annotations

import re

_TR_MAP = str.maketrans({
    "ç": "c", "Ç": "c", "ğ": "g", "Ğ": "g", "ı": "i", "I": "i", "İ": "i",
    "ö": "o", "Ö": "o", "ş": "s", "Ş": "s", "ü": "u", "Ü": "u",
    "â": "a", "î": "i", "û": "u",
})


def fold(text: str) -> str:
    """Küçük harf + Türkçe karakterleri ASCII'ye indirger. Uzunluğu korur (indeks eşlemesi için)."""
    out = text.translate(_TR_MAP).lower()
    # Bazı unicode küçültmeler uzunluğu değiştirebilir; güvenlik için kontrol
    if len(out) != len(text):
        out = "".join((c.translate(_TR_MAP).lower() or c)[:1] for c in text)
    return out


def tokens(text: str) -> list[str]:
    """Ürün eşleştirme için tokenizasyon: 'RTX3060Ti' -> ['rtx','3060','ti'], '5800X3D' -> ['5800','x3d']."""
    t = fold(text)
    t = re.sub(r"[^a-z0-9]+", " ", t)
    t = re.sub(r"(?<=[a-z])(?=\d)|(?<=\d)(?=[a-z])", " ", t)
    t = re.sub(r"\bx 3 d\b", "x3d", t)
    return t.split()


_SENT_SPLIT = re.compile(r"(?<=[.!?\n])\s+|\n+")


def sentence_around(original: str, start: int, end: int, max_len: int = 220) -> str:
    """Eşleşmenin geçtiği cümleyi orijinal metinden birebir döndürür."""
    left = max(original.rfind(ch, 0, start) for ch in ".!?\n")
    left = 0 if left < 0 else left + 1
    rights = [i for i in (original.find(ch, end) for ch in ".!?\n") if i != -1]
    right = min(rights) + 1 if rights else len(original)
    s = original[left:right].strip()
    if len(s) > max_len:
        a = max(0, start - left - max_len // 2)
        s = original[left + a:left + a + max_len].strip()
    return s


def norm_ws(s: str) -> str:
    return re.sub(r"\s+", " ", fold(s)).strip()


def quote_in_text(quote: str, text: str) -> bool:
    """Alıntı metinde (boşluk/büyük-küçük harf farkı gözetmeksizin) birebir geçiyor mu?"""
    q = norm_ws(quote).strip(" .,!?;:\"'")
    return bool(q) and q in norm_ws(text)


def fts_token(product_id: str) -> str:
    """Kanonik ürün id'sini FTS indeksinde tek token olarak saklanacak biçime çevirir."""
    return re.sub(r"[^a-z0-9]", "", product_id.lower())
