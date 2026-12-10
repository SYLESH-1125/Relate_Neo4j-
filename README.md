<p align="center">
  <img src="docs/images/bhumi-banner.png" alt="BHUMI — AI-powered geological, mining and reporting intelligence" width="100%" />
</p>

<h1 align="center">BHUMI — Bharat Hub for Unified Mining Intelligence</h1>

<p align="center">
  <b>An agentic Company Brain for the mining sector, built on an embedded Relate graph.</b><br/>
  People, projects, mines, issues, decisions, documents and facts — connected, traversable and explainable.
</p>

<p align="center">
  <img alt="Relate" src="https://img.shields.io/badge/graph-Relate%20embedded-0f766e?style=flat-square" />
  <img alt="Cypher 25" src="https://img.shields.io/badge/query-Cypher%2025-115e59?style=flat-square" />
  <img alt="FastAPI" src="https://img.shields.io/badge/API-FastAPI-009688?style=flat-square" />
  <img alt="Next.js" src="https://img.shields.io/badge/UI-Next.js%2016-111827?style=flat-square" />
  <img alt="PostgreSQL" src="https://img.shields.io/badge/data-PostgreSQL%20%2B%20pgvector-336791?style=flat-square" />
  <img alt="Python" src="https://img.shields.io/badge/python-3.12-3776ab?style=flat-square" />
</p>

<p align="center">
  <a href="#2-problem-statement">Problem</a> ·
  <a href="#3-our-solution">Solution</a> ·
  <a href="#4-why-relate">Why Relate</a> ·
  <a href="#5-how-bhumi-uses-relate">How we use Relate</a> ·
  <a href="#7-agentic-ai-architecture">Architecture</a> ·
  <a href="#9-setup-and-run">Setup</a> ·
  <a href="#11-example-queries">Examples</a>
</p>

---

## 1. Introduction

Mining departments run on institutional knowledge: who owns a project, why a decision was taken, which document backs a figure that is about to go to Parliament. That knowledge is spread across decades of PDFs, directories, returns, parliamentary Q&A, tickets, chats — and people's memories.

