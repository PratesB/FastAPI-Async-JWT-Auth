#!/bin/bash

echo "Wait for Postgres to be ready..."
until pg_isready -h db -p 5432 -U $POSTGRES_USER; do
  echo "Postgres is not ready yet - waiting.."
  sleep 2
done
echo "PostgreSQL is ready!"

echo "Checking Alembic migrations..."
if [ -z "$(ls -A alembic/versions/)" ]; then
  echo "No migrations found. Generating initial migration..."
  alembic revision --autogenerate -m "create initial tables"
fi

echo "Applying Alembic migrations..."
alembic upgrade head

echo "Starting FastAPI with Uvicorn..."
exec uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload