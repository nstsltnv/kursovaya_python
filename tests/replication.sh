#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
docker compose up -d --build --wait
work=$(mktemp -d)
cleanup() {
    docker compose start node1
    rm -rf "$work"
}
trap cleanup EXIT
# Несколько разных чанков и короткий остаток.
docker compose exec -T node2 python -c 'import os, sys; sys.stdout.buffer.write(os.urandom(150001))' > "$work/original"
cid=$(curl -fsS -X PUT -F "file=@$work/original" http://localhost:8011/files |
    docker compose exec -T node2 python -c 'import json, sys; print(json.load(sys.stdin)["cid"])')
docker stop "$(docker compose ps -q node1)" >/dev/null
curl -fsS "http://localhost:8012/files/$cid" -o "$work/copy"
cmp "$work/original" "$work/copy"
echo "Файл совпал с оригиналом после остановки node1. CID: $cid"
