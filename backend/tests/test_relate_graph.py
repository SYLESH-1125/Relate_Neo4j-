"""Company Brain on the embedded Relate store.

Every test opens a real Relate store on disk (a fresh ``*.rl`` file under pytest's tmp_path);
nothing is mocked at the graph layer. Requires ``relate-db`` (see requirements.txt).
"""

import json
import os
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

relate = pytest.importorskip("relate")

BACKEND_DIR = Path(__file__).resolve().parents[1]
SEED_SUBSIDIARIES = ["ECL", "BCCL", "CCL", "NCL", "WCL", "SECL", "MCL", "NEC"]


def _use_store(path: str) -> None:
    from app.config import settings
    from app.infrastructure.graph.relate_client import close_graph

    close_graph()
    object.__setattr__(settings, "relate_store_path", path)


@pytest.fixture
def store(tmp_path):
    path = str(tmp_path / "bhumi_test.rl")
    _use_store(path)
    yield path
    from app.infrastructure.graph.relate_client import close_graph

    close_graph()


@pytest.fixture
async def brain(store):
    from app.infrastructure.graph import company_brain

    await company_brain.seed_company_brain(SEED_SUBSIDIARIES)
    return company_brain


async def _counts(brain) -> tuple[int, int]:
    rows = await brain.run("MATCH (n) WITH count(n) AS n OPTIONAL MATCH ()-[r]->() RETURN n, count(r) AS r")
    return int(rows[0]["n"]), int(rows[0]["r"])


# 1–2. initialization and health ------------------------------------------------------------

async def test_store_initialises_as_file_backed(store):
    from app.infrastructure.graph.relate_client import ping, status

    assert await ping()
    info = await status()
    assert info["engine"] == "relate"
    assert info["up"] is True and info["store_available"] is True
    assert info["file_backed"] is True
    assert info["storage_mode"] == "file"
    assert info["deployment_persistence"] == "unknown"  # not declared -> not claimed
    assert "persistent" not in info
    assert Path(store).exists() and info["store_exists"] is True


async def test_status_storage_modes(tmp_path):
    from app.config import settings
    from app.infrastructure.graph.relate_client import close_graph, status

    try:
        _use_store(str(tmp_path / "dirstore"))
        object.__setattr__(settings, "relate_deployment_persistence", "volume")
        info = await status()
        assert info["storage_mode"] == "directory" and info["file_backed"] is True
        assert info["deployment_persistence"] == "volume" and info["up"] is True

        object.__setattr__(settings, "relate_deployment_persistence", "made-up")
        assert (await status())["deployment_persistence"] == "unknown"

        _use_store(":memory:")
        object.__setattr__(settings, "relate_deployment_persistence", "volume")
        info = await status()
        assert info["storage_mode"] == "memory" and info["file_backed"] is False
        assert info["deployment_persistence"] == "none" and info["store_exists"] is False
    finally:
        object.__setattr__(settings, "relate_deployment_persistence", "unknown")
        close_graph()


async def test_status_reports_down_when_store_is_locked(store):
    from app.infrastructure.graph.relate_client import GraphUnavailable, close_graph, run, status

    holder = relate.connect(store)  # another writer holds the single-writer lock
    try:
        close_graph()
        with pytest.raises(GraphUnavailable):
            await run("RETURN 1 AS ok")
        info = await status()
        assert info["up"] is False and info["store_available"] is False
        assert "locked" in info["error"]
    finally:
        holder.close()
        close_graph()


# 3–6. schema, seed idempotency, nodes and relationships -----------------------------------

async def test_schema_indexes_created(brain):
    rows = await brain.run("SHOW INDEXES")
    text = json.dumps(rows, default=str)
    for label in ("Person", "Project", "Decision", "Fact", "Issue"):
        assert f"{label.lower()}_id" in text


