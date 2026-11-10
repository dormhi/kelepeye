#!/usr/bin/env bash
# site/ klasörünü (tools/ hariç) yerel `web` dalına tek commit olarak yazar.
# Çalışma dizinine, mevcut dala veya indekse dokunmaz. Sonra: git push -f origin web
set -euo pipefail
ROOT="$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
cd "$ROOT"
OUT="$(mktemp -d)"; IDX="$(mktemp)"; trap 'rm -rf "$OUT" "$IDX"' EXIT
cp -R site/. "$OUT/"
rm -rf "$OUT/tools" "$OUT/README.md"
touch "$OUT/.nojekyll"
rm -f "$IDX"
GIT_INDEX_FILE="$IDX" git --work-tree="$OUT" add -A
TREE="$(GIT_INDEX_FILE="$IDX" git write-tree)"
COMMIT="$(git commit-tree "$TREE" -m "Site: $(git rev-parse --short HEAD)")"
git update-ref refs/heads/web "$COMMIT"
echo "web dalı güncellendi: $(git rev-parse --short web) ($(git ls-tree -r --name-only web | wc -l | tr -d ' ') dosya)"
