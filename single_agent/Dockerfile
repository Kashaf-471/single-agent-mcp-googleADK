# syntax=docker/dockerfile:1
FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# System deps kept minimal on purpose; add build-essential only if a
# dependency needs to compile from source on your platform
COPY requirements.txt .
RUN pip install --break-system-packages -r requirements.txt

COPY . .

# Runs as non-root
RUN useradd -m appuser
USER appuser

EXPOSE 8080

# Cloud Run / Agent Engine both expect the app to read $PORT; default to
# 8080 for local `docker run`
ENV PORT=8080
CMD ["sh", "-c", "uvicorn server:app --host 0.0.0.0 --port ${PORT}"]