async def test_seed_creates_full_schema(brain):
    rows = await brain.run(brain.COUNTS)
    kinds: dict[str, int] = {}
    for row in rows:
        kind = brain.label_of(row["kind"])
        kinds[kind] = kinds.get(kind, 0) + int(row["total"])
    for label in ("Organization", "Subsidiary", "Person", "Team", "Project", "Mine", "Document",
                  "Decision", "Fact", "Topic", "Issue", "Ticket", "Chat"):
        assert kinds.get(label, 0) >= 1, label
    assert kinds["Person"] == 5
    assert kinds["Subsidiary"] == len(SEED_SUBSIDIARIES)

    rel_rows = await brain.run("MATCH ()-[r]->() RETURN DISTINCT type(r) AS t")
    types = {row["t"] for row in rel_rows}
    for rel in ("HAS_SUBSIDIARY", "MEMBER_OF", "OWNS", "RESPONSIBLE_FOR", "KNOWS_ABOUT", "WORKED_ON",
                "AUTHORED", "ABOUT", "DECIDED_BY", "BASED_ON", "AFFECTS", "DEPENDS_ON", "BELONGS_TO",
                "MENTIONS", "EXTRACTED_FROM", "RAISED_BY"):
        assert rel in types, rel


async def test_seed_is_idempotent(brain):
    before = await _counts(brain)
    await brain.seed_company_brain(SEED_SUBSIDIARIES)
    await brain.seed_company_brain(SEED_SUBSIDIARIES)
    assert await _counts(brain) == before
    dupes = await brain.run("MATCH (n) WITH n.id AS id, count(*) AS c WHERE c > 1 RETURN id")
    assert dupes == []


async def test_parameterized_retrieval(brain):
    rows = await brain.run("MATCH (p:Person {id: $id}) RETURN p.name AS name", {"id": "person-vikram"})
    assert rows == [{"name": "Vikram Sethi"}]


async def test_missing_parameter_is_an_error(brain):
    with pytest.raises(relate.ProgrammingError):
        await brain.run("MATCH (p:Person {id: $id}) RETURN p")


# 7–11. traversal, ownership, provenance, gaps ----------------------------------------------

async def test_issue_investigation_multihop(brain):
    rows = await brain.run(brain.ISSUE_INVESTIGATION, {"id": "issue-ecl-offtake", "needle": "ECL offtake"})
    assert rows
    assert any(r["project"] == "House Question Turnaround" for r in rows)
    assert any(r["person"] == "Vikram Sethi" for r in rows)
    assert any(r["decision"] == "Answer ECL offtake variance from validated PQ log only" for r in rows)
    assert any(r["document"] == "Parliamentary Question Log" for r in rows)
    assert any(r["fact"] and r["fact"].startswith("ECL offtake trailed plan") and r["pageRef"] == 4 for r in rows)


async def test_ownership(brain):
    people = await brain.run(brain.OWNS_PEOPLE, {"id": "proj-house"})
    assert {(r["person"], r["rel"]) for r in people} == {("Vikram Sethi", "OWNS"), ("Vikram Sethi", "RESPONSIBLE_FOR")}
    teams = await brain.run(brain.OWNS_TEAMS, {"id": "proj-house"})
    assert [r["team"] for r in teams] == ["Parliamentary Response"]


async def test_decision_provenance(brain):
    rows = await brain.run(brain.DECISION_BY_ID, {"id": "dec-hil"})
    assert rows[0]["person"] == "Ananya Rao"
    assert rows[0]["document"] == "Validation SOP 2026"
    assert rows[0]["affects"] == "Legacy Record Digitisation"


async def test_knowledge_gaps(brain):
    rows = await brain.run(brain.KNOWLEDGE_GAPS)
    by_name = {r["project"]: r for r in rows}
    rehab = by_name["Abandoned Mine Land Rehabilitation"]
    assert rehab["owner"] is None and rehab["decisionCount"] == 0 and rehab["factCount"] == 0
    assert "House Question Turnaround" not in by_name  # owner, decision and fact all present


async def test_impact(brain):
    rows = await brain.run(brain.IMPACT, {"id": "mine-gevra"})
    assert "Subsidiary Production Brief" in rows[0]["projects"]
    assert "Hold the Gevra dispatch brief until the annexure is validated" in rows[0]["decisions"]


async def test_entity_aliases(brain):
    rows = await brain.run(brain.ENTITY_ALIASES)
    assert any(r["name"] == "Gevra" and r["alias"] == "Gevra OC Mine" for r in rows)


async def test_shortest_path(brain):
    rows = await brain.run(brain.SHORTEST_PATH, {"fromId": "person-meera", "toId": "dec-jharia"})
    assert rows and rows[0]["ids"][0] == "person-meera" and rows[0]["ids"][-1] == "dec-jharia"
    assert len(rows[0]["rels"]) == len(rows[0]["ids"]) - 1


