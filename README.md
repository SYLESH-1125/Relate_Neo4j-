# BHUMI — Bharat Hub for Unified Mining Intelligence

BHUMI is a connected institutional-knowledge platform for the mining sector. It links the **people, projects, mines, issues, decisions, documents and facts** of a coal-ministry style desk into one graph, and puts a **Company Brain** agent on top of it that answers questions with an inspectable relationship path and source evidence — and says plainly when that evidence is missing.

**The Company Brain graph runs on [Relate](https://relatedb.ai/docs/), embedded in the FastAPI process** (`relate-db==1.6.0`), with a persistent single-file store.

**Repository:** [github.com/SYLESH-1125/Relate_Neo4j-](https://github.com/SYLESH-1125/Relate_Neo4j-) · Built for the **Relate by Neo4j Hackathon**

> **Status at a glance**
>
> | Area | State |
> | --- | --- |
> | Relate as the active Company Brain graph (adapter, schema, seed, queries, agent, API) | **Implemented and tested** — 31 automated tests against a real on-disk Relate store |
> | Persistence across process restarts | **Tested** (separate processes write, then read, the same `.rl` store) |
> | Frontend shows Relate engine and store status | **Implemented**; `npm run build` passes |
> | Docker images with the embedded store | **Updated, not yet built** in this environment (Docker daemon unavailable) |
> | Relate-powered public deployment | **Not deployed.** The previous FalkorDB deployment is not Relate-powered |
> | Relate demo video | **Not yet recorded** — script in [`docs/relate/DEMO.md`](docs/relate/DEMO.md) |

**One-line pitch:** BHUMI turns a mining department's scattered documents, people and decisions into a connected Relate graph, so an AI agent can tell an officer *who owns an issue, which decision applies, and which page of which document proves it.*

---

## 2. Problem Statement

Coal-ministry and CIL-style desks sit on decades of PDFs, directories, returns, parliamentary Q&A and live operational systems. The pain is not missing data — it is **missing connections**. Institutional knowledge is fragmented across documents, people, projects, decisions and operational records, so officers struggle to identify ownership, trace decisions and retrieve supporting evidence.

| Sub-problem | What breaks today | What BHUMI targets |
| --- | --- | --- |
| **Expertise dependence** | Officers retire or transfer; "who knew Jharia?" is lost | **People ↔ projects ↔ mines** as explicit relationships |
| **Reporting delays** | 15-day parliamentary clock, ~5-day drafting window | **Issue → owner → decision → source** as one traversal |
| **Manual errors** | Names, units and scales conflict across sources | **Facts with page references**; **aliases kept, not merged** |
| **Buried insights** | Search finds text, not **accountability** | **Multi-hop graph queries** instead of keyword hits |

Original pitch deck (problem → solution → USP):

![Problem, proposed solution, and unique selling proposition](docs/images/pitch/problem-solution-usp.png)

---

## 3. Our Solution

BHUMI models the institution as a graph and answers questions by **traversing relationships**, not by guessing from similar text.

1. **Ingest and govern** source material (PDF, DOCX, spreadsheets, images) into PostgreSQL + object storage, with human-in-the-loop validation.
2. **Publish** validated entities into the **Company Brain graph in Relate**: `Person`, `Team`, `Project`, `Mine`, `Subsidiary`, `Issue`, `Decision`, `Document`, `Fact`, `Topic`, `Ticket`, `Chat`, `Memory`.
3. **Ask** in natural language. The agent classifies intent, picks one of a fixed set of graph tools, runs parameterized Cypher against Relate and returns the **answer**, the **relationship path**, the **sources** and the **exact query text**.
4. **Declare gaps** instead of inventing evidence — if an issue has no linked decision or fact, the agent says so.
5. **Record new decisions** into Relate so later sessions — and later restarts — use them.

**Beyond the mandate (USP)** — each maps to graph behaviour in this repository:

- **Rejected, not deleted** → decisions and facts stay as nodes; validation status is tracked in PostgreSQL.
- **Declare gaps before drafting** → `KNOWLEDGE_GAPS` query + explicit gap text in agent replies.
- **Resolve aliases, keep originals** → `alias` properties and `ENTITY_ALIASES` (e.g. *Gevra* vs *Gevra OC Mine*).
- **Trace every revision** → `Decision -[:BASED_ON]-> Document <-[:EXTRACTED_FROM]- Fact`.

### Seven-stage architecture

![End-to-end BHUMI architecture (raw → governed → knowledge → agents → audit)](docs/images/pitch/end-to-end-architecture.png)

| Stage | Name | Role in this repository |
| --- | --- | --- |
| 1 | Raw sources | Upload / demo corpus (PDF, annexures, PQ logs) |
| 2 | Raw → governed | Ingest, extract, validate (PostgreSQL + MinIO) |
| 3 | **Unified knowledge** | **Company Brain graph — embedded Relate store** |
| 4 | People & access | JWT roles; scoped API |
| 5 | Request → plan | `brain_agent` classifies the question → named tool |
| 6 | Plan → answer | Fixed, parameterized Cypher only; coverage + gap notices |
| 7 | Answer → audit | Path + sources in UI; new `Decision` written into Relate |

---

## 4. Why Relate?

A company brain must answer *"**who owns** this issue, **which decision** applies, **which document** supports it, and **which fact** on which page?"* That is **path traversal**, not similarity search.

![Graph multi-hop provenance vs single-document retrieval](docs/images/graph-vs-vector-company-brain.jpg)

| Need in BHUMI | What Relate gives us (verified in this repo) |
| --- | --- |
| No separate graph server to run, secure and keep alive | **Embedded**: `relate.connect(path)` inside the API process. The FalkorDB container is gone from the stack |
| Decisions, facts and session memory must survive restarts | **Persistent single-file store** (`*.rl`, WAL + checkpoints); tested across processes |
| Native model for people, projects, mines, issues, decisions, documents, facts | **Property graph + Cypher 25** — the existing schema moved over unchanged |
| "Issue → project → person → decision → document → fact" in one query | **Multi-hop `MATCH` / `OPTIONAL MATCH`, `shortestPath`, `UNION`, `COUNT {}` subqueries** |
| Bounded, safe agent tools | **Parameterized queries** (`$id`); missing parameters are rejected |
| Fast lookups by stable id | **`CREATE INDEX … IF NOT EXISTS`** on `id` for all 14 labels |
| One consistent writer | **Single-writer lock** — a second process gets `storage locked`, which BHUMI reports as graph-unavailable (fail closed) |

| Capability | Vectors / keyword search | BHUMI Company Brain on Relate |
| --- | --- | --- |
| Project ownership | Not native | `OWNS`, `RESPONSIBLE_FOR`, `MEMBER_OF` |
| Decision defence | Hallucination risk | `Decision -[:BASED_ON]-> Document` |
| Evidence chain | One chunk | `Fact -[:EXTRACTED_FROM]-> Document` |
| Impact analysis | Manual | `DEPENDS_ON`, `AFFECTS`, `shortestPath` |
| Missing proof | Silent guess | `KNOWLEDGE_GAPS` + explicit gap text |
| Agent safety | Model-written queries | Fixed tools in `company_brain.py` |

---

## 5. How BHUMI Uses Relate

### Components

| Concern | File |
| --- | --- |
| Relate adapter — lifecycle, single owner thread, parameterized execution, health/status, fail-closed errors | [`backend/app/infrastructure/graph/relate_client.py`](backend/app/infrastructure/graph/relate_client.py) |
| Schema indexes, idempotent seed, every Company Brain query, writes, PageRank | [`backend/app/infrastructure/graph/company_brain.py`](backend/app/infrastructure/graph/company_brain.py) |
| Canonical Cypher library (same queries, readable) | [`backend/cypher/company_brain.cypher`](backend/cypher/company_brain.cypher) |
| Agent: intent → tool → Relate → grounded answer | [`backend/app/services/brain_agent.py`](backend/app/services/brain_agent.py) |
| API lifecycle (seed on boot, close/checkpoint on shutdown) and `/health` | [`backend/app/main.py`](backend/app/main.py) |
| Seed / inspect / query / export / reset tool | [`backend/scripts/relate_graph.py`](backend/scripts/relate_graph.py) |
| Tests (31, real Relate store) | [`backend/tests/test_relate_graph.py`](backend/tests/test_relate_graph.py) |

### How the adapter works

```python
# relate_client.py (abridged)
import relate
_conn = relate.connect(store_path())          # "data/relate/bhumi_company_brain.rl"
rows = _conn.execute(query, params).fetchall() # relate.Record rows → plain dicts
_conn.close()                                  # checkpoint + release the writer lock
```

Two documented Relate behaviours shaped the design:

- **Connections are thread-affine** (DB-API `threadsafety = 1`). All statements run on **one dedicated worker thread** that owns the connection; FastAPI's async handlers await it via `asyncio.wrap_future`. This also serializes writes, so there are no write-write conflicts inside the process.
- **One writing process per store.** The API runs with **one uvicorn worker** (`--workers 1` is enforced in the Docker entrypoints). If the store is locked by another process, every graph call raises `GraphUnavailable`: `/health` reports `"graph":"down"` and `/api/brain/ask` returns **503** — the API never invents hops.

### Query feature support (FalkorDB → Relate)

Every query was run against Relate 1.6.0 in the test suite.

| Feature | Used for | On Relate |
| --- | --- | --- |
| Label-less `MATCH (n {id: $id})`, `OPTIONAL MATCH` chains | issue investigation, decision trace, impact | ✅ unchanged |
| `MERGE … ON CREATE SET`, `SET`, `CREATE` | seed, `upsert_fact`, `record_decision`, `remember` | ✅ unchanged |
| `UNION` | neighbours, entity aliases | ✅ unchanged |
| `shortestPath((a)-[*..8]-(b))` | explain how two entities connect | ✅ unchanged |
| `collect(DISTINCT …)`, list comprehensions, `size`, `coalesce`, `left`, `toLower`, `trim`, `labels`, `type` | aggregations and projections | ✅ unchanged |
| `CREATE INDEX FOR (n:L) ON (n.id)` | lookups | ✅ now named + `IF NOT EXISTS` so re-seeding is idempotent |
| `CALL algo.pageRank('Person','KNOWS_ABOUT')` | "who is central" | ❌ `ProcedureNotFound` — Relate ships no graph-algorithm procedures. **Replaced:** Relate returns the edge list, PageRank runs in Python (`company_brain.pagerank`), joined with degree from `COUNT { (p)--() }`. Tested |

---

## 6. Graph Schema and Relationships

### Node labels (all indexed on `id`)

| Label | Meaning | Key properties |
| --- | --- | --- |
| `Organization` | Synthetic ministry desk root | `id`, `name` |
| `Subsidiary` | CIL-style subsidiary | `id`, `name`, `code` |
| `Person` | Officer / lead | `id`, `name`, `role` |
| `Team` | Owning unit | `id`, `name`, `mandate` |
| `Project` | Programme of work | `id`, `name`, `status` |
| `Mine` | Operating mine | `id`, `name`, `alias?` |
| `Document` | SOP, note, annexure, log | `id`, `name`, `kind` |
| `Decision` | Defensible choice | `id`, `title`, `summary`, `decidedOn` |
| `Fact` | Validated statement + provenance | `statement`, `confidence`, `pageRef`, `extractedAt` |
| `Topic` | Thematic tag | `id`, `name` |
| `Issue` | Open parliamentary / ops issue | `id`, `title`, `status` |
| `Ticket` / `Chat` | Desk workflow | `id`, `title` / `excerpt`, `channel` |
| `Memory` | Prior Company Brain Q&A | `question`, `answer`, `askedAt`, `intent` |

### Relationship types

`HAS_SUBSIDIARY`, `MEMBER_OF`, `OWNS`, `RESPONSIBLE_FOR`, `KNOWS_ABOUT`, `WORKED_ON`, `AUTHORED`, `ABOUT`, `DECIDED_BY`, `BASED_ON`, `AFFECTS`, `DEPENDS_ON`, `BELONGS_TO`, `REFERENCES`, `MENTIONS`, `EXTRACTED_FROM`, `RAISED_BY`, `ASKED_BY`

```mermaid
flowchart TB
  ORG[Organization]
  SUB[Subsidiary]
  MINE[Mine]
  PER[Person]
  TEA[Team]
  PRJ[Project]
  ISS[Issue]
  DEC[Decision]
  DOC[Document]
  FAC[Fact]
  TOP[Topic]
  TIX[Ticket]
  MEM[Memory]

  ORG -->|HAS_SUBSIDIARY| SUB
  MINE -->|BELONGS_TO| SUB
  PER -->|MEMBER_OF| TEA
  PER -->|OWNS / RESPONSIBLE_FOR| PRJ
  PER -->|KNOWS_ABOUT| MINE
  TEA -->|OWNS| PRJ
  ISS -->|AFFECTS| PRJ
  ISS -->|AFFECTS| SUB
  DEC -->|DECIDED_BY| PER
  DEC -->|BASED_ON| DOC
  DEC -->|AFFECTS| PRJ
  FAC -->|EXTRACTED_FROM| DOC
  PRJ -->|DEPENDS_ON| MINE
  TIX -->|ABOUT| PRJ
  DOC -->|ABOUT| PRJ
  DOC -->|MENTIONS| TOP
  MEM -->|ABOUT| PRJ
  MEM -->|ASKED_BY| PER
```

### Synthetic dataset

One **fictional** coal-ministry / CIL-style desk: 5 officers (e.g. *Vikram Sethi, Director, Parliamentary Affairs*), 5 teams, 5 projects, 8 subsidiaries, 3 mines (*Gevra*, alias *Gevra OC Mine*), 4 documents, 4 decisions, 2 facts with page references, 1 issue, 2 tickets, 1 chat — **43 nodes and 60 relationships** after seeding. No private or paywalled records. A JSON export of the seeded store is committed at [`docs/relate/company-brain-seed-export.json`](docs/relate/company-brain-seed-export.json) so the graph can be inspected without running anything.

The seed is **idempotent**: every statement `MERGE`s on a stable `id`, so running it again (the API does so on every boot) adds nothing and keeps runtime decisions, facts and memories. This is tested.

---

## 7. Agentic AI Architecture

```mermaid
flowchart TB
  U["Mining Department / User"] --> FE["Next.js Dashboard<br/>Company Brain · Graph Explorer · Query · Reports"]
  FE --> API["FastAPI Backend<br/>/api/brain/ask · /api/brain/brief · /api/graph · /health"]
  API --> AG["Agentic Company Brain<br/>brain_agent.py: intent → named tool"]
  AG --> RC["relate_client<br/>one owner thread · parameterized Cypher"]
  RC --> RG[("Relate embedded graph<br/>bhumi_company_brain.rl")]
  RG --> TR["Relationship Traversal<br/>multi-hop MATCH · shortestPath · UNION"]
  TR --> EV["Evidence and Provenance<br/>Decision → Document ← Fact (pageRef)"]
  EV --> ANS["Grounded Response<br/>answer + path + sources + query text"]
  ANS --> FE
  AG -->|remember| RG

  API --> PG[("PostgreSQL + pgvector<br/>users, documents, validations, embeddings")]
  API --> S3[("MinIO / S3<br/>source files")]
  API --> LLM["LLM via OpenRouter<br/>document Q&A, topics, report drafting"]
```

**Request flow — `POST /api/brain/ask`:**

```mermaid
sequenceDiagram
  participant U as Officer
  participant API as FastAPI /api/brain/ask
  participant A as brain_agent
  participant R as Relate (embedded)
  U->>API: natural-language question (JWT)
  API->>A: question + actor
  A->>R: CATALOG (entity names)
  A->>A: classify intent, match entities
  A->>R: named tool + $params (fixed Cypher)
  R-->>A: rows: nodes, relationships, facts
  A->>R: MERGE Memory -[:ABOUT]-> entities
  A-->>API: answer + path + sources + cypher
  API-->>U: JSON → Company Brain UI
```

Design principles:

- **Bounded tools, no model-written queries.** Intents (`issue`, `owns`, `knows`, `decision`, `evidence`, `impact`, `related`, `gaps`, `aliases`, `path`, `memory`) map to fixed Cypher in `company_brain.py`. No LLM ever writes or runs a graph query.
- **Grounded composition.** Answers are composed from the rows Relate returned; the path and sources in the UI are those rows.
- **Missing evidence is stated, not invented.** An issue with no project says *"missing ownership evidence"*; with no decision, *"No decision in the graph supports this issue yet"* (both tested).
- **Memory.** Each Q&A becomes a `Memory` node linked to what it was about; it informs later answers and is excluded from entity matching so old questions never hijack new ones.
- **Where the LLM is used.** OpenRouter powers document RAG (questions that name nothing in the graph), topic analysis and report drafting. The Company Brain graph tools do not depend on an LLM, so their answers are reproducible.

---

## 8. Key Features

| Graph tool | Purpose | Relate query |
| --- | --- | --- |
| Ownership | Who owns / is responsible | `OWNS_PEOPLE`, `OWNS_TEAMS` |
| `issue_investigation` | Issue → project/subsidiary → person → decision → document → fact | `ISSUE_INVESTIGATION` (6 hops) |
| `evidence_from_project` | Decisions and facts behind a project | `EVIDENCE_FROM_PROJECT` |
| Decision trace | `DECIDED_BY`, `BASED_ON`, `AFFECTS` | `DECISION_TRACE`, `DECISION_BY_ID` |
| `impact` | What breaks if X goes down | `IMPACT` |
| `related_projects` | Shared mines, teams, decisions | `RELATED_PROJECTS` |
| `knowledge_gaps` | Projects missing owner, decision or facts | `KNOWLEDGE_GAPS` |
| `entity_aliases` | Aliases and duplicate names, originals kept | `ENTITY_ALIASES` |
| Path | How two entities connect | `SHORTEST_PATH` (`shortestPath`, ≤ 8 hops) |
| Expertise centrality | Who is central | `EXPERTISE_EDGES` + Python PageRank, `PEOPLE` degree |
| Writes | Add evidence / decisions / memory | `UPSERT_FACT`, `record_decision`, `remember`, `publish_document` |
| Graph explorer | Visual graph | `GRAPH_SLICE` → `/api/graph` |

Other platform features (unchanged by the migration): document upload and parsing (PDF, DOCX, spreadsheets, images with OCR), human-in-the-loop validation queue (validated documents are published into Relate), semantic search over pgvector, topic analysis, parliamentary workspace, report editor with export and sharing, analytics, audit log, role-based access and a multilingual voice assistant.

The **Company Brain** page header shows the engine and store reported by the API (e.g. *Relate 1.6.0 · persistent file store · 43 nodes, 60 relationships*).

---

## 9. Setup and Run

**Prerequisites:** Docker + Docker Compose, Node.js 20+. Python 3.11+ for running tests outside Docker.

### Full stack (Docker)

```bash
git clone https://github.com/SYLESH-1125/Relate_Neo4j-.git
cd Relate_Neo4j-
cp .env.example .env
# set JWT_SECRET:  python -c "import secrets; print(secrets.token_hex(32))"
# set a DEMO_ADMIN_EMPLOYEE_ID / DEMO_ADMIN_PASSWORD pair; optional OPENROUTER_API_KEY, SARVAM_API_KEY

docker compose up --build     # PostgreSQL, MinIO, API with embedded Relate → http://localhost:8000
```

```bash
cd frontend
cp .env.example .env.local    # NEXT_PUBLIC_API_URL=http://localhost:8000
npm install
npm run dev                   # http://localhost:3000
```

`GET http://localhost:8000/health`:

```json
{
  "status": "ok",
  "graph": "relate",
  "graph_store": {
    "engine": "relate", "store_path": "/data/relate/bhumi_company_brain.rl",
    "persistent": true, "layout": "file", "relate_version": "1.6.0",
    "nodes": 43, "relationships": 60, "up": true, "store_bytes": 81920
  }
}
```

*(Shape from `main.py`/`relate_client.status()`; counts are those of a freshly seeded store, verified with `scripts/relate_graph.py info`. Counts grow as decisions and memories are written.)*

Sign in with your `DEMO_ADMIN_*` credentials and open **Company Brain** (`/brain`) or **Graph explorer** (`/graph`).

### Backend without Docker

```bash
cd backend
pip install -r requirements.txt           # includes relate-db==1.6.0
cp .env.example .env                      # needs a reachable PostgreSQL for the full API
alembic upgrade head
uvicorn app.main:app --port 8000 --workers 1
```

### Tests

```bash
cd backend
pip install -r requirements.txt
pytest -q
```

Every test opens a fresh Relate store under pytest's temp directory — no services required.

### Configuration

| Variable | Default | Meaning |
| --- | --- | --- |
| `RELATE_STORE_PATH` | `data/relate/bhumi_company_brain.rl` (Docker: `/data/relate/bhumi_company_brain.rl`) | `*.rl` = single-file store; any other path = directory store; `:memory:` = non-persistent (tests only) |
| `RELATE_SEED_ON_STARTUP` | `true` | Re-apply the idempotent seed on boot |
| `WEB_CONCURRENCY` | `1` | Must stay 1 — one writing process per Relate store |

Other variables (PostgreSQL, MinIO, JWT, OpenRouter, Sarvam, demo accounts): [`.env.example`](.env.example), [`backend/.env.example`](backend/.env.example), [`frontend/.env.example`](frontend/.env.example).

---

## 10. Where Relate Data Lives

| Environment | Location | Persists? |
| --- | --- | --- |
| Local backend | `backend/data/relate/bhumi_company_brain.rl` (git-ignored) | Yes |
| Docker Compose (dev and prod) | `/data/relate/bhumi_company_brain.rl` on the named volume `relate_data` | Yes — survives `restart`/`down`; removed only by `docker volume rm` |
| Render free plan | `/data/relate/…` on the container filesystem | **No** — Render free has no persistent disk; re-seeded on each boot |
| Render paid + disk | `/data/relate` disk (commented block in `render.yaml`) | Yes |
| Tests | pytest temp directory | Per test |

The store is a single Relate container file (WAL + periodic checkpoints; `close()` on shutdown checkpoints it). It holds the writer lock while the API runs.

**Inspecting it** — stop the API first (the store has one writer, and a `.rl` file cannot be opened read-only beside it):

```bash
cd backend
python scripts/relate_graph.py info                     # path, size, counts per label and relationship type
python scripts/relate_graph.py query "MATCH (i:Issue)-[:AFFECTS]->(p:Project)<-[:RESPONSIBLE_FOR]-(o:Person) RETURN i.name, p.name, o.name"
python scripts/relate_graph.py export graph.json        # nodes + relationships as JSON
python scripts/relate_graph.py seed                     # idempotent
python scripts/relate_graph.py reset --yes              # delete the store, re-seed
```

In Docker (dev compose): `docker compose stop backend && docker compose run --rm backend "python scripts/relate_graph.py info"` (the dev service runs its command through `sh -c`, hence the quotes).

The binary store is **not committed**; the reproducible seed and the JSON export ([`docs/relate/company-brain-seed-export.json`](docs/relate/company-brain-seed-export.json)) are.

---

## 11. Example Queries

| Question in Company Brain | Tool | Verified by test |
| --- | --- | --- |
| Who owns the **ECL offtake variance** issue and what **decision** supports the response? | `issue_investigation` | `test_agent_ecl_offtake_investigation` |
| What **knowledge gaps** exist in the graph? | `knowledge_gaps` | `test_agent_knowledge_gaps` |
| **Trace** the decision to adopt human-in-loop validation. | decision trace | `test_agent_decision_trace` |
| What **breaks** if Gevra goes down? | `impact` | `test_agent_impact` |
| **List entity aliases** and duplicate names. | `entity_aliases` | `test_entity_aliases` |

### Worked example — ECL offtake variance

The test asserts that this path comes back from Relate:

| Hop | Relationship | Node |
| --- | --- | --- |
| 1 | `AFFECTS` | Issue "ECL offtake variance in the House briefing" → Project "House Question Turnaround" |
| 2 | `AFFECTS` | Issue → Subsidiary ECL |
| 3 | `OWNS` / `RESPONSIBLE_FOR` | Vikram Sethi → project |
| 4 | `AFFECTS` | Decision "Answer ECL offtake variance from validated PQ log only" → project |
| 5 | `BASED_ON` | Decision → Document "Parliamentary Question Log" |
| 6 | `EXTRACTED_FROM` | Fact "ECL offtake trailed plan by 6% in Q1 due to rake allocation." (page 4) → PQ log |

The Cypher that runs (from `company_brain.py`, abridged):

```cypher
MATCH (i:Issue)
WHERE i.id = $id OR toLower(coalesce(i.title, i.name, '')) CONTAINS toLower($needle)
WITH i ORDER BY size(coalesce(i.title, i.name, '')) DESC LIMIT 1
OPTIONAL MATCH (i)-[:AFFECTS]->(proj:Project)
OPTIONAL MATCH (person:Person)-[pr:OWNS|RESPONSIBLE_FOR]->(proj)
OPTIONAL MATCH (d:Decision)-[:AFFECTS]->(proj)
OPTIONAL MATCH (d)-[:BASED_ON]->(doc:Document)
OPTIONAL MATCH (f:Fact)-[:EXTRACTED_FROM]->(doc)
RETURN ...
```

### Same question via the API

```bash
curl -s -X POST "http://localhost:8000/api/brain/ask" \
  -H "Authorization: Bearer YOUR_JWT" \
  -H "Content-Type: application/json" \
  -d '{"question": "Who owns the ECL offtake variance issue and what decision supports the response?"}'
```

Response fields: `answer`, `intent`, `tool`, `path[]` (`fromLabel`, `relationship`, `toLabel`), `sources[]` (`label`, `kind`, `nodeId`, `detail`), `cypher`, `remembered[]`. Record a decision with `POST /api/brain/facts` (`title`, `summary`, `decidedBy`, `basedOn`, `affects`).

---

## 12. Demo Video

**Relate demo: not yet recorded.** The 1–2 minute script and capture checklist — startup and Relate health, persistent store, schema, ECL investigation, knowledge gaps, recording a decision, restarting the API and showing the decision survived — are in [`docs/relate/DEMO.md`](docs/relate/DEMO.md). The link will be added here once recorded.

**Material from the previous FalkorDB implementation** — context only, **not** evidence of the Relate integration:

| Asset | Description |
| --- | --- |
| [Project selection & graph solution walkthrough](https://github.com/user-attachments/assets/dd6f5152-2daf-4cac-85ef-1a8b3001f1c5) | Problem framing and Company Brain graph explanation |
| [Graph map walkthrough — part 1](https://github.com/user-attachments/assets/ca29a866-e5f4-4e83-b60c-03b30973cb3e) · [part 2](https://github.com/user-attachments/assets/639ddd1a-a7bd-4a29-9c16-66276066d638) | Graph explorer tour |
| [`docs/demo/bhumi-hackathon-demo.mp4`](docs/demo/bhumi-hackathon-demo.mp4) | Full product demo (FalkorDB build) |

| | |
| --- | --- |
| ![Company Brain graph topology (previous FalkorDB build)](docs/images/readme-falkordb-graph-topology.jpg) | ![Company Brain answer with path and sources (previous FalkorDB build)](docs/images/readme-graph-agent-at-work.jpg) |
| Graph topology — previous build | Company Brain at work — previous build |

The UI, schema and answer format are the same on Relate; these images will be replaced with Relate captures from the demo recording.

---

## 13. Technology Stack

| Tier | Technology |
| --- | --- |
| Graph | **Relate 1.6.0** (`relate-db`), embedded, Cypher 25, single-file persistent store |
| Frontend | Next.js 16, React 19, TypeScript, Tailwind CSS 4, Recharts, TipTap |
| API | FastAPI, Pydantic, SQLAlchemy (async), Alembic, uvicorn |
| Relational + vectors | PostgreSQL 16 + pgvector |
| Object storage | MinIO (S3-compatible, boto3) |
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2` |
| LLM | OpenRouter (model via `OPENROUTER_MODEL`) |
| Document parsing | PyMuPDF, pdfplumber, pytesseract, python-docx, openpyxl |
| Reports | ReportLab, Matplotlib |
| Voice | Sarvam AI (optional; browser speech APIs as fallback) |
| Auth | JWT (PyJWT), bcrypt |
| Ops | Docker Compose, Render blueprint, Vercel |

---

## 14. Impact and Evaluation

### What is verified (run on 2026-12-10, Windows, Python 3.12, relate-db 1.6.0)

| Check | Result |
| --- | --- |
| `pytest -q` in `backend/` | **31 passed, 0 skipped** |
| `npm run build` in `frontend/` | **Passes** |
| `npm run lint` in `frontend/` | 5 errors / 8 warnings — **identical to the pre-migration baseline**; none in migration changes |
| `docker compose build` | **Not run** (Docker daemon unavailable in the build environment) |

The test suite covers: store initialization and health; fail-closed behaviour when the store is locked (`/health` degraded, `/api/brain/ask` 503); schema indexes; full schema after seeding; seed idempotency; parameterized retrieval and missing-parameter rejection; multi-hop issue investigation; ownership; decision provenance; knowledge gaps; impact; aliases; `shortestPath`; neighbours and related projects; the PageRank replacement; the graph-explorer slice; fact and decision insertion (no duplicates); persistence after reopen **and across separate processes**; the four agent questions above; missing-evidence answers; the brief reporting Relate; authentication (401 without/with a bad token); and ask + record + brief over the HTTP API.

Writing these tests also surfaced three agent bugs that predate the migration, now fixed: *"knowledge gaps"* (plural) did not match the gaps intent; stored `Memory` nodes were matched as entities and could hijack later questions; and decisions were only found when their full title appeared in the question (a token-overlap fallback now handles *"Trace the decision to adopt human-in-loop validation"*).

### Projected impact

The figures below are **projected targets from product research, not measurements**. No performance comparison between FalkorDB and Relate is claimed.

![System impact, effort waterfall, pipeline, and before/after KPIs (projected)](docs/images/pitch/impact-metrics.png)

| Metric | Before | Target (projected) |
| --- | --- | --- |
| Figures traceable to source | Ad hoc | Every Company Brain figure linked to a `Fact` with `pageRef` |
| Model-written queries on institutional data | Unbounded risk | None — bounded graph tools only |
| Reply preparation effort | 100 (baseline) | ~20 (human approval kept deliberately) |
| Sentences verified before publish | Ad hoc | Path + sources on every Company Brain answer |

### Research and public data foundations

Public sources intended for future ingestion (not scraped into this demo):

![Research focus and key data sources](docs/images/pitch/research-data-sources.png)

| Source | Use |
| --- | --- |
| [Ministry of Coal](https://www.coal.gov.in) | Policy, production statistics |
| [Coal Directory / statistics](https://www.coal.gov.in/major-statistics/coal-statistics) | Structured production context |
| [Coal India Ltd.](https://www.coalindia.in) | Subsidiary reporting |
| [DGMS](https://www.dgms.gov.in) | Safety intelligence |
| [Parliament digital library](https://eparlib.sansad.in) | PQ lineage |
| [data.gov.in](https://www.data.gov.in) | Open mining datasets |

---

## 15. Previous Work and Hackathon-Specific Contributions

### Previous work (before this hackathon)

BHUMI **originated as a FalkorDB-based project** for WeMakeDevs × FalkorDB Graph Hacks 2026, developed in **October 2026** in a repository then named `FalkorDB_dynamite` (since renamed to this one). That history is preserved unchanged in git. Previous work includes:

- The problem framing, domain model, graph schema and synthetic mining-sector dataset.
- The Next.js dashboard, FastAPI backend, ingestion/validation pipeline, PostgreSQL + MinIO storage, LLM-backed query/topic/report services and voice assistant.
- The Company Brain agent, its intent classifier and the original Cypher query library (on FalkorDB).
- The screenshots, diagrams and videos labelled "previous build" above.

Previous deployment — FalkorDB-based, **not Relate-powered**: `falkordb-bhumi-dynamite.vercel.app` (web) and `bhumi-company-brain.onrender.com` (API).

### Developed for the Relate by Neo4j Hackathon (branch `feat/relate-hackathon-migration`)

| Contribution | Status |
| --- | --- |
| `relate_client.py`: embedded Relate adapter (owner thread, lifecycle, status, fail-closed) | Done, tested |
| Company Brain schema, indexes and idempotent seed on Relate | Done, tested |
| All Company Brain queries ported; PageRank re-implemented over Relate data | Done, tested |
| Agent, API lifecycle and `/health` on Relate; store status in `/api/brain/brief` | Done, tested |
| Persistent store + restart persistence | Done, tested across processes |
| FalkorDB removed from runtime, requirements, Compose, Dockerfiles, Render; unused Neo4j driver stub removed | Done |
| Frontend: Relate engine/store status, copy updated | Done, build passes |
| `scripts/relate_graph.py` (seed / info / query / export / reset) and JSON seed export | Done |
| 31-test Relate suite; three pre-existing agent bugs fixed | Done |
| Docker image builds verified | **Pending** (no Docker daemon here) |
| Relate demo video | **Pending** |
| Relate-powered public deployment | **Pending** — needs hosting with a persistent disk |

---

## 16. Limitations and Future Work

- **Single writer.** One API process per store (`--workers 1`). Scaling out would need Relate's documented multi-process options (e.g. `relate serve`) — not used here.
- **No built-in graph algorithms in Relate.** PageRank runs in Python over the edge list; fine for this graph size, not for very large graphs.
- **Render free plan is not persistent.** The blueprint documents a paid-plan disk; no Relate deployment has been made yet.
- **Synthetic seed only.** Production would publish governed facts from the stage-2 pipeline through `upsert_fact`.
- **Pattern-based intent classification**, with a token-overlap entity fallback; questions outside known intents fall back to an entity brief.
- **Future:** record and publish the Relate demo; deploy with a persistent disk; expose the bounded graph tools over MCP; ingest the public sources above; evaluation sets for grounding and gap detection.

---

## 17. AI Tools and Third-Party Services

| Tool / service | How it is used |
| --- | --- |
| Relate (`relate-db`) | Embedded graph database for the Company Brain |
| OpenRouter (LLM gateway; model in `.env.example`) | Document Q&A, topic analysis, report drafting |
| `sentence-transformers/all-MiniLM-L6-v2` | Embeddings in pgvector |
| Sarvam AI | Optional speech-to-text / text-to-speech |
| PostgreSQL/pgvector, MinIO | Relational data, vectors, source files |
| Supabase, Render, Vercel | Hosting of the previous deployment |
| FalkorDB | Graph database of the previous implementation (no longer used) |
| AI coding assistants | Used during development, including parts of the Relate migration, tests and this README |

---

## 18. License and Acknowledgements

No license file is included yet; all rights are reserved by the author until one is added.

- **Author:** SYLESH-1125 ([GitHub](https://github.com/SYLESH-1125))
- **Hackathon:** Relate by Neo4j Hackathon
- **Acknowledgements:** the Relate team for the embeddable graph database and its documentation; BHUMI was first developed for WeMakeDevs × FalkorDB Graph Hacks 2026; the public institutions whose open data informs the roadmap (Ministry of Coal, Coal India Ltd., DGMS, Parliament of India digital library, data.gov.in).
