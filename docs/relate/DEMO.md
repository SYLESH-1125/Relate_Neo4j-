# Relate demo — capture checklist (1–2 minutes)

Record this yourself against the real running app. Nothing here is pre-recorded.

## 1. Set up (off camera)

```bash
cp .env.example .env                       # set JWT_SECRET and DEMO_ADMIN_EMPLOYEE_ID / DEMO_ADMIN_PASSWORD
docker compose down                        # keeps volumes
docker volume ls | grep relate_data        # note the full name, e.g. relate_neo4j-_relate_data
docker volume rm <that name>               # optional: start from the 43-node seed (deletes runtime writes)
docker compose up --build                  # Postgres, MinIO, API with embedded Relate → :8000
```

```bash
cd frontend
cp .env.example .env.local                 # set NEXT_PUBLIC_DEMO_MODE=false and NEXT_PUBLIC_API_URL=http://localhost:8000
npm ci && npm run dev                      # → :3000
```

Check before you press record:

- [ ] `http://localhost:8000/health` shows `"status":"ok"`, `"graph":"relate"`, `"nodes":43`, `"relationships":60`
      (or higher if you kept the volume).
- [ ] You are signed in; `/brain` header badge reads **Live API**, not "Preview fixtures".
- [ ] Windows ready: browser on `/brain`, browser tab on `/health`, terminal in the repo root.
- [ ] Decision title typed in a scratch note so you can paste it: `Escalate ECL rake allocation to the Railway Board`.

## 2. Shot list

| # | Time | Show (exactly) | Say (short) |
| --- | --- | --- | --- |
| 1 | 0:00–0:08 | Terminal: API log line `Company Brain graph: Relate 1.6.0, file store at /data/relate/bhumi_company_brain.rl (deployment persistence: volume) — 43 nodes, 60 relationships` | "BHUMI embeds Relate inside its FastAPI process. No graph server." |
| 2 | 0:08–0:15 | `/health`: highlight `"graph":"relate"`, `storage_mode: "file"`, `file_backed: true`, `deployment_persistence: "volume"`, `nodes`, `relationships` | "One `.rl` file on a Docker volume, seeded idempotently on boot." |
| 3 | 0:15–0:22 | `/graph` Graph Explorer, hover a Decision and a Fact | "People, projects, issues, decisions, documents and facts are Relate nodes." |
| 4 | 0:22–0:45 | `/brain`: click the prompt *Who owns the ECL offtake variance issue and what decision supports the response?* Then scroll so the tool label `issue_investigation · issue`, the path (Issue → House Question Turnaround → Vikram Sethi → decision → Parliamentary Question Log → fact) and the Cypher panel are all visible | "Rules pick one graph tool; it runs parameterized Cypher on Relate. Every hop on screen is a relationship it returned, and the fact cites page 4." |
| 5 | 0:45–0:55 | Click *What knowledge gaps exist in the company graph?* | "It also says what it cannot prove: Land Rehabilitation has no owner, decision or fact." |
| 6 | 0:55–1:05 | **Record a decision** form: paste the title, summary "Rake shortfall drives the variance", Decided by `Vikram Sethi`, Based on `Parliamentary Question Log`, Affects `House Question Turnaround` → **Record decision**; the green "Recorded: Decision dec-…" line appears | "The decision is written into Relate with DECIDED_BY, BASED_ON and AFFECTS." |
| 7 | 1:05–1:20 | Terminal: `docker compose restart backend`, then wait until `/health` returns `"status":"ok"` again | "Restart the process that holds the store." |
| 8 | 1:20–1:35 | Reload `/brain`: the new title is in **Decisions already in the graph**. Optionally ask *Trace the decision Escalate ECL rake allocation to the Railway Board* | "It survived the restart because it is in the Relate file on the volume." |
| 9 | 1:35–1:45 | `/health` again: `nodes` is higher than in shot 2 (the decision plus Memory nodes from the questions) | "Connected institutional memory, persisted in Relate." |

## 3. Do not

- Do not record with the "Preview fixtures" badge showing; preview answers are not graph answers.
- Do not use `docker compose down -v` before shot 8; it deletes the store volume.
- Do not claim a hosted demo URL unless you have deployed one and checked it.

## 4. After recording

- [ ] Length is 1–2 minutes.
- [ ] Upload, then add the link to the Devpost submission yourself.
