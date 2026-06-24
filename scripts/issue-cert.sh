#!/usr/bin/env bash
# Issue a browser-trusted Let's Encrypt certificate for this EC2 host using a
# free sslip.io hostname (no domain purchase required), and install it where
# Nginx reads it. Run this ON THE AWS VM.
#
# Prerequisites:
#   * Docker + the Eat Where? stack deployed on the VM.
#   * Ports 80 and 443 open in BOTH the AWS Security Group and UFW.
#     (Port 80 is needed for the Let's Encrypt HTTP-01 challenge.)
#
# Usage:
#   ./scripts/issue-cert.sh you@example.com
#
# Renewal: Let's Encrypt certs last 90 days — just re-run this script, or add a
# monthly cron entry calling it.
set -euo pipefail

EMAIL="${1:-}"
if [ -z "$EMAIL" ]; then
  echo "Usage: $0 <email-for-letsencrypt-notices> [public-ip]" >&2
  exit 1
fi

# Compose project name -> the certs volume created by docker-compose.yml.
CERT_VOLUME="eatwhere_nginx_certs"

# --- Determine the public IPv4 ---
# Prefer an explicit argument; otherwise ask an external service (IMDS is often
# blocked on locked-down VMs, so we don't rely on it).
PUBLIC_IP="${2:-}"
if [ -z "$PUBLIC_IP" ]; then
  PUBLIC_IP=$(curl -s --max-time 10 https://checkip.amazonaws.com | tr -d '[:space:]' || true)
fi

if [ -z "$PUBLIC_IP" ]; then
  echo "Could not determine the public IP automatically." >&2
  echo "Pass it explicitly: $0 $EMAIL <public-ip>" >&2
  exit 1
fi

# sslip.io resolves <ip-with-dashes>.sslip.io -> that IP, no DNS setup needed.
HOST="${PUBLIC_IP//./-}.sslip.io"
echo "==> Issuing certificate for: $HOST"

# --- Free port 80 for the standalone ACME challenge ---
echo "==> Stopping Nginx to free port 80..."
docker compose -f docker-compose.yml stop nginx || true

# --- Obtain the certificate (Certbot standalone binds :80 itself) ---
docker run --rm \
  -p 80:80 \
  -v letsencrypt:/etc/letsencrypt \
  certbot/certbot certonly \
    --standalone \
    --non-interactive --agree-tos \
    --email "$EMAIL" \
    -d "$HOST"

# --- Install the cert into the Nginx certs volume under the expected names ---
echo "==> Installing certificate into volume $CERT_VOLUME..."
docker run --rm \
  -v letsencrypt:/etc/letsencrypt \
  -v "$CERT_VOLUME":/out \
  alpine sh -c "
    cp /etc/letsencrypt/live/$HOST/fullchain.pem /out/server.crt &&
    cp /etc/letsencrypt/live/$HOST/privkey.pem  /out/server.key &&
    chmod 644 /out/server.crt /out/server.key &&
    chown 101:101 /out/server.crt /out/server.key
  "

# --- Bring Nginx back up; it now serves the trusted cert ---
echo "==> Restarting Nginx..."
docker compose -f docker-compose.yml up -d nginx

echo ""
echo "Done. Your site is now reachable over trusted HTTPS at:"
echo "    https://$HOST"
