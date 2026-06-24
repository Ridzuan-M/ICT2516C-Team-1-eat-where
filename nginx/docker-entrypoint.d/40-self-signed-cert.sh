#!/bin/sh
# Generates a self-signed certificate for local development if no cert is
# present. In production on EC2, mount a real cert (e.g. Let's Encrypt) into
# /etc/nginx/certs to override this.
set -e

CERT_DIR=/etc/nginx/certs

if [ ! -f "$CERT_DIR/server.crt" ] || [ ! -f "$CERT_DIR/server.key" ]; then
    echo "[entrypoint] No TLS cert found — generating self-signed cert for development."
    openssl req -x509 -nodes -newkey rsa:2048 -days 365 \
        -keyout "$CERT_DIR/server.key" \
        -out "$CERT_DIR/server.crt" \
        -subj "/C=SG/O=EatWhere/CN=localhost" 2>/dev/null
    echo "[entrypoint] Self-signed cert generated at $CERT_DIR."
else
    echo "[entrypoint] Existing TLS cert found — using it."
fi
