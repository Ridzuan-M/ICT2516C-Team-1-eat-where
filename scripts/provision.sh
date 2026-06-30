#!/usr/bin/env bash
# One-time OS provisioning for the Eat Where? EC2 VM.
# Run ONCE as the admin user (has sudo) on a fresh Ubuntu host.
# This script is never called from CI — it's a manual setup step.
#
# What it does:
#   1. Apply all pending system updates
#   2. Install Docker Engine from Docker's official apt repository
#   3. Add the deploy user to the docker group
#   4. Configure unattended-upgrades for automatic daily patching
#      (security + regular + Docker CE updates, auto-reboot 03:00 UTC)
#
# Usage:
#   sudo bash scripts/provision.sh <deploy-username>
#
# Example:
#   sudo bash scripts/provision.sh deploy
set -euo pipefail

DEPLOY_USER="${1:-}"

if [ -z "$DEPLOY_USER" ]; then
  echo "Usage: $0 <deploy-username>" >&2
  echo "Example: $0 deploy" >&2
  exit 1
fi

if ! id "$DEPLOY_USER" >/dev/null 2>&1; then
  echo "ERROR: user '$DEPLOY_USER' does not exist. Create it first:" >&2
  echo "  sudo useradd -m -s /bin/bash $DEPLOY_USER" >&2
  echo "  sudo usermod -aG docker $DEPLOY_USER" >&2
  exit 1
fi

echo "==> Provisioning OS for Eat Where?"
echo "    Deploy user: $DEPLOY_USER"
echo ""

# ---- [1/5] Apply all pending system updates ----
echo "==> [1/5] Applying system updates..."
apt-get update -qq
apt-get upgrade -y -qq
echo "    System up to date."

# ---- [2/5] Install Docker Engine from official apt repository ----
echo "==> [2/5] Installing Docker Engine (official repo)..."

# Remove conflicting packages
for pkg in docker.io docker-doc docker-compose docker-compose-v2 podman-docker containerd runc; do
  apt-get remove -y -qq "$pkg" 2>/dev/null || true
done

# Prerequisites
apt-get install -y -qq ca-certificates curl

# Docker's official GPG key (idempotent)
if [ ! -f /etc/apt/keyrings/docker.asc ]; then
  install -m 0755 -d /etc/apt/keyrings
  curl -fsSL https://download.docker.com/linux/ubuntu/gpg \
    -o /etc/apt/keyrings/docker.asc
  chmod a+r /etc/apt/keyrings/docker.asc
  echo "    Docker GPG key added."
fi

# Docker apt repository
if [ ! -f /etc/apt/sources.list.d/docker.sources ]; then
  tee /etc/apt/sources.list.d/docker.sources > /dev/null <<EOF
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: $(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}")
Components: stable
Architectures: $(dpkg --print-architecture)
Signed-By: /etc/apt/keyrings/docker.asc
EOF
  echo "    Docker apt repository added."
fi

apt-get update -qq

apt-get install -y -qq \
  docker-ce \
  docker-ce-cli \
  containerd.io \
  docker-buildx-plugin \
  docker-compose-plugin

echo "    Docker Engine installed."

# ---- [3/5] Add deploy user to docker group ----
echo "==> [3/5] Adding $DEPLOY_USER to docker group..."
usermod -aG docker "$DEPLOY_USER"
echo "    $DEPLOY_USER added to docker group (takes effect on next login)."

# ---- [4/5] Configure unattended-upgrades ----
echo "==> [4/5] Configuring unattended-upgrades..."

apt-get install -y -qq unattended-upgrades

# AWS EC2 Ubuntu have existing configuration in /etc/apt/apt.conf.d$  ls
# 01-vendor-ubuntu  10periodic      20apt-esm-hook.conf  20auto-upgrades  20snapd.conf  50command-not-found    70debconf      99update-notifier
# 01autoremove      15update-stamp  20archive            20packagekit     50appstream   50unattended-upgrades  99needrestart
# All we need to do is override the default policy with our own in 52unattended-upgrades.
# Production policy: all origins (incl. Docker CE), auto-reboot 03:00 if kernel/Docker update requires it. Skip reboot if users are logged in. 
tee /etc/apt/apt.conf.d/52unattended-upgrades > /dev/null <<'EOF'
// Eat Where? — production unattended-upgrades policy.
//
// Applies all security + regular updates (including Docker CE from
// Docker's official repo). Reboots automatically between 03:00-04:00 UTC
// if a kernel or Docker daemon update requires it.

Unattended-Upgrade::Allowed-Origins {
    "${distro_id}:${distro_codename}";
    "${distro_id}:${distro_codename}-security";
    "${distro_id}ESMApps:${distro_codename}-apps-security";
    "${distro_id}ESM:${distro_codename}-infra-security";
    "Docker:${distro_codename}";
};

// Prevent disk bloat on small EC2 instances.
Unattended-Upgrade::Remove-Unused-Kernel-Packages "true";
Unattended-Upgrade::Remove-Unused-Dependencies  "true";

// Reboot if needed, 03:00-04:00 UTC only. Skip if users are logged in.
Unattended-Upgrade::Automatic-Reboot "true";
Unattended-Upgrade::Automatic-Reboot-Time "19:00";
Unattended-Upgrade::Automatic-Reboot-WithUsers "false";
EOF

systemctl enable --now unattended-upgrades.service

echo "    unattended-upgrades configured (daily, all origins incl. Docker CE)."
echo "    Auto-reboot: 03:00 UTC if kernel/Docker update requires it."

# ---- [5/5] Verify ----
echo ""
echo "==> [5/5] Verification:"
echo "    Docker:  $(docker --version)"
echo "    Compose: $(docker compose version)"
echo "    unattended-upgrades: $(systemctl is-active unattended-upgrades)"

echo ""
echo "Provisioning complete."
echo ""
echo "Next step: run bootstrap.sh to deploy the application stack via CI."
