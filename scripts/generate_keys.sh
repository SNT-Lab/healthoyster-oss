#!/bin/bash
set -euo pipefail

KEYS_DIR="${1:-/keys}"
AGENTS_DIR="${2:-/agents}"

echo "Generating Ed25519 keypairs for agents..."

# Generate a keypair for the compliance agent itself
compliance_dir="$KEYS_DIR/compliance"
if [ ! -f "$compliance_dir/private.pem" ]; then
    mkdir -p "$compliance_dir"
    openssl genpkey -algorithm Ed25519 -out "$compliance_dir/private.pem" 2>/dev/null
    openssl pkey -in "$compliance_dir/private.pem" -pubout -out "$compliance_dir/public.pem" 2>/dev/null
    echo "  compliance: generated keypair"
else
    echo "  compliance: keys already exist, skipping"
fi

for agent_dir in "$AGENTS_DIR"/*/; do
    agent_name=$(basename "$agent_dir")
    key_dir="$KEYS_DIR/$agent_name"

    if [ -f "$key_dir/private.pem" ]; then
        echo "  $agent_name: keys already exist, skipping"
        continue
    fi

    mkdir -p "$key_dir"
    openssl genpkey -algorithm Ed25519 -out "$key_dir/private.pem" 2>/dev/null
    openssl pkey -in "$key_dir/private.pem" -pubout -out "$key_dir/public.pem" 2>/dev/null
    echo "  $agent_name: generated keypair"
done

# Make all keys readable by the healthclaw group (GID 999 in containers)
chmod -R 644 "$KEYS_DIR"/*/public.pem 2>/dev/null || true
chmod -R 644 "$KEYS_DIR"/*/private.pem 2>/dev/null || true

echo "Key generation complete."
