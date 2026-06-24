#!/usr/bin/env bash
# Idempotent bootstrap for the EC2 VM. Safe to run repeatedly: it brings a host
# to a running Eat Where? stack. It does NOT create secrets (.env) — that is the
# one step a human must do, because secrets are never stored in the repo (SR-10).
#
# Usage on the VM:
#   # fresh host (repo not yet cloned):
#   REPO_URL=<git-url> bash bootstrap.sh
#   # or, when already inside the cloned repo:
#   ./scripts/bootstrap.sh
set -euo pipefail

APP_DIR="/srv/eat-where"
REPO_URL="${REPO_URL:-}"

echo "==> [1/4] Checking Docker..."
if ! command -v docker >/dev/null 2>&1; then
  echo "ERROR: Docker is not installed." >&2
  echo "  Ubuntu: sudo apt-get update && sudo apt-get install -y docker.io docker-compose-plugin" >&2
  exit 1
fi
if ! docker compose version >/dev/null 2>&1; then
  echo "ERROR: the 'docker compose' plugin is not available." >&2
  exit 1
fi

echo "==> [2/4] Ensuring repository at $APP_DIR..."
if [ ! -d "$APP_DIR/.git" ]; then
  if [ -z "$REPO_URL" ]; then
    echo "ERROR: $APP_DIR is not a git checkout and REPO_URL is not set." >&2
    echo "  Re-run with: REPO_URL=<git-url> bash bootstrap.sh" >&2
    exit 1
  fi
  echo "    cloning $REPO_URL"
  sudo mkdir -p "$APP_DIR"
  sudo chown "$(id -u):$(id -g)" "$APP_DIR"
  git clone "$REPO_URL" "$APP_DIR"
fi
cd "$APP_DIR"

echo "==> [3/4] Checking secrets (.env)..."
if [ ! -f .env ]; then
  echo "ERROR: .env not found in $APP_DIR." >&2
  echo "  Create it from the template and fill in real secrets:" >&2
  echo "    cp .env.example .env && nano .env" >&2
  echo "  (Secrets are never stored in the repo — SR-10.)" >&2
  exit 1
fi

echo "==> [4/4] Starting stack (production config)..."
docker compose -f docker-compose.yml up -d --build
docker compose -f docker-compose.yml ps

echo ""
echo "Bootstrap complete. On a new host, issue a trusted TLS certificate:"
echo "  ./scripts/issue-cert.sh you@example.com"
