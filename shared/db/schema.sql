-- Ortak veri şeması (SQLite; Postgres'e taşınırken FTS5 -> tsvector/pgvector olacak)
PRAGMA journal_mode = WAL;

-- Sıfır piyasa fiyatları (anlaşmalı kaynak / elle girilen / CSV import)
CREATE TABLE IF NOT EXISTS market_prices (
    id          INTEGER PRIMARY KEY,
    product_id  TEXT NOT NULL,
    price       REAL NOT NULL,
    currency    TEXT NOT NULL DEFAULT 'TRY',
    source      TEXT NOT NULL,
    url         TEXT,
    observed_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS ix_market_prices_product ON market_prices(product_id, observed_at);

-- İkinci el fiyat gözlemleri (kullanıcı onaylı katkı; kişisel veri YOK, ilan kimliği hash'lenir)
CREATE TABLE IF NOT EXISTS price_observations (
    id            INTEGER PRIMARY KEY,
    product_id    TEXT NOT NULL,
    source        TEXT NOT NULL,
    listing_hash  TEXT NOT NULL,
    price         REAL NOT NULL,
    risk_flags    TEXT NOT NULL DEFAULT '',
    city          TEXT,
    observed_at   TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(listing_hash, price)
);
CREATE INDEX IF NOT EXISTS ix_obs_product ON price_observations(product_id, observed_at);

-- Forum içerik parçaları (yalnızca izinli kaynaklar)
CREATE TABLE IF NOT EXISTS forum_chunks (
    id           INTEGER PRIMARY KEY,
    source       TEXT NOT NULL,
    url          TEXT NOT NULL,
    thread_title TEXT,
    posted_at    TEXT,
    text         TEXT NOT NULL,
    product_ids  TEXT NOT NULL DEFAULT '',   -- boşlukla ayrılmış kanonik id'ler
    content_hash TEXT NOT NULL UNIQUE,
    ingested_at  TEXT NOT NULL DEFAULT (datetime('now'))
);
-- Arama indeksi: uygulama tarafından doldurulur (rowid = forum_chunks.id).
-- Metinler karar.text.fold() ile katlanmış (Türkçe karakter -> ASCII) halde, ürün id'leri
-- karar.text.fts_token() ile tek token'a çevrilmiş halde yazılır.
CREATE VIRTUAL TABLE IF NOT EXISTS forum_chunks_fts USING fts5(
    text, thread_title, product_tokens, tokenize = 'unicode61 remove_diacritics 2'
);

-- Ingestion çalıştırma kayıtları
CREATE TABLE IF NOT EXISTS ingestion_runs (
    id          INTEGER PRIMARY KEY,
    source      TEXT NOT NULL,
    started_at  TEXT NOT NULL DEFAULT (datetime('now')),
    finished_at TEXT,
    pages       INTEGER DEFAULT 0,
    chunks      INTEGER DEFAULT 0,
    status      TEXT,
    note        TEXT
);

-- Google mağaza yorumu önbelleği (API kotası için)
CREATE TABLE IF NOT EXISTS store_reviews_cache (
    store_key   TEXT PRIMARY KEY,
    payload     TEXT NOT NULL,
    fetched_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Analiz önbelleği
CREATE TABLE IF NOT EXISTS analyses (
    cache_key   TEXT PRIMARY KEY,
    product_id  TEXT,
    verdict     TEXT,
    payload     TEXT NOT NULL,
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);
