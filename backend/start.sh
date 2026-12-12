#!/bin/sh

set -eu

echo "Running database migrations..."
alembic upgrade head

echo "Starting FastAPI..."

if [ "${APP_ENV:-development}" = "development" ]; then
    exec uvicorn app.main:app \
        --host 0.0.0.0 \
        --port "${PORT:-8000}" \
        --reload
fi

exec uvicorn app.main:app \
    --host 0.0.0.0 \
    --port "${PORT:-8000}"
