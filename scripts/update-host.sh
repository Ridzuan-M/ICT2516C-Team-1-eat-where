#!/usr/bin/env bash
# Apply Ubuntu security patches + update Docker Engine on the EC2 host.
#
# Supports two modes:
#   check  — Reports pending updates (read-only, safe).
#   apply  — Applies all pending apt upgrades after manual review.
#
# Docker updates come from Docker's official apt repository (configured by
# bootstrap.sh), so `apt upgrade` picks up the latest stable Docker Engine.
#
# Usage:
#   ./scripts/update-host.sh check
#   ./scripts/update-host.sh apply
set -euo pipefail

MODE="${1:-check}"

if [ "$MODE" = "check" ]; then
  echo "==> Checking for pending updates..."

  sudo apt-get update -qq

  PENDING=$(apt list --upgradable 2>/dev/null | grep -c / || true)

  if [ "$PENDING" -gt 0 ]; then
    echo ""
    echo "    $PENDING package(s) pending upgrade:"
    apt list --upgradable 2>/dev/null
    echo ""
    echo "    Current Docker: $(apt list --installed 2>/dev/null | grep docker-ce | head -1 || echo 'not found')"
    echo "    Candidate:      $(apt-cache policy docker-ce 2>/dev/null | grep Candidate | head -1 || echo 'n/a')"

    if [ -f /var/run/reboot-required ]; then
      echo "    NOTE: A reboot is already pending from a previous update."
    fi

    echo ""
    echo "    To apply these updates, run: ./scripts/update-host.sh apply"
    exit 1
  else
    echo "    No pending updates. System is current."
    echo "    Docker:  $(docker --version 2>/dev/null || echo 'n/a')"
    echo "    Kernel:  $(uname -r)"
    exit 0
  fi

elif [ "$MODE" = "apply" ]; then
  echo "==> Applying host updates..."

  sudo apt-get update -qq

  PENDING=$(apt list --upgradable 2>/dev/null | grep -c / || true)

  if [ "$PENDING" -gt 0 ]; then
    echo "    Upgrading $PENDING package(s)..."
    apt list --upgradable 2>/dev/null
    echo ""

    sudo apt-get upgrade -y -qq
    echo "    Done. $PENDING package(s) upgraded."
  else
    echo "    No package upgrades to apply."
  fi

  echo "    Docker:  $(apt list --installed 2>/dev/null | grep docker-ce | head -1 || echo 'not found')"

  if [ -f /var/run/reboot-required ]; then
    echo ""
    echo "    WARNING: A reboot is required (kernel or core library updated)."
    echo "    Schedule a maintenance window and run: sudo reboot"
  fi

  echo "==> Pruning unused Docker images..."
  docker image prune -f 2>/dev/null || true

  echo ""
  echo "Update complete."
  echo "    Kernel:  $(uname -r)"
  echo "    Uptime:  $(uptime -p)"

else
  echo "Usage: $0 {check|apply}" >&2
  exit 2
fi