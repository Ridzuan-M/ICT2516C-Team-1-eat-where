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
  echo "Usage: $0 <email-for-letsencrypt-notices>" >&2
  exit 1
fi

# Compose project name -> the certs volume created by docker-compose.yml.
CERT_VOLUME="eatwhere_nginx_certs"

# --- Detect this instance's public IPv4 via IMDSv2 ---
TOKEN=$(curl -s -X PUT "http://169.254.169.254/latest/api/token" \
  -H "X-aws-ec2-metadata-token-ttl-seconds: 60" || true)
PUBLIC_IP=$(curl -s -H "X-aws-ec2-metadata-token: $TOKEN" \
  http://169.254.169.254/latest/meta-data/public-ipv4 || true)

if [ -z "$PUBLIC_IP" ]; then
  echo "Could not auto-detect public IP from instance metadata." >&2
  echo "Pass it manually by editing this script if needed." >&2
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
