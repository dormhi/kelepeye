# Şema Değişiklik Günlüğü

## 0.1.0 — 2026-11-02
- `listing.schema.json` ve `analysis.schema.json` ilk taslak.

## 0.2.0 — 2026-11-02
- `listing`: `store_name` eklendi (mağaza satıcıları için Google yorumu sorgusu); `description` zorunlu değil; `city`, `posted_at`, `image_count` null olabilir.
- `analysis`: `fair_price` / `offer_price` / `walk_away_price` veri yetersizse `null` olabilir; `pricing.basis` eklendi.
- `findings[].kind`: `negotiation` eklendi; `findings[].rule_id` eklendi; `evidence[].id` ve `evidence[].title` eklendi.
