# Relate by Neo4j Hackathon — submission notes

| | |
| --- | --- |
| **Project** | BHUMI — Bharat Hub for Unified Mining Intelligence |
| **Repository** | https://github.com/SYLESH-1125/Relate_Neo4j- |
| **Graph engine** | Relate (`relate-db==1.6.0`), embedded in the FastAPI process |
| **Relate store** | `RELATE_STORE_PATH` — `/data/relate/bhumi_company_brain.rl` in Docker (named volume `relate_data`) |
| **Seed graph** | 43 nodes, 60 relationships ([`docs/relate/company-brain-seed-export.json`](docs/relate/company-brain-seed-export.json)) |
| **Demo script** | [`docs/relate/DEMO.md`](docs/relate/DEMO.md) |
| **Live deployment** | None published. `render.yaml` and `frontend/vercel.json` are ready, but no URL is claimed. |

## Government problem and hackathon build

BHUMI was built from **12 November to 10 December 2026** during the **Relate by Neo4j Hackathon**
to address a government mining-sector problem: information about projects, people, decisions and
supporting documents is fragmented, making it hard for officials to trace accountability and
prepare evidence-backed parliamentary responses. Using **Relate**, Neo4j's embedded graph
database, we built a Company Brain that connects this information and shows the relationship path,
source documents and query behind its answers.

## What to demo

1. `GET /health` → `"graph":"relate"`, `graph_store.file_backed: true`,
   `deployment_persistence: "volume"` (Docker), node and relationship counts.
2. **Company Brain** (`/brain`) — ask *Who owns the ECL offtake variance issue and what decision
   supports the response?*; show tool, path, sources and Cypher.
3. *What knowledge gaps exist in the graph?*
4. Record a decision, restart the API container, show it is still there.

## How the Company Brain answers

Rule-based intent classification → one named graph tool → fixed parameterized Cypher on Relate →
templated answer with path and sources. No LLM is called for a Company Brain answer.

## Deploy

- Docker: `docker-compose.yml` (dev) / `docker-compose.prod.yml` — the API mounts the
  `relate_data` volume at `/data/relate`. Single worker only. `docker compose down` keeps the
  volume; `down -v` deletes it.
- Render: `render.yaml` + `backend/Dockerfile.free`. Option A (free, as shipped): ephemeral
  filesystem, re-seeded on each boot, runtime writes lost on restart. Option B (paid): disk at
  `/data/relate`. See [`docs/DEPLOY-RENDER-SUPABASE.md`](docs/DEPLOY-RENDER-SUPABASE.md).
- Vercel: `NEXT_PUBLIC_DEMO_MODE=false` and `NEXT_PUBLIC_API_URL=<deployed API URL>`.

## Checks

- Backend: `cd backend && JWT_SECRET=test pytest -v` (real Relate stores).
- Frontend: `cd frontend && npm ci && npm run lint && npm run build`.
- CI: `.github/workflows/ci.yml` runs both plus `docker compose config` and the image builds.
