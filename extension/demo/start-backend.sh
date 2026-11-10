#!/usr/bin/env bash
# Demo backend'i: ayrı bir demo veritabanıyla (data/demo.db) 8787 portunda çalışır ve
# extension/demo/market-prices.json içindeki ÖRNEK sıfır fiyatları yükler.
# Gerçek veritabanına (data/app.db) dokunmaz. Durdurmak için Ctrl+C.
#
# Kullanım:  extension/demo/start-backend.sh
# İsteğe bağlı: ANTHROPIC_API_KEY ayarlıysa ana yorum Claude ile yazılır, yoksa şablon özet kullanılır.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
PY="${PYTHON:-$ROOT/.venv/bin/python}"
[ -x "$PY" ] || PY="$(command -v python3)"
PORT="${PORT:-8787}"
export DB_PATH="${DB_PATH:-$ROOT/data/demo.db}"
export ADMIN_KEY="demo-$(od -An -N8 -tx1 /dev/urandom | tr -d ' \n')"
export API_KEYS=""   # yerel demo: auth kapalı
export RATE_LIMIT_PER_MIN="${RATE_LIMIT_PER_MIN:-600}"  # sunumda hızlı tıklama sınıra takılmasın
mkdir -p "$(dirname "$DB_PATH")"

if curl -fs "http://127.0.0.1:$PORT/health" >/dev/null 2>&1; then
  echo "Port $PORT zaten kullanımda. Önce çalışan backend'i durdur." >&2
  exit 1
fi

cd "$ROOT/backend"
"$PY" -m uvicorn api.main:app --host 127.0.0.1 --port "$PORT" --log-level warning &
PID=$!
trap 'kill $PID 2>/dev/null || true' EXIT INT TERM

for _ in $(seq 1 50); do
  curl -fs "http://127.0.0.1:$PORT/health" >/dev/null 2>&1 && break
  sleep 0.2
done

"$PY" - "$ROOT/extension/demo/market-prices.json" "$PORT" <<'EOF'
import json, os, sys, urllib.request
data = json.load(open(sys.argv[1], encoding="utf-8"))
items = [{"product_id": p["product_id"], "price": p["price"], "source": data["source"]} for p in data["prices"]]
req = urllib.request.Request(f"http://127.0.0.1:{sys.argv[2]}/v1/admin/market-prices",
                             data=json.dumps(items).encode(), method="POST",
                             headers={"Content-Type": "application/json", "X-Admin-Key": os.environ["ADMIN_KEY"]})
print("Örnek fiyatlar yüklendi:", json.load(urllib.request.urlopen(req))["added"])
EOF

echo "KelepEye demo backend'i hazır: http://localhost:$PORT  (veritabanı: $DB_PATH)"
echo "Eklenti panelinde 'Örnek ilanlarla dene' düğmesine bas. Durdurmak için Ctrl+C."
wait $PID
