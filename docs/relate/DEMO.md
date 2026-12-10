# Relate demo — script and capture checklist (1–2 minutes)

> **Status: not yet recorded.** This is the script for the Relate-specific demo video. Record it
> against the real running application; do not use screenshots or footage of the previous build.

## Before you record

```bash
cp .env.example .env            # set JWT_SECRET and the DEMO_ADMIN_* pair
docker compose up --build       # Postgres, MinIO, API with embedded Relate → :8000
cd frontend && cp .env.example .env.local && npm install && npm run dev   # → :3000
```

- Start from a clean store so the counts on screen match the seed:
  `docker compose down && docker volume rm <project>_relate_data` (destroys runtime decisions/memories).
- Have three windows ready: browser (app), browser tab on `http://localhost:8000/health`, terminal.

## Script

| # | Time | Show | Say (short) |
| --- | --- | --- | --- |
| 1 | 0:00 | Terminal: `docker compose up` logs — "Company Brain graph: Relate 1.6.0, file store at /data/relate/bhumi_company_brain.rl — … nodes" | "BHUMI's API embeds Relate. No graph server — the graph opens inside the FastAPI process." |
| 2 | 0:08 | `/health` JSON: `"graph":"relate"`, `graph_store.persistent: true`, `layout: "file"`, node/relationship counts | "The store is a single persistent `.rl` file, seeded idempotently on boot." |
| 3 | 0:15 | **Graph explorer** (`/graph`) — Person, Project, Decision, Document, Fact clusters | "People, projects, mines, issues, decisions, documents and facts — all Relate nodes." |
| 4 | 0:25 | **Company Brain** (`/brain`): header reads "Company Brain · Relate embedded graph" + store line. Ask: *Who owns the ECL offtake variance issue and what decision supports the response?* | "A real investigation." |
| 5 | 0:35 | Answer panel: tool `issue_investigation`, **Path** Issue → Project → Vikram Sethi → Decision → PQ log → Fact (page 4), **Cypher** panel | "Six hops in one parameterized Cypher query against Relate. Every hop is a relationship, every claim has a source page." |
| 6 | 0:50 | Ask: *What knowledge gaps exist in the graph?* | "It also says what it can't prove — Land Rehabilitation has no owner, decision or fact." |
| 7 | 1:00 | **Record a decision** form: e.g. "Escalate ECL rake allocation to the Railway Board", decided by Vikram Sethi, based on Parliamentary Question Log, affects House Question Turnaround → Save | "New decisions are written straight into Relate." |
| 8 | 1:10 | Terminal: `docker compose restart backend` (wait for health) | "Restart the API — the process holding the store." |
| 9 | 1:20 | Refresh Company Brain → **Recent decisions** still lists the new decision; optionally ask *Trace the decision Escalate ECL rake allocation to the Railway Board* (use the full title) | "The decision survived the restart: it was persisted in the Relate store, not in memory." |
| 10 | 1:35 | `/health` again — node count is higher than at 0:08 (the new decision and its memory nodes) | "Connected institutional memory that persists — on Relate." |

## Capture checklist

- [ ] Real app, real API (`NEXT_PUBLIC_API_URL` set; the Company Brain header must not say "Preview").
- [ ] `/health` shows `"graph":"relate"` on camera.
- [ ] Path, Sources and Cypher panels visible for the ECL question.
- [ ] Knowledge-gap answer on camera.
- [ ] New decision recorded, API restarted, decision visible after restart.
- [ ] Only the Relate build on screen — no old screenshots or footage.
- [ ] Length 1–2 minutes; upload (YouTube/Vimeo/GitHub attachment) and add the link to README §12 and Devpost.
