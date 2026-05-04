#!/bin/bash
# HealthOyster — local startup script
# Usage: bash start.sh

set -e

BOLD="\033[1m"
GREEN="\033[0;32m"
YELLOW="\033[0;33m"
RED="\033[0;31m"
RESET="\033[0m"

log()  { echo -e "${BOLD}$1${RESET}"; }
ok()   { echo -e "${GREEN}✓ $1${RESET}"; }
warn() { echo -e "${YELLOW}⚠ $1${RESET}"; }
fail() { echo -e "${RED}✗ $1${RESET}"; exit 1; }

cd "$(dirname "$0")"

log "\nHealthOyster — starting up..."
echo "─────────────────────────────────────"

# 1. Start Docker Desktop if the daemon isn't reachable
if ! docker info &>/dev/null 2>&1; then
  log "\nStarting Docker Desktop..."
  open -a Docker
  echo -n "  Waiting for Docker daemon"
  until docker info &>/dev/null 2>&1; do
    echo -n "."
    sleep 2
  done
  echo
  ok "Docker is ready"
else
  ok "Docker is already running"
fi

# 2. Rebuild the UI image (Next.js is a compiled artifact) then bring the stack up.
#    The API uses a source-code volume mount + --reload so no rebuild is needed there.
log "\nBuilding UI image..."
docker compose build ui 2>&1 | grep -E "Built|cached|CACHED|=>|error|Error" || true

log "\nStarting containers..."
docker compose up -d 2>&1 | grep -E "Started|Running|Healthy|Created|Warning" || true

# 3. Wait for the API healthcheck
log "\nWaiting for API to be healthy..."
echo -n "  "
attempts=0
until curl -sf http://localhost:8000/api/v1/health &>/dev/null; do
  echo -n "."
  sleep 3
  attempts=$((attempts + 1))
  if [ $attempts -ge 40 ]; then
    echo
    fail "API did not become healthy in time. Run: docker compose logs api"
  fi
done
echo
ok "API is healthy"

# 4. Print container status
log "\nContainer status:"
docker compose ps --format "table {{.Name}}\t{{.Status}}\t{{.Ports}}" 2>/dev/null | \
  sed 's/healthoyster-//g' | sed 's/-1\t/\t/g'

# 5. Done
echo
echo -e "${BOLD}─────────────────────────────────────${RESET}"
echo -e "${GREEN}${BOLD}HealthOyster is online${RESET}"
echo
echo -e "  UI        →  ${BOLD}http://localhost:3000${RESET}  (login: admin / admin)"
echo -e "  API docs  →  ${BOLD}http://localhost:8000/docs${RESET}"
echo -e "  Pipelines →  ${BOLD}http://localhost:3000/pipelines${RESET}"
echo -e "  Audit log →  ${BOLD}http://localhost:3000/audit${RESET}"
echo
