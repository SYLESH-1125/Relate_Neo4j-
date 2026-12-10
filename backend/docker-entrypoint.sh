#!/bin/sh
set -e

# apply database migrations before serving so a single-container host boots a valid schema
alembic upgrade head

# The Company Brain graph is an embedded Relate store, and a Relate store accepts exactly one
# writing process. More than one uvicorn worker would leave every extra worker without a graph.
if [ "${WEB_CONCURRENCY:-1}" != "1" ]; then
  echo "WEB_CONCURRENCY=${WEB_CONCURRENCY} ignored: the embedded Relate store needs a single worker." >&2
fi
mkdir -p "$(dirname "${RELATE_STORE_PATH:-/data/relate/bhumi_company_brain.rl}")"

# honour the platform-provided $PORT (Render, Railway, Fly, …); default to 8000 locally
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}" --workers 1
