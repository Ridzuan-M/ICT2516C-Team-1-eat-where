# Multi-stage: build the React SPA, then serve it from an UNPRIVILEGED nginx
# (uid 101, non-root — §7). Per Report 1 §8.2, Nginx serves the React frontend;
# there is no separate frontend container. Build context is the repo root
# (see docker-compose.yml), so paths below are repo-relative.

# ---- Stage 1: build the frontend ----
FROM node:24-alpine AS build
WORKDIR /build
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN VITE_USE_MOCKS=false npm run build   # disable mock API (SR-09)

# ---- Stage 2: serve via nginx ----
FROM nginxinc/nginx-unprivileged:1.27-alpine

USER root

# openssl is needed by the entrypoint to generate a dev self-signed cert.
RUN apk add --no-cache openssl

# Proxy + TLS + rate-limit + security-header config.
COPY nginx/default.conf /etc/nginx/conf.d/default.conf

# Built React assets become the static site root.
COPY --from=build /build/dist /usr/share/nginx/html

# Generates a self-signed cert on first start if none is mounted.
COPY nginx/docker-entrypoint.d/40-self-signed-cert.sh /docker-entrypoint.d/40-self-signed-cert.sh

RUN mkdir -p /etc/nginx/certs \
    && chown -R 101:101 /etc/nginx/certs /usr/share/nginx/html \
    && chmod +x /docker-entrypoint.d/40-self-signed-cert.sh

USER 101

EXPOSE 8080 8443
