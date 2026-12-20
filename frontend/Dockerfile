# syntax=docker/dockerfile:1.7

FROM node:24-alpine@sha256:06d7adf3e0ef61a13f1d28682726366f97a15aa1888c934d3ecec86c33918b53 AS builder

WORKDIR /app

COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

COPY frontend/ ./
RUN npm run build

FROM nginxinc/nginx-unprivileged:1.31.7-alpine@sha256:b5047b9b76845eac124358373c6852377c52e4b05834a47647e955dd91cb8f1e AS runtime

ARG APP_VERSION=0.1.0
ARG APP_REVISION=unknown

LABEL org.opencontainers.image.title="TFEMngr web" \
      org.opencontainers.image.version="$APP_VERSION" \
      org.opencontainers.image.revision="$APP_REVISION" \
      org.opencontainers.image.description="TFEMngr SPA and TLS reverse proxy"

USER root
# Refresh the Alpine package index and upgrade OS packages when this layer is built.
# Bump the refresh label to bypass a stale cached layer when the security scan finds new fixes.
RUN echo "Alpine OS package refresh 2026-12-20" \
    && apk upgrade --no-cache \
    && apk add --no-cache openssl \
    && mkdir -p /certs \
    && chown 101:101 /certs
USER 101

COPY --from=builder /app/dist /usr/share/nginx/html
COPY deploy/nginx.conf /etc/nginx/conf.d/default.conf
COPY deploy/security-headers.conf /etc/nginx/security-headers.conf
COPY --chmod=755 deploy/tls-init.sh /usr/local/bin/tls-init

EXPOSE 8080 8443

HEALTHCHECK --interval=10s --timeout=3s --start-period=5s --retries=5 \
    CMD wget -q -O /dev/null http://127.0.0.1:8080/ || exit 1
