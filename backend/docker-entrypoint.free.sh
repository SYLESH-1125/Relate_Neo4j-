#!/bin/sh
set -e

# Render has no IPv6 egress to Supabase "direct" db.*.supabase.co — Session pooler is required.
case "${DATABASE_URL:-}" in
  *@db.*.supabase.co*)
    echo "ERROR: DATABASE_URL uses Supabase DIRECT host (db.*.supabase.co)." >&2
    echo "Render cannot reach it (Network is unreachable / Errno 101)." >&2
    echo "Supabase → Connect → Connection pooling → Session mode → copy URI." >&2
    echo "Host must be *.pooler.supabase.com and user postgres.<project-ref>." >&2
    exit 1
    ;;
esac

# The Company Brain graph is embedded (Relate) — no graph server to start.
mkdir -p "$(dirname "${RELATE_STORE_PATH:-/data/relate/bhumi_company_brain.rl}")"

if ! alembic upgrade head; then
  echo "Database migration failed. Check pooler URL, DATABASE_SSL=true, and logs above." >&2
  exit 1
fi
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}" --workers 1
