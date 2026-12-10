# Relate by Neo4j Hackathon — submission notes

| | |
| --- | --- |
| **Project** | BHUMI — Bharat Hub for Unified Mining Intelligence |
| **Repository** | https://github.com/SYLESH-1125/Relate_Neo4j- |
| **Graph engine** | Relate (`relate-db==1.6.0`), embedded in the FastAPI process |
| **Relate store** | `RELATE_STORE_PATH` — `/data/relate/bhumi_company_brain.rl` in Docker |
| **Live deployment** | Not yet deployed on Relate. The earlier hosted demo runs the previous build and is **not** Relate-powered. |
| **Demo video** | Not yet recorded — script in [`docs/relate/DEMO.md`](docs/relate/DEMO.md) |

## What to demo

1. `GET /health` → `"graph":"relate"` with `graph_store` (path, persistence, counts).
2. **Company Brain** (`/brain`) — ask *Who owns the ECL offtake variance issue and what decision supports the response?*; show tool, path, sources and Cypher.
3. *What knowledge gaps exist in the graph?*
4. Record a decision, restart the API, show it is still there.

## Previous work

BHUMI was first built in October 2026 for an earlier graph hackathon (WeMakeDevs), on a different
graph database, in this repository (since renamed). That history is preserved in git. The Relate migration is on branch
`feat/relate-hackathon-migration`; see README §15 for the split between previous work and
hackathon contributions.

## Deploy env

- Docker: `docker-compose.yml` (dev) / `docker-compose.prod.yml` — the API mounts the `relate_data` volume at `/data/relate`. Single worker only.
- Render: `render.yaml` + `backend/Dockerfile.free`. Free plan has no persistent disk — the store is re-seeded on each boot. See [`docs/DEPLOY-RENDER-SUPABASE.md`](docs/DEPLOY-RENDER-SUPABASE.md).
- Vercel: `NEXT_PUBLIC_API_URL=<deployed API URL>`.