async def test_related_projects_and_neighbours(brain):
    rows = await brain.run(brain.NEIGHBORS, {"id": "proj-house"})
    assert {"out", "in"} >= {r["dir"] for r in rows} and len(rows) >= 4
    related = await brain.run(brain.RELATED_PROJECTS, {"id": "proj-house"})
    assert related and isinstance(related[0]["sharedDecision"], list)


async def test_pagerank_replacement(brain):
    assert brain.pagerank([]) == {}
    ranks = brain.pagerank([("a", "b"), ("b", "c")])
    assert ranks["b"] > ranks["a"] and abs(sum(ranks.values()) - 1.0) < 1e-6
    central = await brain.central_people()
    assert central[0]["name"] == "Vikram Sethi"
    assert all(person["connections"] > 0 for person in central)
    assert central == sorted(central, key=lambda p: (p["score"], p["connections"]), reverse=True)


def test_pagerank_is_undirected():
    from app.infrastructure.graph.company_brain import pagerank

    forward = pagerank([("a", "b"), ("b", "c")])
    reverse = pagerank([("b", "a"), ("c", "b")])
    for node in forward:
        assert forward[node] == pytest.approx(reverse[node], abs=1e-12)
    assert forward["a"] == pytest.approx(forward["c"], abs=1e-12)  # symmetric ends


def test_pagerank_isolated_nodes_and_self_loops():
    from app.infrastructure.graph.company_brain import pagerank

    ranks = pagerank([("a", "b"), ("c", "c")], nodes=["a", "b", "lonely"])
    assert set(ranks) == {"a", "b", "c", "lonely"}  # isolated and self-loop-only nodes kept
    assert sum(ranks.values()) == pytest.approx(1.0, abs=1e-9)
    assert ranks["lonely"] == pytest.approx(ranks["c"], abs=1e-12)
    assert 0 < ranks["lonely"] < ranks["a"]
    assert pagerank([], nodes=["x", "y"]) == {"x": pytest.approx(0.5), "y": pytest.approx(0.5)}


def test_pagerank_converges_to_known_values():
    from app.infrastructure.graph.company_brain import pagerank

    # Star with centre h and 3 leaves, undirected, d=0.85. Closed form:
    # leaf = (1-d)/4 + d*h/3 ; h = (1-d)/4 + d*3*leaf  ->  h = 0.4797297..., leaf = 0.1734234...
    ranks = pagerank([("h", "x"), ("h", "y"), ("h", "z")])
    assert ranks["h"] == pytest.approx(0.47972972972972966, abs=1e-8)
    assert ranks["x"] == pytest.approx(0.17342342342342343, abs=1e-8)
    capped = pagerank([("h", "x"), ("h", "y"), ("h", "z")], max_iterations=1)
    assert capped["h"] != pytest.approx(ranks["h"], abs=1e-6)  # one round is not converged


async def test_graph_explorer_slice(brain):
    nodes, edges = await brain.fetch_graph(limit=500)
    assert len(nodes) > 30 and len(edges) > 50
    assert {e["source"] for e in edges} <= {n["id"] for n in nodes}


# 12–13. writes -------------------------------------------------------------------------------

async def test_fact_insertion(brain):
    await brain.upsert_fact(
        fact_id="fact-test", statement="Synthetic test fact for regression.",
        document_id="doc-validation-sop", document_name="Validation SOP 2026",
        confidence=0.99, page_ref=1, extracted_at="2026-12-10T00:00:00Z",
    )
    await brain.upsert_fact(
        fact_id="fact-test", statement="Synthetic test fact for regression.",
        document_id="doc-validation-sop", document_name="Validation SOP 2026",
        confidence=0.99, page_ref=1, extracted_at="2026-12-10T00:00:00Z",
    )
    rows = await brain.run(
        "MATCH (f:Fact {id: 'fact-test'})-[e:EXTRACTED_FROM]->(d:Document) RETURN d.name AS document, count(e) AS edges"
    )
    assert rows == [{"document": "Validation SOP 2026", "edges": 1}]


async def test_decision_insertion(brain):
    await brain.record_decision(
        decision_id="dec-test", title="Route Gevra dispatch queries through the ops desk",
        summary="Test decision.", decided_on="2026-12-10", decided_by="Rohan Deshmukh",
        based_on="Q1 Production Annexure", affects="Gevra",
    )
    rows = await brain.run(brain.DECISION_BY_ID, {"id": "dec-test"})
    assert rows[0]["person"] == "Rohan Deshmukh"
    assert rows[0]["personId"] == "person-rohan"  # merged onto the existing person, not duplicated
    assert rows[0]["document"] == "Q1 Production Annexure"
    assert rows[0]["affectsId"] == "mine-gevra"


