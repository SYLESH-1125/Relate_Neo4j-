"""Embedded Relate graph store for the Company Brain.

Relate (``pip install relate-db``, ``import relate``) runs inside this process: there is no
graph server to reach. The store is a file-backed single file (``*.rl``) or directory whose path
comes from ``RELATE_STORE_PATH``. Whether that file survives a container or host restart is a
property of the deployment, not of Relate; it is declared by ``RELATE_DEPLOYMENT_PERSISTENCE``.

Two properties of the Relate Python API shape this module (see https://relatedb.ai/docs/):

* Connections are thread-affine (DB-API ``threadsafety = 1``): a connection may only be used by
  the thread that opened it. Every statement therefore runs on one dedicated worker thread that
  owns the connection; async callers await it through ``asyncio.wrap_future``.
* A file-backed store allows one writing open at a time, across all processes. A second open
  raises ``OperationalError: storage locked``. The API must run with a single worker process
  (``WEB_CONCURRENCY=1``); a locked store surfaces as ``GraphUnavailable``.
"""

from __future__ import annotations

import asyncio
import logging
import os
import threading
from concurrent.futures import Future, ThreadPoolExecutor
from pathlib import Path
from typing import Any

from app.config import settings

log = logging.getLogger(__name__)

ENGINE = "relate"


class GraphUnavailable(RuntimeError):
    """The Relate store cannot be opened. Company Brain answers cannot be produced without it."""


_executor: ThreadPoolExecutor | None = None
_executor_lock = threading.Lock()
# Only ever touched from the worker thread.
_conn: Any = None
_conn_path: str | None = None


def store_path() -> str:
    """Resolved store location. ``:memory:`` is passed through untouched."""
    raw = settings.relate_store_path
    if raw == ":memory:":
        return raw
    return str(Path(raw).expanduser().resolve())


def _worker() -> ThreadPoolExecutor:
    global _executor
    with _executor_lock:
        if _executor is None:
            _executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="relate-graph")
        return _executor


def _open_on_worker() -> Any:
    """Open (or reuse) the connection. Runs on the worker thread only."""
    global _conn, _conn_path
    path = store_path()
    if _conn is not None and not _conn.closed and _conn_path == path:
        return _conn
    if _conn is not None and not _conn.closed:
        _conn.close()
    import relate

    if path != ":memory:":
        target = Path(path)
        parent = target.parent if target.suffix == ".rl" else target
        parent.mkdir(parents=True, exist_ok=True)
    try:
        _conn = relate.connect(path)
    except relate.OperationalError as exc:
        _conn = None
        raise GraphUnavailable(f"Relate store cannot be opened at {path}: {exc}") from exc
    _conn_path = path
    log.info("Relate store opened at %s", path)
    return _conn


def _to_python(value: Any) -> Any:
    if isinstance(value, list):
        return [_to_python(item) for item in value]
    if isinstance(value, dict):
        return {key: _to_python(item) for key, item in value.items()}
    labels = getattr(value, "labels", None)
    properties = getattr(value, "properties", None)
    if properties is not None and labels is not None:
        return {"labels": list(labels), "properties": dict(properties)}
    if properties is not None and hasattr(value, "type"):
        return {"type": value.type, "properties": dict(properties)}
    return value


def _execute_on_worker(query: str, params: dict | None) -> list[dict[str, Any]]:
    import relate

    conn = _open_on_worker()
    try:
        cursor = conn.execute(query, params or {})
        return [{key: _to_python(val) for key, val in dict(row).items()} for row in cursor.fetchall()]
    except relate.OperationalError as exc:
        raise GraphUnavailable(f"Relate store error: {exc}") from exc


def _submit(fn, *args) -> Future:
    return _worker().submit(fn, *args)


def run_sync(query: str, params: dict | None = None) -> list[dict[str, Any]]:
    """Execute one parameterized Cypher statement and return plain-dict rows."""
    return _submit(_execute_on_worker, query, params).result()


async def run(query: str, params: dict | None = None) -> list[dict[str, Any]]:
    return await asyncio.wrap_future(_submit(_execute_on_worker, query, params))


async def ping() -> bool:
    try:
        rows = await run("RETURN 1 AS ok")
        return bool(rows) and rows[0].get("ok") == 1
    except Exception:
        log.exception("Relate ping failed")
        return False


def _store_bytes(path: str) -> int | None:
    if path == ":memory:" or not os.path.exists(path):
        return None
    if os.path.isfile(path):
        return os.path.getsize(path)
    total = 0
    for root, _dirs, files in os.walk(path):
        for name in files:
            try:
                total += os.path.getsize(os.path.join(root, name))
            except OSError:
                pass
    return total


DEPLOYMENT_PERSISTENCE_VALUES = ("volume", "ephemeral", "unknown")


def storage_mode(path: str) -> str:
    if path == ":memory:":
        return "memory"
    return "file" if path.endswith(".rl") else "directory"


def deployment_persistence(path: str) -> str:
    """Declared host persistence. ``none`` for an in-memory store; unrecognised values -> unknown."""
    if path == ":memory:":
        return "none"
    value = (settings.relate_deployment_persistence or "").strip().lower()
    return value if value in DEPLOYMENT_PERSISTENCE_VALUES else "unknown"


async def status() -> dict[str, Any]:
    """Health details for /health.

    ``file_backed`` only says Relate writes to disk at ``store_path``. ``deployment_persistence``
    says whether the host keeps that disk across restarts, and is declared, not detected.
    """
    path = store_path()
    mode = storage_mode(path)
    info: dict[str, Any] = {
        "engine": ENGINE,
        "store_path": settings.relate_store_path,
        "storage_mode": mode,
        "file_backed": mode != "memory",
        "deployment_persistence": deployment_persistence(path),
    }
    try:
        import relate

        info["relate_version"] = getattr(relate, "__version__", None)
        rows = await run(
            "MATCH (n) WITH count(n) AS nodes "
            "OPTIONAL MATCH ()-[r]->() RETURN nodes, count(r) AS relationships"
        )
        info["nodes"] = int(rows[0]["nodes"]) if rows else 0
        info["relationships"] = int(rows[0]["relationships"]) if rows else 0
        info["up"] = True
    except Exception as exc:  # noqa: BLE001 — health must never raise
        info["up"] = False
        info["error"] = str(exc)
    info["store_available"] = info["up"]
    info["store_exists"] = path != ":memory:" and os.path.exists(path)
    info["store_bytes"] = _store_bytes(path)
    return info


def _close_on_worker() -> None:
    global _conn, _conn_path
    if _conn is not None and not _conn.closed:
        _conn.close()  # rolls back any open transaction, checkpoints, releases the writer lock
        log.info("Relate store closed at %s", _conn_path)
    _conn = None
    _conn_path = None


def close_graph() -> None:
    """Checkpoint and close the store. Safe to call repeatedly; the next query reopens it."""
    global _executor
    with _executor_lock:
        executor = _executor
        _executor = None
    if executor is None:
        return
    try:
        executor.submit(_close_on_worker).result()
    finally:
        executor.shutdown(wait=True)
