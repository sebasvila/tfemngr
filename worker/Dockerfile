# syntax=docker/dockerfile:1.7
# Legacy standalone worker image. Compose and CI run the worker from the API image.

FROM python:3.13-slim@sha256:d98cc29d3266e535dd9da1099688d9cb3ca4753813571e071763d17725460962 AS builder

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

FROM python:3.13-slim@sha256:d98cc29d3266e535dd9da1099688d9cb3ca4753813571e071763d17725460962 AS runtime

ARG APP_VERSION=0.1.0
ARG APP_REVISION=unknown

LABEL org.opencontainers.image.title="TFEMngr worker" \
      org.opencontainers.image.version="$APP_VERSION" \
      org.opencontainers.image.revision="$APP_REVISION" \
      org.opencontainers.image.description="TFEMngr outbox and email worker"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH"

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
