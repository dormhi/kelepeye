[Türkçe](README.md) · **English**

# KelepEye

> **Bargain or rip-off? Ask KelepEye.** *(Kelepir mi, kazık mı? KelepEye'a sor.)*

An AI-assisted Chrome extension that analyzes second-hand computer and electronics listings (graphics cards, CPUs, laptops, desktops, phones) on Sahibinden and Letgo, Turkey's largest classifieds sites.
It combines the listing, the new-item market price, second-hand comparables, forum knowledge and store reviews into a **BUY / NEGOTIATE / DON'T BUY** verdict, a *fair price*, an *offer price*, a *walk-away price* and a reasoned summary.

The product and its interface are in Turkish. Interface labels below are given in Turkish with an English translation.

| Folder | Contents |
|---|---|
| `extension/` | Chrome MV3 extension (Sahibinden/Letgo parsers + side panel) |
| `backend/` | FastAPI: analysis endpoint, comparables and new prices, forum search, Google Places |
| `decision-engine/` | Decision engine (`karar` package): risk rules, pricing model, bottleneck analysis, narration checks |
| `core/` | KelepEye Core: the single AI engine (internal service; model client, pipeline, usage log) — see `core/README.md` (in Turkish) |
| `ingestion/` | Data collection from permitted forum sources, dump and price imports |
| `shared/` | JSON schemas between modules and the database schema |
| `docs/` | Plan and agent task definitions (in Turkish) |
| `site/` | Landing page and interactive demo (kelepeye.dormhi.com) |

## How it works

1. The extension reads the title, price, description and specifications from the open listing page. The seller's name and phone number are never read; phone numbers and e-mail addresses in the description are masked.
2. The backend maps the product to a canonical catalog (`RTX3060Ti` → `gpu/nvidia/rtx-3060-ti`) and gathers the new-item price, comparables from the last 60 days, forum evidence and store reviews.
3. The decision engine deterministically computes the risks (each quoted verbatim from the listing), the fair, offer and walk-away prices, and the bottleneck.
4. Claude turns these results into a summary in Turkish. The output is validated: an invented quote, a forum claim without a source, or a TL amount the engine did not produce causes that part to be dropped, or the template summary is used instead.

## Data access principles

- KelepEye reads **only the listing page the user opens**, in the user's own browser. It does not open other pages in the background or crawl the classifieds sites.
- Listing text is not stored permanently on the server. The comparable-price pool is opt-in and keeps the minimum data (product, price, date, city).
- Forum content is used only with the written permission of the forum owners.
- Details: [`docs/PLAN.md`](docs/PLAN.md) §0 (in Turkish).

## Local setup

```bash
pip install -e decision-engine -e backend -e ingestion pytest
```

```bash
cd backend && API_KEYS=dev ADMIN_KEY=change-me ANTHROPIC_API_KEY=... uvicorn api.main:app --port 8787
```

Extension: `chrome://extensions` → Developer mode → **Load unpacked** → the `extension/` folder.
In the side panel, open ⚙ **Ayarlar** (Settings) and enter the access key (`dev`) and, optionally, your own system (for bottleneck analysis).

### Demo mode

To show the product without real listing pages or market data:

```bash
extension/demo/start-backend.sh
```

This starts the backend with a separate demo database (`data/demo.db`) and loads the sample new-item prices from `extension/demo/market-prices.json`.
Then press **Örnek ilanlarla dene** (Try with sample listings) in the extension panel. There are five fictional scenarios: a risky graphics card, a clean card, a bottleneck, a suspected scam and a CPU with straightened pins.
Demo listings and prices are fictional, are always labeled **DEMO** in the panel and are never added to the comparable pool.

Demo test (while the demo backend is running):

```bash
NODE_PATH=$(npm root -g) node extension/tests/demo.mjs
```

System test (while the backend is running; evaluates the same listing against the user's system and as a product only):

```bash
NODE_PATH=$(npm root -g) node extension/tests/system.mjs
```

Parser test (no backend needed; fictional pages that mimic the real 2026 page structure):

```bash
NODE_PATH=$(npm root -g) node extension/tests/parsers.mjs
```

Source kill-switch test (no backend needed; port 8787 must be free):

```bash
NODE_PATH=$(npm root -g) node extension/tests/sources.mjs
```

### Environment variables

| Variable | Description |
|---|---|
| `ANTHROPIC_API_KEY` | Claude narration layer. Without it, the template summary is used. |
| `KARAR_MODEL` / `KARAR_EFFORT` | Default `claude-opus-5-5` / `medium` |
| `KARAR_LLM=off` | Turns the LLM off completely |
| `API_KEYS` | Comma-separated extension keys (empty disables auth — local use only) |
| `ADMIN_KEY` | `/v1/admin/*` endpoints |
| `GOOGLE_PLACES_API_KEY` | Google ratings and reviews for store sellers |
| `DB_PATH` | SQLite file (default `data/app.db`) |
| `KELEPEYE_CORE_URL` / `KELEPEYE_CORE_KEY` | Runs analysis in KelepEye Core (internal address and key). If empty, the engine runs inside the backend |

> AI work has moved into KelepEye Core (M0): a single model (DeepSeek v4.1 flash, OpenAI-compatible endpoint) with the template summary as the default; see `core/README.md` and [`docs/CORE.md`](docs/CORE.md) (in Turkish). `ANTHROPIC_API_KEY` / `KARAR_MODEL` only apply to the legacy local path used when Core is not configured. Model keys are kept on the server only and never enter the extension.

### Data feeds

```bash
python -m ingest status
```

```bash
python -m ingest market-prices prices.csv
```

```bash
python -m ingest import-dump donanimarsivi dump.jsonl
```

```bash
python -m ingest crawl donanimarsivi
```

Forum sources in `ingestion/sources.json` are protected by a permission gate: without `permission.granted=true` and
`ingestion/permissions/<source>.md`, `crawl` and `import-dump` do not run. Details: `python -m ingest --help`.

## Tests

```bash
KARAR_LLM=off pytest -q decision-engine/tests backend/tests ingestion/tests
```

End-to-end (with the backend running on 8787; requires Playwright):

```bash
NODE_PATH=$(npm root -g) node extension/tests/e2e.mjs
```

Plan and progress: [docs/PLAN.md](docs/PLAN.md) (in Turkish) · Changelog: [CHANGELOG.md](CHANGELOG.md) (in Turkish), also published at [kelepeye.dormhi.com/changelog](https://kelepeye.dormhi.com/changelog/)

## License

[AGPL-3.0](LICENSE). The "KelepEye" name and logo are not covered by the license; forks may not use the name.
