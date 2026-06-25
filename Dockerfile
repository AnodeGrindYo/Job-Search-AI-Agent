# syntax=docker/dockerfile:1.7

FROM node:22-bookworm-slim AS ui_builder
WORKDIR /build/ui
COPY ui/package.json ui/package-lock.json ./
RUN npm ci
COPY ui/ ./
RUN npm run build

FROM python:3.11-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    FASTJOBCRAWLER_OBSERVABILITY_STACK_AUTOSTART=0

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ca-certificates \
        curl \
        libgl1 \
        libglib2.0-0 \
        libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml project_brief.md ./
COPY src ./src
COPY docs ./docs
COPY tracking ./tracking
COPY demo ./demo
COPY infra ./infra
COPY --from=ui_builder /build/ui/dist ./ui/dist

RUN python -m pip install --upgrade pip setuptools wheel \
    && python -m pip install .

RUN mkdir -p /app/var /app/user_data /app/.tmp/logs

VOLUME ["/app/var", "/app/user_data"]

EXPOSE 8420

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD curl -fsS http://127.0.0.1:8420/api/v1/health || exit 1

CMD ["fastjobcrawler", "--root-dir", "/app", "--confirm-live-action", "serve", "--host", "0.0.0.0", "--port", "8420"]
