#!/usr/bin/env bash
# Idempotent bootstrap for the EC2 VM. Safe to run repeatedly: it brings a bare
# Ubuntu host to a running Eat Where? stack. It does NOT create secrets (.env) —
# that is the one step a human must do (SR-10).
#
# Docker Engine is installed from Docker's official apt repository (not Ubuntu's
# docker.io package) so the VM always runs the latest stable Docker Engine.
#
# Usage on the VM:
#   # fresh host (repo not yet cloned):
#   REPO_URL=<git-url> bash bootstrap.sh
#   # or, when already inside the cloned repo:
#   ./scripts/bootstrap.sh
set -euo pipefail

APP_DIR="/srv/eat-where"
REPO_URL="${REPO_URL:-}"

# ---- [1/5] Update system packages ----
echo "==> [1/5] Applying system updates..."
sudo apt-get update -qq
sudo apt-get upgrade -y -qq

# ---- [2/5] Install Docker Engine (if not present) ----
echo "==> [2/5] Checking Docker Engine..."

if command -v docker >/dev/null 2>&1 && docker compose version >/dev/null 2>&1; then
  echo "    Docker $(docker --version) already installed — skipping."
else
  echo "    Docker not found — installing from official apt repository..."

  # Remove conflicting packages
  for pkg in docker.io docker-doc docker-compose docker-compose-v2 podman-docker containerd runc; do
    sudo apt-get remove -y -qq "$pkg" 2>/dev/null || true
  done

  # Prerequisites
  sudo apt-get install -y -qq ca-certificates curl

  # Add Docker's official GPG key and apt repository (idempotent)
  if [ ! -f /etc/apt/keyrings/docker.asc ]; then
    sudo install -m 0755 -d /etc/apt/keyrings
    sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg \
      -o /etc/apt/keyrings/docker.asc
    sudo chmod a+r /etc/apt/keyrings/docker.asc
  fi

  if [ ! -f /etc/apt/sources.list.d/docker.sources ]; then
    sudo tee /etc/apt/sources.list.d/docker.sources > /dev/null <<EOF
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: $(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}")
Components: stable
Architectures: $(dpkg --print-architecture)
Signed-By: /etc/apt/keyrings/docker.asc
EOF
  fi

  sudo apt-get update -qq

  sudo apt-get install -y -qq \
    docker-ce \
    docker-ce-cli \
    containerd.io \
    docker-buildx-plugin \
    docker-compose-plugin

  sudo usermod -aG docker "$USER"
  echo "    Docker Engine installed (official repo)."

  if ! docker compose version >/dev/null 2>&1; then
    echo "ERROR: the 'docker compose' plugin is not available." >&2
    exit 1
  fi
fi

# ---- [3/5] Enable unattended-upgrades ----
echo "==> [3/5] Enabling unattended-upgrades (automatic security patches)..."
if ! dpkg -l unattended-upgrades >/dev/null 2>&1; then
  sudo apt-get install -y -qq unattended-upgrades
  sudo dpkg-reconfigure -f noninteractive unattended-upgrades
  echo "    unattended-upgrades installed and enabled."
else
  echo "    unattended-upgrades already installed."
fi

# ---- [4/5] Clone/verify the repository ----
echo "==> [4/5] Ensuring repository at $APP_DIR..."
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

# ---- [5/5] Verify secrets, start stack ----
echo "==> [5/5] Checking secrets (.env)..."
if [ ! -f .env ]; then
  echo "ERROR: .env not found in $APP_DIR." >&2
  echo "  Create it from the template and fill in real secrets:" >&2
  echo "    cp .env.example .env && nano .env" >&2
  echo "  (Secrets are never stored in the repo — SR-10.)" >&2
  exit 1
fi

echo "==> Starting stack (production config)..."
docker compose -f docker-compose.yml up -d --build
docker compose -f docker-compose.yml ps

echo ""
echo "Bootstrap complete. Next steps:"
echo "  - Issue a trusted TLS certificate:  ./scripts/issue-cert.sh you@example.com"
echo "  - If Docker was just installed, log out and back in for group membership."
