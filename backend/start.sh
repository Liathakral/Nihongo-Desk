#!/bin/sh

set -eu

echo "Running database migrations..."
alembic upgrade head

echo "Starting FastAPI..."

# Compose explicitly sets APP_ENV=development for local hot reload.
# Default to production behavior when APP_ENV is not provided.
if [ "${APP_ENV:-production}" = "development" ]; then
    exec uvicorn app.main:app \
        --host 0.0.0.0 \
        --port "${PORT:-8000}" \
        --reload
fi

exec uvicorn app.main:app \
    --host 0.0.0.0 \
    --port "${PORT:-8000}"
