#!/bin/bash
set -euo pipefail

echo "=== Healthclaw Init Container ==="

echo "1/3 Generating Ed25519 keys for agents..."
./generate_keys.sh /keys /agents

echo "2/3 Running database migrations..."
cd /app
python -m src.db.init_db

echo "3/3 Init complete."
