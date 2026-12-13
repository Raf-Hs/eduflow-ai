# syntax=docker/dockerfile:1
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements ./backend/requirements
RUN pip install \
    -r backend/requirements/base.txt \
    -r backend/requirements/agents.txt \
    -r backend/requirements/ml.txt

COPY backend ./backend
COPY ml ./ml
COPY pipelines ./pipelines
COPY scripts ./scripts
COPY docs ./docs
COPY pyproject.toml ./

RUN useradd --create-home --uid 1000 eduflow \
    && mkdir -p /app/data /app/ml/models \
    && chown -R eduflow:eduflow /app
USER eduflow

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD curl -fsS http://localhost:8000/api/v1/health || exit 1

CMD ["uvicorn", "app.main:app", "--app-dir", "backend", "--host", "0.0.0.0", "--port", "8000"]
