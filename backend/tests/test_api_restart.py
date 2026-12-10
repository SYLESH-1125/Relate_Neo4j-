"""Restart persistence through a real API process.

Starts the real FastAPI app under uvicorn in a child process against a real Relate ``.rl`` file,
records a decision over HTTP, stops the process, starts a new one on the same file and checks
the decision and the node/relationship counts over HTTP again.

Two things are replaced in the child, and nothing in the graph path is:
* the Postgres seed in the lifespan (no Postgres in this test; it is unrelated to the graph);
* the JWT user lookup (``get_current_user``), which also needs Postgres. Auth itself is covered
  by ``test_brain_requires_authentication`` / ``test_write_endpoints_require_authentication``.

The first stop is graceful (lifespan shutdown -> ``close_graph`` checkpoints the store). The
second is a hard kill, so the last write must survive without a clean close.
"""

import os
import socket
import subprocess
import sys
import textwrap
import time
from pathlib import Path

import pytest

pytest.importorskip("relate")
httpx = pytest.importorskip("httpx")

BACKEND_DIR = Path(__file__).resolve().parents[1]
STARTUP_TIMEOUT_S = int(os.environ.get("API_STARTUP_TIMEOUT_S", "300"))

LAUNCHER = textwrap.dedent(
    """
    import sys, threading
    import uvicorn
    import app.main as main
    from app.api.deps import get_current_user

    async def _no_postgres_seed(_db):
        return None

    class _User:
        id = "restart-user"
        name = "Restart Officer"
        role = "Administrator"
        status = "active"

    async def _user():
        return _User()

    main.seed = _no_postgres_seed
    main.app.dependency_overrides[get_current_user] = _user
    server = uvicorn.Server(uvicorn.Config(main.app, host="127.0.0.1", port=int(sys.argv[1]), log_level="warning"))

    def _stop_when_stdin_closes():
        sys.stdin.read()
        server.should_exit = True

    threading.Thread(target=_stop_when_stdin_closes, daemon=True).start()
    server.run()
    print("api stopped cleanly", flush=True)
    """
)


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _start(store: str, port: int) -> subprocess.Popen:
    env = {
        **os.environ,
        "RELATE_STORE_PATH": store,
        "RELATE_SEED_ON_STARTUP": "true",
        "RELATE_DEPLOYMENT_PERSISTENCE": "volume",
        "EMBEDDINGS_ENABLED": "0",
        "JWT_SECRET": "pytest-only",
        "S3_ENDPOINT_URL": "http://127.0.0.1:9",
    }
    proc = subprocess.Popen(
        [sys.executable, "-c", LAUNCHER, str(port)],
        cwd=BACKEND_DIR, env=env, stdin=subprocess.PIPE,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    )
    # Importing the app (pandas, matplotlib, reportlab, boto3, ...) is slow on some machines.
    deadline = time.monotonic() + STARTUP_TIMEOUT_S
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise AssertionError(f"API exited early:\n{proc.stdout.read()}")
        try:
            body = httpx.get(f"http://127.0.0.1:{port}/health", timeout=2).json()
            if body.get("graph_store", {}).get("up"):
                return proc
        except httpx.HTTPError:
            pass
        time.sleep(0.5)
    proc.kill()
    raise AssertionError(f"API did not become healthy in {STARTUP_TIMEOUT_S} s")


def _stop_gracefully(proc: subprocess.Popen) -> str:
    proc.stdin.close()
    out = proc.stdout.read()
    assert proc.wait(timeout=60) == 0, out
    return out


def _health(port: int) -> dict:
    body = httpx.get(f"http://127.0.0.1:{port}/health", timeout=10).json()
    assert body["status"] == "ok" and body["graph"] == "relate", body
    return body["graph_store"]


def _record(port: int, title: str) -> str:
    resp = httpx.post(
        f"http://127.0.0.1:{port}/api/brain/decisions",
        json={
            "title": title, "summary": "Written before a restart.", "decidedBy": "Vikram Sethi",
            "basedOn": "Parliamentary Question Log", "affects": "House Question Turnaround",
        },
        timeout=30,
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


def _recent_titles(port: int) -> list[str]:
    brief = httpx.get(f"http://127.0.0.1:{port}/api/brain/brief", timeout=30).json()
    return [d["title"] for d in brief["recentDecisions"]]


def test_decision_survives_api_restart(tmp_path):
    store = str(tmp_path / "api_restart.rl")
    port = _free_port()

    first = _start(store, port)
    out = ""
    try:
        seeded = _health(port)
        assert seeded["file_backed"] is True and seeded["deployment_persistence"] == "volume"
        _record(port, "Decision recorded before a graceful restart")
        after_write = _health(port)
        assert after_write["nodes"] == seeded["nodes"] + 1  # one Decision; person/doc/project merged
        assert after_write["relationships"] == seeded["relationships"] + 3
    finally:
        if first.poll() is None:
            out = _stop_gracefully(first)
    assert "api stopped cleanly" in out

    second = _start(store, port)
    try:
        reopened = _health(port)
        # the boot seed is re-applied (idempotent MERGE) and the runtime write is still there
        assert (reopened["nodes"], reopened["relationships"]) == (after_write["nodes"], after_write["relationships"])
        assert "Decision recorded before a graceful restart" in _recent_titles(port)
        _record(port, "Decision recorded before a hard kill")
        before_kill = _health(port)
    finally:
        second.kill()  # no lifespan shutdown, no close_graph()
        second.wait(timeout=60)

    third = _start(store, port)
    try:
        after_kill = _health(port)
        assert (after_kill["nodes"], after_kill["relationships"]) == (before_kill["nodes"], before_kill["relationships"])
        titles = _recent_titles(port)
        assert "Decision recorded before a graceful restart" in titles
        assert "Decision recorded before a hard kill" in titles
    finally:
        if third.poll() is None:
            _stop_gracefully(third)
