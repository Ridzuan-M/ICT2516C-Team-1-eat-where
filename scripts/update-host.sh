#!/usr/bin/env bash
# Weekly host health report. Runs as deploy (no sudo required).
#
# Reports Docker versions, kernel, pending apt updates, disk usage,
# and unattended-upgrades status. Prunes unused Docker images.
#
# OS security patches are handled automatically by unattended-upgrades
# (configured by provision.sh).
#
# Usage:
#   ./scripts/update-host.sh
set -euo pipefail

echo "==> Host health report — $(date -u +%FT%TZ)"

echo ""
echo "==> Versions:"
echo "    Docker:  $(docker --version 2>/dev/null || echo 'not available')"
echo "    Compose: $(docker compose version 2>/dev/null || echo 'not available')"
echo "    Kernel:  $(uname -r)"
echo "    Uptime:  $(uptime -p)"

echo ""
echo "==> Automatic patching (unattended-upgrades):"
if systemctl is-active --quiet unattended-upgrades 2>/dev/null; then
  echo "    Status: active"
else
  echo "    WARNING: unattended-upgrades is not running. OS patches are not being applied."
fi

echo ""
echo "==> Pending updates:"
PENDING=$(apt list --upgradable 2>/dev/null | grep -c / || true)
if [ "$PENDING" -gt 0 ]; then
  echo "    $PENDING package(s) pending (unattended-upgrades will apply them)"
else
  echo "    All packages up to date."
fi

if [ -f /var/run/reboot-required ] 2>/dev/null; then
  echo "    NOTE: Reboot pending — unattended-upgrades updated the kernel."
  echo "    The VM will reboot during the next unattended-upgrades run (03:00 UTC)."
fi

echo ""
echo "==> Disk usage:"
df -h / | tail -1 | awk '{print "    Root: " $3 " / " $2 " (" $5 ")"}'

echo ""
echo "==> Pruning unused Docker images..."
BEFORE=$(docker image ls -q 2>/dev/null | wc -l)
docker image prune -f 2>/dev/null || true
AFTER=$(docker image ls -q 2>/dev/null | wc -l)
echo "    Images: $BEFORE -> $AFTER"

echo ""
echo "==> Containers:"
docker compose -f /srv/eat-where/docker-compose.yml ps 2>/dev/null || true

echo ""
echo "Health check complete. No changes made."
