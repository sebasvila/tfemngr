# syntax=docker/dockerfile:1.7
# Legacy standalone worker image. Compose and CI run the worker from the API image.

FROM python:3.13-slim@sha256:09a17cad02668ae61ece136b4fd36ac3849e14f670ebedb637ea3e15580525bc AS builder

ENV PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY pyproject.toml README.md ./
COPY backend ./backend
COPY worker ./worker

RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir . \
    && rm -rf /opt/venv/lib/python3.13/site-packages/pip* \
              /opt/venv/lib/python3.13/site-packages/setuptools* \
              /opt/venv/bin/pip*

FROM python:3.13-slim@sha256:09a17cad02668ae61ece136b4fd36ac3849e14f670ebedb637ea3e15580525bc AS runtime

ARG APP_VERSION=0.1.0
ARG APP_REVISION=unknown

LABEL org.opencontainers.image.title="TFEMngr worker" \
      org.opencontainers.image.version="$APP_VERSION" \
      org.opencontainers.image.revision="$APP_REVISION" \
      org.opencontainers.image.description="TFEMngr outbox and email worker"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH"

# Patch the base image OS packages: the pinned debian tag ships outdated OS
# packages (including glibc, OpenSSL, and shadow-utils) that no longer pass
# the container security scan. Keep the upgrade in one layer so the scanned
# image carries the fixed packages.
RUN apt-get update \
    && apt-get upgrade --yes --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

RUN rm -rf /usr/local/lib/python3.13/site-packages/pip* \
           /usr/local/lib/python3.13/site-packages/setuptools* \
           /usr/local/bin/pip* \
    && groupadd --system app \
    && useradd --system --gid app --home-dir /app --shell /usr/sbin/nologin app \
    && mkdir -p /app /data /files /backups /run/tfemngr \
    && chown -R app:app /app /data /files /backups /run/tfemngr

WORKDIR /app

COPY --from=builder /opt/venv /opt/venv
COPY --chown=app:app alembic.ini ./alembic.ini
COPY --chown=app:app backend ./backend
COPY --chown=app:app worker ./worker

USER app

HEALTHCHECK --interval=10s --timeout=3s --start-period=5s --retries=5 \
    CMD python -c "import os, time; p = '/run/tfemngr/worker-heartbeat'; raise SystemExit(0 if os.path.exists(p) and time.time() - os.path.getmtime(p) < 45 else 1)"

CMD ["python", "-m", "worker.main"]