# 14. persistence -----------------------------------------------------------------------------

async def test_persistence_after_reopen(brain, store):
    from app.infrastructure.graph.relate_client import close_graph, run

    await brain.record_decision(
        decision_id="dec-persist", title="Persisted decision", summary="Survives reopen.",
        decided_on="2026-12-10", decided_by="Ananya Rao", based_on="Validation SOP 2026",
        affects="Legacy Record Digitisation",
    )
    close_graph()
    rows = await run("MATCH (d:Decision {id: 'dec-persist'})-[:DECIDED_BY]->(p) RETURN p.name AS name")
    assert rows == [{"name": "Ananya Rao"}]


def _child(script: str, store: str) -> str:
    env = {**os.environ, "RELATE_STORE_PATH": store, "JWT_SECRET": "pytest-only"}
    result = subprocess.run(
        [sys.executable, "-c", textwrap.dedent(script)],
        cwd=BACKEND_DIR, env=env, capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, result.stderr
    return result.stdout.strip().splitlines()[-1]


def test_persistence_across_processes(tmp_path):
    store = str(tmp_path / "restart.rl")
    _child(
        """
        import asyncio
        from app.infrastructure.graph import company_brain as b
        from app.infrastructure.graph.relate_client import close_graph
        async def main():
            await b.seed_company_brain(["ECL", "SECL", "BCCL"])
            await b.record_decision("dec-restart", "Decision written before restart", "x",
                                    "2026-12-10", "Vikram Sethi", "Parliamentary Question Log",
                                    "House Question Turnaround")
        asyncio.run(main()); close_graph(); print("written")
        """,
        store,
    )
    out = _child(
        """
        import asyncio, json
        from app.infrastructure.graph import company_brain as b
        from app.infrastructure.graph.relate_client import close_graph
        rows = asyncio.run(b.run("MATCH (d:Decision {id: 'dec-restart'})-[:AFFECTS]->(p) RETURN p.name AS p"))
        close_graph(); print(json.dumps(rows))
        """,
        store,
    )
    assert json.loads(out) == [{"p": "House Question Turnaround"}]


# 15–16. agent ------------------------------------------------------------------------------

async def test_agent_ecl_offtake_investigation(brain):
    from app.services.brain_agent import answer

    result = await answer(
        "Who owns the ECL offtake variance issue and what decision supports the response?",
        actor_id="t1", actor_name="Test Officer",
    )
    assert result["tool"] == "issue_investigation"
    hops = [(s["from_label"], s["relationship"], s["to_label"]) for s in result["path"]]
    issue = "ECL offtake variance in the House briefing"
    assert (issue, "AFFECTS", "House Question Turnaround") in hops
    assert ("Vikram Sethi", "OWNS", "House Question Turnaround") in hops or \
        ("Vikram Sethi", "RESPONSIBLE_FOR", "House Question Turnaround") in hops
    assert ("Answer ECL offtake variance from validated PQ log only", "BASED_ON", "Parliamentary Question Log") in hops
    assert any(rel == "EXTRACTED_FROM" and to == "Parliamentary Question Log" for _, rel, to in hops)
    kinds = {s["kind"] for s in result["sources"]}
    assert {"Issue", "Project", "Person", "Decision", "Document", "Fact"} <= kinds
    assert "Vikram Sethi" in result["answer"]
    # the answer was remembered in Relate
    mem = await brain.run("MATCH (m:Memory)-[:ASKED_BY]->(u:Person {id: 'user-t1'}) RETURN count(m) AS c")
    assert mem[0]["c"] == 1


async def test_agent_knowledge_gaps(brain):
    from app.services.brain_agent import answer

    result = await answer("What knowledge gaps exist in the graph?", actor_id="t1", actor_name="T")
    assert result["tool"] == "knowledge_gaps"
    assert "Abandoned Mine Land Rehabilitation" in result["answer"]


async def test_agent_decision_trace(brain):
    from app.services.brain_agent import answer

    result = await answer("Trace the decision to adopt human-in-loop validation.", actor_id="t1", actor_name="T")
    assert result["intent"] == "decision"
    assert ("Adopt human-in-loop validation before publication", "BASED_ON", "Validation SOP 2026") in [
        (s["from_label"], s["relationship"], s["to_label"]) for s in result["path"]
    ]


async def test_agent_impact(brain):
    from app.services.brain_agent import answer

    result = await answer("What breaks if Gevra goes down?", actor_id="t1", actor_name="T")
    assert result["intent"] == "impact"
    assert "Subsidiary Production Brief" in result["answer"]


async def test_agent_reports_missing_evidence(brain):
    from app.services.brain_agent import answer

    await brain.run(
        "MERGE (i:Issue {id: 'issue-orphan'}) SET i.title = 'Orphan dispatch backlog', i.name = 'Orphan dispatch backlog', i.status = 'open'"
    )
    result = await answer("Who owns the orphan dispatch backlog issue?", actor_id="t1", actor_name="T")
    assert result["tool"] == "issue_investigation"
    assert "missing ownership evidence" in result["answer"]
    assert not any(s["kind"] in ("Decision", "Document", "Fact") for s in result["sources"])

    await brain.run(
        "MATCH (i:Issue {id: 'issue-orphan'}), (p:Project {id: 'proj-land-rehab'}) MERGE (i)-[:AFFECTS]->(p)"
    )
    result = await answer("Who owns the orphan dispatch backlog issue?", actor_id="t1", actor_name="T")
    assert "No decision in the graph supports this issue" in result["answer"]


async def test_agent_brief_reports_relate(brain):
    from app.services.brain_agent import brief

    data = await brief()
    assert data["graph"] == "relate"
    assert data["counts"]["Person"] == 5
    assert data["central_people"]
    assert all("score" in person for person in data["central_people"])
    assert "undirected" in data["centrality_method"]


# 17–18. API ----------------------------------------------------------------------------------

@pytest.fixture
async def api(brain):
    import httpx

    from app.api.deps import get_current_user
    from app.main import app

    class _User:
        id = "api-user"
        name = "API Officer"
        role = "Administrator"
        status = "active"

    async def _user():
        return _User()

    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        yield client, app, get_current_user, _user
    app.dependency_overrides.clear()


async def test_health_reports_relate(api):
    client, *_ = api
    body = (await client.get("/health")).json()
    assert body["status"] == "ok" and body["graph"] == "relate"
    assert body["graph_store"]["file_backed"] is True and body["graph_store"]["nodes"] > 30
    assert body["graph_store"]["store_available"] is True


async def test_brain_requires_authentication(api):
    client, *_ = api
    resp = await client.post("/api/brain/ask", json={"question": "Who owns Gevra?"})
    assert resp.status_code == 401
    resp = await client.post("/api/brain/ask", json={"question": "x"}, headers={"Authorization": "Bearer not-a-jwt"})
    assert resp.status_code == 401


async def test_brain_ask_and_record_over_api(api):
    client, app, dep, user = api
    app.dependency_overrides[dep] = user
    resp = await client.post(
        "/api/brain/ask",
        json={"question": "Who owns the ECL offtake variance issue and what decision supports the response?"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["tool"] == "issue_investigation" and body["path"] and "MATCH (i:Issue)" in body["cypher"]

    resp = await client.post("/api/brain/decisions", json={
        "title": "Escalate ECL rake allocation to the Railway Board",
        "summary": "API test", "decidedBy": "Vikram Sethi",
        "basedOn": "Parliamentary Question Log", "affects": "House Question Turnaround",
    })
    assert resp.status_code == 201, resp.text
    created = resp.json()
    assert created["kind"] == "Decision" and set(created["links"]) == {"DECIDED_BY", "BASED_ON", "AFFECTS"}
    rows = await brain_rows(client, created["id"])
    assert rows[0]["person"] == "Vikram Sethi" and rows[0]["affectsId"] == "proj-house"

    brief = (await client.get("/api/brain/brief")).json()
    assert brief["graph"] == "relate"
    assert brief["store"]["engine"] == "relate" and brief["store"]["fileBacked"] is True
    assert brief["store"]["storageMode"] == "file" and brief["store"]["nodes"] > 30
    assert brief["store"]["deploymentPersistence"] == "unknown"
    assert any(d["title"] == "Escalate ECL rake allocation to the Railway Board" for d in brief["recentDecisions"])


async def brain_rows(_client, decision_id):
    from app.infrastructure.graph import company_brain

    return await company_brain.run(company_brain.DECISION_BY_ID, {"id": decision_id})


async def test_fact_endpoint_writes_fact_extracted_from_document(api, brain):
    client, app, dep, user = api
    app.dependency_overrides[dep] = user
    resp = await client.post("/api/brain/facts", json={
        "statement": "Gevra dispatch recovered to plan in week 32.",
        "document": "Q1 Production Annexure", "confidence": 0.8, "pageRef": 7,
    })
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["kind"] == "Fact" and body["links"] == ["EXTRACTED_FROM"]
    assert "Deprecation" not in resp.headers
    rows = await brain.run(
        "MATCH (f:Fact {id: $id})-[:EXTRACTED_FROM]->(d:Document) "
        "RETURN f.statement AS s, f.confidence AS c, f.pageRef AS p, d.id AS doc",
        {"id": body["id"]},
    )
    assert rows == [{"s": "Gevra dispatch recovered to plan in week 32.", "c": 0.8, "p": 7, "doc": "doc-q1-annexure"}]
    # no Decision was created by a fact write
    assert (await brain.run("MATCH (d:Decision {id: $id}) RETURN d", {"id": body["id"]})) == []

    by_id = await client.post("/api/brain/facts", json={
        "statement": "Second fact by document id.", "document": "doc-jharia-note", "confidence": 1, "pageRef": 1,
    })
    assert by_id.status_code == 201, by_id.text


async def test_fact_endpoint_rejects_unknown_document_and_bad_values(api, brain):
    client, app, dep, user = api
    app.dependency_overrides[dep] = user
    before = await _counts(brain)
    resp = await client.post("/api/brain/facts", json={
        "statement": "Orphan fact.", "document": "No Such Document", "confidence": 0.5, "pageRef": 1,
    })
    assert resp.status_code == 404 and "No Document" in resp.json()["detail"]
    for bad in ({"confidence": 1.5, "pageRef": 1}, {"confidence": 0.5, "pageRef": 0}):
        resp = await client.post("/api/brain/facts", json={"statement": "x", "document": "Jharia Status Note", **bad})
        assert resp.status_code == 422, bad
    resp = await client.post("/api/brain/decisions", json={"title": "", "summary": "s", "decidedBy": "a", "basedOn": "b", "affects": "c"})
    assert resp.status_code == 422
    assert await _counts(brain) == before  # nothing written by rejected requests


async def test_legacy_facts_endpoint_still_records_a_decision(api, brain):
    client, app, dep, user = api
    app.dependency_overrides[dep] = user
    resp = await client.post("/api/brain/facts", json={
        "title": "Legacy client decision", "summary": "Old payload shape",
        "decidedBy": "Ananya Rao", "basedOn": "Validation SOP 2026", "affects": "Legacy Record Digitisation",
    })
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["id"].startswith("dec-") and body["title"] == "Legacy client decision" and body["kind"] == "Decision"
    assert resp.headers.get("Deprecation") == "true"
    rows = await brain_rows(client, body["id"])
    assert rows[0]["person"] == "Ananya Rao" and rows[0]["affectsId"] == "proj-digitisation"


async def test_write_endpoints_require_authentication(api):
    client, *_ = api
    for path, body in (
        ("/api/brain/decisions", {"title": "t", "summary": "s", "decidedBy": "a", "basedOn": "b", "affects": "c"}),
        ("/api/brain/facts", {"statement": "s", "document": "d", "confidence": 0.5, "pageRef": 1}),
    ):
        assert (await client.post(path, json=body)).status_code == 401
    assert (await client.get("/api/brain/brief")).status_code == 401


async def test_brain_returns_503_when_store_unavailable(api, store):
    from app.infrastructure.graph.relate_client import close_graph

    client, app, dep, user = api
    app.dependency_overrides[dep] = user
    close_graph()
    lock = relate.connect(store)
    try:
        resp = await client.post("/api/brain/ask", json={"question": "What knowledge gaps exist?"})
        assert resp.status_code == 503
        assert "Relate" in resp.json()["detail"]
        for path, body in (
            ("/api/brain/decisions", {"title": "t", "summary": "s", "decidedBy": "a", "basedOn": "b", "affects": "c"}),
            ("/api/brain/facts", {"statement": "s", "document": "Jharia Status Note", "confidence": 0.5, "pageRef": 1}),
        ):
            assert (await client.post(path, json=body)).status_code == 503, path
        assert (await client.get("/api/brain/brief")).status_code == 503
        health = (await client.get("/health")).json()
        assert health["status"] == "degraded" and health["graph"] == "down"
    finally:
        lock.close()
        close_graph()