**BHUMI** turns it into a connected graph and puts an AI agent on top of it. Officers ask questions in plain language; the **Company Brain** traverses relationships in an embedded **[Relate](https://relatedb.ai/docs/)** graph and answers with the **path it followed**, the **sources it used** and the **exact query it ran** — and states clearly when the evidence is not there.

> **Pitch:** BHUMI tells an officer *who owns an issue, which decision applies, and which page of which document proves it* — in one question, with every hop on screen.

| | |
| --- | --- |
| **Repository** | [github.com/SYLESH-1125/Relate_Neo4j-](https://github.com/SYLESH-1125/Relate_Neo4j-) |
| **Graph engine** | Relate (`relate-db` 1.6.0), embedded in the API — file-backed single-file store |
| **Domain** | Coal ministry / CIL-style desk (synthetic, publishable dataset) |
| **Built for** | Relate by Neo4j Hackathon |

### Project selection and solution — graph explanation

https://github.com/user-attachments/assets/dd6f5152-2daf-4cac-85ef-1a8b3001f1c5

---

## 2. Problem Statement

The pain is not missing data — it is **missing connections**. Institutional knowledge is fragmented across documents, people, projects, decisions and operational records, so officers struggle to identify ownership, trace decisions and retrieve supporting evidence under hard deadlines.

| Sub-problem | What breaks today | What BHUMI targets |
| --- | --- | --- |
| **Expertise dependence** | Officers retire or transfer; "who knew Jharia?" is lost | **People ↔ projects ↔ mines** as explicit relationships |
| **Reporting delays** | 15-day parliamentary clock, ~5-day drafting window | **Issue → owner → decision → source** in one traversal |
| **Manual errors** | Names, units and scales conflict across sources | **Facts with page references**; **aliases kept, not merged** |
| **Buried insights** | Search finds text, not **accountability** | **Multi-hop graph queries** instead of keyword hits |

![Sub-problems, proposed solution and unique selling proposition](docs/images/pitch/problem-solution-usp.png)

---

## 3. Our Solution

BHUMI models the institution as a graph and answers by **traversing relationships**, not by guessing from similar text.

1. **Ingest and govern** — PDFs, DOCX, spreadsheets and scans are parsed into PostgreSQL and object storage, then validated by a human reviewer.
2. **Connect** — validated entities are published into the **Company Brain graph in Relate**: people, teams, projects, mines, subsidiaries, issues, decisions, documents, facts, topics, tickets, chats and memories.
3. **Ask** — the agent classifies the question with deterministic rules, selects a **named graph tool**, runs **parameterized Cypher** against Relate and composes an answer from the rows that came back. No LLM is involved in a Company Brain answer.
4. **Prove** — every answer ships with its **relationship path**, **sources** (document, fact, page, confidence) and **query text**.
5. **Declare gaps** — if a decision or fact is missing, the agent says so rather than inventing evidence.
6. **Remember** — new decisions, facts and each Q&A are written back into Relate. They survive an API restart as long as the host keeps the store file (a Docker volume or a disk; see [Where the Relate data lives](#10-where-the-relate-data-lives)).

### Beyond the mandate

| Principle | How the graph enforces it |
| --- | --- |
| **Rejected, not deleted** | Decisions and facts stay as nodes; validation status lives in PostgreSQL |
| **Declare gaps before drafting** | `KNOWLEDGE_GAPS` finds projects without an owner, decision or fact |
| **Resolve aliases, keep originals** | `alias` properties and `ENTITY_ALIASES` (*Gevra* ↔ *Gevra OC Mine*) |
| **Trace every revision** | `Decision -[:BASED_ON]-> Document <-[:EXTRACTED_FROM]- Fact` |

### Seven-stage architecture

![End-to-end BHUMI architecture — raw sources to audited answers](docs/images/pitch/end-to-end-architecture.png)

| Stage | Name | Role in BHUMI |
| --- | --- | --- |
| 1 | Raw sources | Geological reports, Coal Directory, statutory returns, parliamentary Q&A, live systems |
| 2 | Raw → governed | Scan, extract, normalize, validate, officer review (PostgreSQL + MinIO) |
| 3 | **Unified knowledge** | **Relation graph in Relate** — the connective tissue between evidence, people and commitments |
| 4 | People & access | Role-based access with JWT |
| 5 | Request → plan | Rule-based intent classification selects a bounded graph tool |
| 6 | Plan → answer | Parameterized Cypher on Relate; coverage and gap notices |
| 7 | Answer → audit | Path and sources in the UI; decisions recorded back into the graph |

---

## 4. Why Relate?

A company brain has to answer *who owns this, which decision applies, which document supports it, and which fact on which page.* That is **path traversal**, not similarity search.

![Why a graph beats search alone — the ECL offtake path in BHUMI's Relate graph](docs/images/relate-graph-vs-vector.svg)

| What BHUMI needs | What Relate provides |
| --- | --- |
| A graph that ships *with* the application — nothing extra to host, secure or keep alive | **Embedded database**: `relate.connect(path)` inside the FastAPI process |
| Decisions, facts and memory that survive restarts | **File-backed single-file store** (`.rl`) with write-ahead log and checkpoints, committed per statement |
| A natural model for people, projects, mines, issues, decisions, documents and facts | **Property graph with Cypher 25** |
| Issue → project → person → decision → document → fact in one query | **Multi-hop `MATCH` / `OPTIONAL MATCH`, `shortestPath`, `UNION`, `COUNT {}` subqueries** — each one exercised by the test suite on Relate 1.6.0 |
| Safe, bounded agent tools | **Parameterized queries** — missing parameters are rejected |
| Fast entity lookups | **Indexes** on `id` for every label |
| One consistent source of truth | **Single-writer store** — conflicting writers are refused, and BHUMI fails closed |

| Capability | Vector / keyword search | BHUMI on Relate |
| --- | --- | --- |
| Project ownership | Not native | `OWNS`, `RESPONSIBLE_FOR`, `MEMBER_OF` |
| Decision defence | Hallucination risk | `Decision -[:BASED_ON]-> Document` |
| Evidence chain | One chunk | `Fact -[:EXTRACTED_FROM]-> Document` with `pageRef` |
| Impact analysis | Manual | `DEPENDS_ON`, `AFFECTS`, `shortestPath` |
| Missing proof | Silent guess | Explicit knowledge-gap answers |
| Agent safety | Model-written queries | Fixed, parameterized graph tools |

---

## 5. How BHUMI Uses Relate

| Layer | File | Responsibility |
| --- | --- | --- |
| Relate adapter | [`relate_client.py`](backend/app/infrastructure/graph/relate_client.py) | Opens the store, owns the connection, executes parameterized Cypher, reports health, closes cleanly |
| Graph model and tools | [`company_brain.py`](backend/app/infrastructure/graph/company_brain.py) | Indexes, idempotent seed, every Company Brain query, writes, centrality |
| Query library | [`company_brain.cypher`](backend/cypher/company_brain.cypher) | The same queries in readable form |
| Agent | [`brain_agent.py`](backend/app/services/brain_agent.py) | Intent → tool → Relate → grounded answer + path + sources |
| API lifecycle | [`main.py`](backend/app/main.py) | Seeds on boot, checkpoints and closes on shutdown, exposes `/health` |
| Operations | [`relate_graph.py`](backend/scripts/relate_graph.py) | Seed, inspect, query, export and reset the store |

```python
import relate

conn = relate.connect("data/relate/bhumi_company_brain.rl")   # single-file store; each statement autocommits
rows = conn.execute(
    "MATCH (p:Person)-[:OWNS|RESPONSIBLE_FOR]->(proj {id: $id}) RETURN p.name AS owner",
    {"id": "proj-house"},
).fetchall()
conn.close()                                                    # checkpoint + release the writer lock
```

**Design decisions**

- **One owner thread.** Relate connections are thread-affine, so every statement runs on a dedicated worker thread that owns the connection; FastAPI's async handlers await it. This also serializes writes inside the process.
- **One writer process.** A Relate store accepts one writing process, so the API runs a single worker. If the store cannot be opened, `/health` reports the graph as down and the Company Brain returns **503** — it never answers without the graph.
- **Idempotent seed.** Every seed statement `MERGE`s on a stable `id`, so the API can re-apply it on every boot without duplicating anything or touching runtime data.
- **Centrality without a procedure library.** Relate does not bundle graph-algorithm libraries, so BHUMI reads the edge list from Relate and computes **PageRank** in Python: the graph is treated as **undirected** (edge direction here is a modelling convention, not an endorsement), damping 0.85, iterated to a 1e-9 tolerance, with isolated people kept as dangling nodes. The UI labels it as such and shows the score next to each person's degree from `COUNT { (p)--() }`.
- **Storage vs. host persistence.** `/health` separates `file_backed` (Relate writes to a file) from `deployment_persistence`, which is *declared* by `RELATE_DEPLOYMENT_PERSISTENCE` (`volume`, `ephemeral` or `unknown`) because the API cannot detect whether its host keeps the disk.

**Health check**

```json
GET /health
{
  "status": "ok",
  "graph": "relate",
  "graph_store": {
    "engine": "relate",
    "relate_version": "1.6.0",
    "store_path": "/data/relate/bhumi_company_brain.rl",
    "storage_mode": "file",
    "file_backed": true,
    "deployment_persistence": "volume",
    "nodes": 43,
    "relationships": 60,
    "up": true,
    "store_available": true,
    "store_exists": true,
    "store_bytes": 81920
  }
}
```

---

## 6. Graph Schema and Relationships

<p align="center">
  <img src="docs/images/relate-company-brain-answer.svg" alt="Company Brain on Relate — question, graph hops, tool, path, sources and Cypher" width="100%" />
</p>

### Node labels

| Label | Meaning | Key properties |
| --- | --- | --- |
| `Organization` | Ministry desk root | `id`, `name` |
| `Subsidiary` | CIL-style subsidiary | `id`, `name`, `code` |
| `Person` | Officer / lead | `id`, `name`, `role` |
| `Team` | Owning unit | `id`, `name`, `mandate` |
| `Project` | Programme of work | `id`, `name`, `status` |
| `Mine` | Operating mine | `id`, `name`, `alias` |
| `Document` | SOP, note, annexure, log | `id`, `name`, `kind` |
| `Decision` | Defensible choice | `id`, `title`, `summary`, `decidedOn` |
| `Fact` | Validated statement with provenance | `statement`, `confidence`, `pageRef`, `extractedAt` |
| `Topic` | Thematic tag | `id`, `name` |
| `Issue` | Parliamentary / operational issue | `id`, `title`, `status` |
| `Ticket` / `Chat` | Desk workflow | `id`, `title` / `excerpt`, `channel` |
| `Memory` | Prior Company Brain Q&A | `question`, `answer`, `askedAt`, `intent` |

### Relationship types

`HAS_SUBSIDIARY` · `MEMBER_OF` · `OWNS` · `RESPONSIBLE_FOR` · `KNOWS_ABOUT` · `WORKED_ON` · `AUTHORED` · `ABOUT` · `DECIDED_BY` · `BASED_ON` · `AFFECTS` · `DEPENDS_ON` · `BELONGS_TO` · `REFERENCES` · `MENTIONS` · `EXTRACTED_FROM` · `RAISED_BY` · `ASKED_BY`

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

| Layer | Labels | Why it exists |
| --- | --- | --- |
| **Org structure** | `Organization`, `Subsidiary`, `Mine`, `Team` | Scope questions to ECL, SECL, Gevra and more |
| **Accountability** | `Person`, `Project`, `Issue` | "Who owns this PQ?" is a **path**, not a keyword hit |
| **Defensibility** | `Decision`, `Document`, `Fact` | Every published figure traces to a `pageRef` |
| **Operations** | `Ticket`, `Chat`, `Memory` | Impact analysis and session memory for the agent |

### Graph walkthroughs

https://github.com/user-attachments/assets/ca29a866-e5f4-4e83-b60c-03b30973cb3e

https://github.com/user-attachments/assets/639ddd1a-a7bd-4a29-9c16-66276066d638

### Dataset

A **synthetic** coal-ministry / CIL-style desk, safe to publish and reproduce: 5 officers (e.g. *Vikram Sethi, Director, Parliamentary Affairs*), 5 teams, 5 projects, 8 subsidiaries, 3 mines, 4 documents, 4 decisions, page-referenced facts, an open House issue, tickets and a desk chat — **43 nodes and 60 relationships** at seed time. A full export is available at [`docs/relate/company-brain-seed-export.json`](docs/relate/company-brain-seed-export.json).

---

## 7. Agentic AI Architecture

```mermaid
flowchart TB
  U["Mining Department / Officer"] --> FE["Next.js Dashboard<br/>Company Brain · Graph Explorer · Query · Reports"]
  FE --> API["FastAPI Backend<br/>/api/brain/ask · /api/brain/brief · /api/graph"]
  API --> AG["Company Brain agent<br/>rule-based intent → named graph tool"]
  AG --> RC["Relate adapter<br/>owner thread · parameterized Cypher"]
  RC --> RG[("Relate embedded graph<br/>bhumi_company_brain.rl")]
  RG --> TR["Relationship traversal<br/>multi-hop MATCH · shortestPath"]
  TR --> EV["Evidence and provenance<br/>Decision → Document ← Fact (page)"]
  EV --> ANS["Grounded answer<br/>answer + path + sources + query"]
  ANS --> FE
  AG -->|remember| RG

  API --> PG[("PostgreSQL + pgvector<br/>users · documents · validations · embeddings")]
  API --> S3[("MinIO / S3<br/>source files")]
  API --> LLM["LLM via OpenRouter<br/>document Q&A · topics · report drafting"]
```

```mermaid
sequenceDiagram
  participant U as Officer
  participant API as FastAPI /api/brain/ask
  participant A as Company Brain agent
  participant R as Relate (embedded)
  U->>API: natural-language question
  API->>A: question + signed-in officer
  A->>R: entity catalog
  A->>A: classify intent, match entities
  A->>R: named tool + $parameters
  R-->>A: nodes, relationships, facts
  A->>R: MERGE Memory -[:ABOUT]-> entities
  A-->>API: answer + path + sources + cypher
  API-->>U: rendered in the Company Brain UI
```

**Principles**

### How a Company Brain answer is produced

| Stage | What runs | LLM? |
| --- | --- | --- |
| Orchestration | Regular-expression intent classification plus entity matching against the node catalog read from Relate ([`brain_agent.py`](backend/app/services/brain_agent.py)) | No |
| Tool selection | A fixed mapping from intent to one named graph tool | No |
| Graph execution | That tool's fixed, parameterized Cypher on the embedded Relate store | No |
| Answer synthesis | Python templates that turn the returned rows into the answer, path and sources | No |

The `OPENROUTER_*` settings configure the separate document Q&A, topic and report features; they are not used by `/api/brain/ask`. LLM-assisted tool selection was considered and left out: deterministic routing is cheaper, testable and auditable, and every example question already routes correctly.

- **Bounded tools.** Intents — `issue`, `owns`, `knows`, `decision`, `evidence`, `impact`, `related`, `gaps`, `aliases`, `path`, `memory` — map to fixed Cypher. The LLM never writes or runs a graph query.
- **Grounded composition.** Answers are assembled from the rows Relate returns; the path and sources on screen are those rows.
- **Honest gaps.** No linked project → *"missing ownership evidence"*. No decision → *"No decision in the graph supports this issue yet."*
- **Memory.** Every Q&A becomes a `Memory` node linked to the entities it concerned, available to later sessions.
- **LLM where it adds value.** OpenRouter powers document Q&A for questions outside the graph, topic analysis and report drafting.

---

## 8. Key Features

| Graph tool | What it answers | Relate operation |
| --- | --- | --- |
| **Issue investigation** | Issue → project → owner → decision → document → fact | Six-hop `OPTIONAL MATCH` chain |
| **Ownership** | Who owns or is responsible for something | `OWNS` / `RESPONSIBLE_FOR` / team `OWNS` |
| **Decision trace** | Who decided, based on what, affecting what | `DECIDED_BY`, `BASED_ON`, `AFFECTS` |
| **Evidence** | Decisions and facts behind a project | `Decision → Document ← Fact` |
| **Impact analysis** | What breaks if a mine or project goes down | `DEPENDS_ON`, `AFFECTS`, tickets, chats |
| **Related work** | Projects sharing mines, teams or decisions | Shared-neighbour patterns |
| **Knowledge gaps** | Projects missing an owner, decision or fact | Aggregation over `OPTIONAL MATCH` |
| **Entity aliases** | Duplicate and alternate names, originals kept | Alias property + name-collision `UNION` |
| **Explain a connection** | How two entities relate | `shortestPath` (≤ 8 hops) |
| **Expertise centrality** | Who is central in the organization | Edge list from Relate + undirected PageRank in Python |
| **Write-back** | New decisions (`POST /api/brain/decisions`), facts (`POST /api/brain/facts`), validated documents, memories | `MERGE` with provenance edges |
| **Graph explorer** | Interactive view of the whole graph | Edge slice → force-directed canvas |

**Platform features:** document upload and parsing (PDF, DOCX, spreadsheets, OCR), human-in-the-loop validation (validated documents publish into Relate), semantic search over pgvector, topic intelligence, parliamentary question workspace, report editor with export and secure sharing, analytics dashboard, audit log, role-based access and a multilingual voice assistant.

---

## 9. Setup and Run

**Prerequisites:** Docker + Docker Compose, Node.js 20+ (Python 3.11+ to run the backend outside Docker).

```bash
git clone https://github.com/SYLESH-1125/Relate_Neo4j-.git
cd Relate_Neo4j-

cp .env.example .env
# JWT_SECRET:  python -c "import secrets; print(secrets.token_hex(32))"
# DEMO_ADMIN_EMPLOYEE_ID / DEMO_ADMIN_PASSWORD for the first sign-in
# optional: OPENROUTER_API_KEY, SARVAM_API_KEY

docker compose up --build        # PostgreSQL, MinIO and the API with embedded Relate → http://localhost:8000
```

```bash
cd frontend
cp .env.example .env.local       # set NEXT_PUBLIC_DEMO_MODE=false and NEXT_PUBLIC_API_URL=http://localhost:8000
npm ci
npm run dev                      # http://localhost:3000
```

Sign in, then open **Company Brain** (`/brain`) or **Graph Explorer** (`/graph`). Without both frontend variables the app runs on preview fixtures and the Company Brain page labels them as such; it never shows a fixture as a graph answer when the API is configured.

**Backend without Docker**

```bash
cd backend
pip install -r requirements.txt   # includes relate-db
alembic upgrade head              # requires PostgreSQL (DATABASE_URL)
uvicorn app.main:app --port 8000 --workers 1
```

**Tests**

```bash
cd backend && JWT_SECRET=test pytest -v   # real temporary Relate stores, no mocks of the graph layer; no Postgres or Docker needed
```

**Configuration**

| Variable | Default | Purpose |
| --- | --- | --- |
| `RELATE_STORE_PATH` | `data/relate/bhumi_company_brain.rl` (Docker: `/data/relate/…`) | `.rl` → single-file store; other paths → directory store |
| `RELATE_SEED_ON_STARTUP` | `true` | Re-apply the idempotent seed on boot |
| `RELATE_DEPLOYMENT_PERSISTENCE` | `unknown` (Compose: `volume`, Render free: `ephemeral`) | Declares whether the host keeps the store file; reported by `/health` |
| `WEB_CONCURRENCY` | `1` | One writing process per Relate store |

Other settings (PostgreSQL, MinIO, JWT, OpenRouter, Sarvam, demo accounts) are documented in [`.env.example`](.env.example), [`backend/.env.example`](backend/.env.example) and [`frontend/.env.example`](frontend/.env.example). Hosting notes: [`docs/DEPLOY-RENDER-SUPABASE.md`](docs/DEPLOY-RENDER-SUPABASE.md).

---

## 10. Where the Relate Data Lives

| Environment | Store location | Persistence |
| --- | --- | --- |
| Local backend | `backend/data/relate/bhumi_company_brain.rl` | A single file on your disk; kept until you delete it. The repo ships this file **already seeded** (43 nodes, 60 relationships, synthetic data), so you can open the graph without running anything: `python scripts/relate_graph.py info` |
| Docker Compose | `/data/relate/bhumi_company_brain.rl` on the `relate_data` named volume | Kept across restarts and `docker compose down`; removed by `docker compose down -v` |
| Render free (Option A) | `/data/relate/…` on an ephemeral filesystem | Re-seeded on every boot; runtime writes are lost |
| Render paid (Option B) | `/data/relate/…` on an attached disk | Kept across restarts |

Restart persistence is tested through a real API process (`backend/tests/test_api_restart.py`): it records a decision over HTTP, stops the server gracefully, starts a new one on the same file, then repeats after a hard kill, and checks the decisions and the node and relationship counts each time.

The store is a single Relate file with a write-ahead log and periodic checkpoints; the API checkpoints and closes it on shutdown. The binary store is not committed — the seed is reproducible and a JSON export is provided.

**Inspect the graph** (stop the API first — the store has a single writer):

```bash
cd backend
python scripts/relate_graph.py info                 # store path, size, counts per label and relationship type
python scripts/relate_graph.py query "MATCH (i:Issue)-[:AFFECTS]->(p:Project)<-[:RESPONSIBLE_FOR]-(o:Person) RETURN i.name, p.name, o.name"
python scripts/relate_graph.py export graph.json    # nodes and relationships as JSON
python scripts/relate_graph.py seed                 # idempotent
python scripts/relate_graph.py reset --yes          # delete and re-seed
```

---

## 11. Example Queries

| Ask the Company Brain | Tool |
| --- | --- |
| Who owns the **ECL offtake variance** issue and what **decision** supports the response? | `issue_investigation` |
| What **knowledge gaps** exist in the graph? | `knowledge_gaps` |
| **Trace** the decision to adopt human-in-loop validation. | decision trace |
| What **breaks** if Gevra goes down? | `impact` |
| **List entity aliases** and duplicate names. | `entity_aliases` |

### Worked example — ECL offtake variance

| Hop | Relationship | Node |
| --- | --- | --- |
| 1 | `AFFECTS` | Issue *ECL offtake variance in the House briefing* → Project *House Question Turnaround* |
| 2 | `AFFECTS` | Issue → Subsidiary *ECL* |
| 3 | `RESPONSIBLE_FOR` | *Vikram Sethi* → project |
| 4 | `AFFECTS` | Decision *Answer ECL offtake variance from validated PQ log only* → project |
| 5 | `BASED_ON` | Decision → Document *Parliamentary Question Log* |
| 6 | `EXTRACTED_FROM` | Fact *ECL offtake trailed plan by 6% in Q1 due to rake allocation* (page 4) → PQ log |

```cypher
MATCH (i:Issue)
WHERE i.id = $id OR toLower(coalesce(i.title, i.name, '')) CONTAINS toLower($needle)
WITH i ORDER BY size(coalesce(i.title, i.name, '')) DESC LIMIT 1
OPTIONAL MATCH (i)-[:AFFECTS]->(proj:Project)
OPTIONAL MATCH (person:Person)-[pr:OWNS|RESPONSIBLE_FOR]->(proj)
OPTIONAL MATCH (d:Decision)-[:AFFECTS]->(proj)
OPTIONAL MATCH (d)-[:BASED_ON]->(doc:Document)
OPTIONAL MATCH (f:Fact)-[:EXTRACTED_FROM]->(doc)
RETURN i.title, proj.name, person.name, d.title, doc.name, f.statement, f.pageRef
```

If hop 4 were missing, the agent would answer that no decision in the graph supports the issue — it never invents a source.

**Over the API**

```bash
curl -s -X POST "http://localhost:8000/api/brain/ask" \
  -H "Authorization: Bearer YOUR_JWT" \
  -H "Content-Type: application/json" \
  -d '{"question": "Who owns the ECL offtake variance issue and what decision supports the response?"}'
```

```json
{
  "answer": "Issue “ECL offtake variance in the House briefing”. Project: House Question Turnaround. Subsidiary: ECL. Responsible: Vikram Sethi (Director, Parliamentary Affairs). Decision “Answer ECL offtake variance from validated PQ log only” is based on Parliamentary Question Log. Supporting fact: ECL offtake trailed plan by 6% in Q1 due to rake allocation. (page 4).",
  "intent": "issue",
  "tool": "issue_investigation",
  "path": [
    { "fromLabel": "ECL offtake variance in the House briefing", "relationship": "AFFECTS", "toLabel": "House Question Turnaround" },
    { "fromLabel": "Vikram Sethi", "relationship": "OWNS", "toLabel": "House Question Turnaround" },
    { "fromLabel": "Answer ECL offtake variance from validated PQ log only", "relationship": "BASED_ON", "toLabel": "Parliamentary Question Log" }
  ],
  "sources": [
    { "label": "Parliamentary Question Log", "kind": "Document", "nodeId": "doc-pq-log", "detail": "source document" }
  ],
  "cypher": "MATCH (i:Issue) …"
}
```

**Writing to the graph**

| Endpoint | Body | Writes |
| --- | --- | --- |
| `POST /api/brain/decisions` | `title`, `summary`, `decidedBy`, `basedOn`, `affects` | `Decision -[:DECIDED_BY]-> Person`, `-[:BASED_ON]-> Document`, `-[:AFFECTS]-> node` |
| `POST /api/brain/facts` | `statement`, `document` (id or exact name of an existing Document), `confidence` (0–1), `pageRef` (≥ 1) | `Fact -[:EXTRACTED_FROM]-> Document`; 404 if the document is not in the graph |

For older clients, `POST /api/brain/facts` with the decision body still records a Decision and answers with a `Deprecation: true` header.

---

## 12. Technology Stack

| Tier | Technology |
| --- | --- |
| **Graph** | **Relate** (`relate-db` 1.6.0) — embedded, Cypher 25, file-backed single-file store |
| Frontend | Next.js 16, React 19, TypeScript, Tailwind CSS 4, Recharts, TipTap |
| API | FastAPI, Pydantic, SQLAlchemy (async), Alembic, uvicorn |
| Relational + vectors | PostgreSQL 16 + pgvector |
| Object storage | MinIO (S3-compatible) |
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2` |
| LLM | OpenRouter (configurable model) |
| Document parsing | PyMuPDF, pdfplumber, pytesseract, python-docx, openpyxl |
| Reports | ReportLab, Matplotlib |
| Voice | Sarvam AI (browser speech APIs as fallback) |
| Auth | JWT, bcrypt, role-based access |
| Delivery | Docker Compose, Render, Vercel |

---

## 13. Impact and Evaluation

![System impact, effort waterfall, pipeline and before/after metrics](docs/images/pitch/impact-metrics.png)

| Metric | Today | With BHUMI (target) |
| --- | --- | --- |
| Figures traceable to source | Ad hoc | Every Company Brain figure linked to a `Fact` with a page reference |
| Model-written queries on institutional data | Unbounded risk | None — bounded, parameterized graph tools |
| Reply preparation effort | 100 (baseline) | ~20, with officer approval kept deliberately |
| Sentences verified before publication | Ad hoc | Path and sources on every answer |

*Targets come from product research and are projections, not measured results.*

**How we evaluate the Company Brain**

- **Grounding:** every answer is checked against the path and sources returned by Relate.
- **Gap honesty:** questions with a missing hop must produce an explicit gap answer.
- **Persistence:** decisions recorded through the API must survive an API restart (tested with a real uvicorn process, graceful stop and hard kill).
- **Reproducibility:** an integration test suite runs every graph tool, the agent's example questions, PageRank properties, persistence across processes and API restarts, store locking and the HTTP API against real Relate stores. CI (`.github/workflows/ci.yml`) runs it with the frontend lint/build and Docker builds.

### Research and public data foundations

![Research focus, key data sources and related work](docs/images/pitch/research-data-sources.png)

| Source | Use |
| --- | --- |
| [Ministry of Coal](https://www.coal.gov.in) | Policy, production statistics |
| [Coal Directory / statistics](https://www.coal.gov.in/major-statistics/coal-statistics) | Structured production context |
| [Coal India Ltd.](https://www.coalindia.in) | Subsidiary reporting |
| [DGMS](https://www.dgms.gov.in) | Safety intelligence |
| [Parliament digital library](https://eparlib.sansad.in) | Parliamentary question lineage |
| [data.gov.in](https://www.data.gov.in) | Open mining datasets |

---

## 14. Previous Work and What We Built for the Relate Hackathon

BHUMI was **not started for this hackathon**. It was created on **16 October 2026** and built over 16–18 October 2026 with the Company Brain graph on **FalkorDB** (briefly Neo4j first), and submitted to an earlier graph hackathon. The Relate work began on **10 December 2026**. The git history is kept intact so every line can be checked (`git log --reverse`).

| Previously developed (16–18 Oct 2026, FalkorDB) | Relate hackathon work (from 10 Dec 2026) |
| --- | --- |
| Next.js frontend: dashboard, upload, validation, query, reports, topics, parliamentary, analytics, admin pages | Replaced FalkorDB with an **embedded Relate store**: `relate_client.py` (owner thread, single writer, fail-closed 503, checkpoint on close) |
| FastAPI backend, PostgreSQL/pgvector, MinIO, document parsing and validation pipeline | Ported the schema, indexes, seed and every Company Brain query to Relate's Cypher; PageRank moved into Python because Relate has no algorithm procedures |
| Company Brain graph schema, rule-based agent, graph tools and Company Brain / Graph Explorer UI (on FalkorDB) | Relate integration test suite on real stores, including restart persistence through a real API process |
| FalkorDB-based tests and Render/Vercel deployment | `relate_graph.py` (seed / info / query / export / reset) and the committed seed export |
| | `/health` storage vs. deployment persistence, Fact and Decision write endpoints, preview-fixture labelling, CI workflow, Render Option A/B docs |

> **Eligibility:** whether a project started before the hackathon and migrated to Relate qualifies is for the organizers to decide. This section is here so they can judge it from the facts.

## 15. Limitations and Future Work

- **Single writer.** One API process and one instance per store. BHUMI does not scale horizontally today; Relate documents read-only and server (`relate serve`) modes, which this project has not used or tested.
- **Centrality in Python.** PageRank runs in the application over the full edge list on every brief. That is fine at this graph's size (43 nodes at seed) and has not been measured on large graphs.
- **No LLM in the Company Brain.** Intent routing is pattern-based, so questions phrased far from the patterns fall back to a neighbourhood summary of the matched entity.
- **Synthetic seed.** Production would publish governed facts from the validation pipeline into the graph.
- **Entity matching** is by exact name and token overlap.

**Roadmap:** expose the bounded graph tools over MCP for other agents · ingest the public sources above · evaluation sets for grounding and gap detection · multilingual Company Brain answers.

---

## 16. AI Tools and Third-Party Services

| Tool / service | Use |
| --- | --- |
| **Relate** (`relate-db`, Apache License 2.0) | Embedded graph database for the Company Brain — [relatedb.ai](https://relatedb.ai/docs/) |
| OpenRouter | LLM gateway for document Q&A, topic analysis and report drafting |
| `sentence-transformers/all-MiniLM-L6-v2` | Embeddings stored in pgvector |
| Sarvam AI | Optional speech-to-text and text-to-speech |
| PostgreSQL / pgvector, MinIO | Relational data, vectors, source files |
| Render, Vercel, Supabase | Hosting |
| AI coding assistants | Used during development and documentation |

---

## 17. License and Acknowledgements

All rights reserved by the author unless a license file is added to this repository.

- **Author:** [SYLESH-1125](https://github.com/SYLESH-1125)
- **Thanks to** the Relate team for the embeddable graph database and its documentation, and to the public institutions whose open data informs BHUMI's roadmap — Ministry of Coal, Coal India Ltd., DGMS, the Parliament of India digital library and data.gov.in.

<p align="center"><sub>BHUMI · Connected, traceable, evidence-first mining intelligence · powered by Relate</sub></p>
