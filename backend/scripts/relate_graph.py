"""Seed, inspect, query and export the Company Brain's embedded Relate store.

Run from the backend directory (it reads RELATE_STORE_PATH like the API does):

    python scripts/relate_graph.py seed              # idempotent; safe to repeat
    python scripts/relate_graph.py info              # store path, size, label and relationship counts
    python scripts/relate_graph.py query "MATCH (p:Person) RETURN p.name AS name"
    python scripts/relate_graph.py export graph.json # nodes + relationships as JSON
    python scripts/relate_graph.py reset --yes       # delete the store file/directory, then re-seed

A Relate store accepts one writing process at a time, so stop the API before `seed` or
`reset`. `info`, `query` and `export` open the store read-only, which also needs the API
stopped for a single-file (.rl) store.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("JWT_SECRET", "relate-graph-cli")  # Settings requires it; unused here

from app.config import settings  # noqa: E402
from app.infrastructure.db.seed import SUBSIDIARIES  # noqa: E402
from app.infrastructure.graph import company_brain  # noqa: E402
from app.infrastructure.graph.relate_client import close_graph, store_path  # noqa: E402


def _read_only():
    import relate

    path = store_path()
    if path == ":memory:" or not os.path.exists(path):
        sys.exit(f"No Relate store at {path}. Run `seed` first.")
    return relate.connect(path, read_only=True)


def cmd_seed(_args) -> None:
    async def go():
        await company_brain.seed_company_brain(SUBSIDIARIES)
        return await company_brain.run(
            "MATCH (n) WITH count(n) AS n OPTIONAL MATCH ()-[r]->() RETURN n, count(r) AS r"
        )

    try:
        rows = asyncio.run(go())
    finally:
        close_graph()
    print(f"Seeded {store_path()}: {rows[0]['n']} nodes, {rows[0]['r']} relationships")


def cmd_info(_args) -> None:
    import relate

    path = store_path()
    conn = _read_only()
    try:
        labels = conn.execute("MATCH (n) RETURN labels(n)[0] AS label, count(n) AS total ORDER BY label").fetchall()
        rels = conn.execute("MATCH ()-[r]->() RETURN type(r) AS type, count(r) AS total ORDER BY type").fetchall()
    finally:
        conn.close()
    size = os.path.getsize(path) if os.path.isfile(path) else sum(
        f.stat().st_size for f in Path(path).rglob("*") if f.is_file()
    )
    print(json.dumps({
        "engine": "relate",
        "relate_version": relate.__version__,
        "store_path": path,
        "storage_mode": "file" if path.endswith(".rl") else "directory",
        "store_bytes": size,
        "labels": {row["label"]: row["total"] for row in labels},
        "relationships": {row["type"]: row["total"] for row in rels},
    }, indent=2))


def cmd_query(args) -> None:
    conn = _read_only()
    try:
        rows = [dict(row) for row in conn.execute(args.cypher).fetchall()]
    finally:
        conn.close()
    print(json.dumps(rows, indent=2, default=str))


def cmd_export(args) -> None:
    conn = _read_only()
    try:
        nodes = [dict(r) for r in conn.execute(
            "MATCH (n) RETURN n.id AS id, labels(n) AS labels, properties(n) AS properties ORDER BY id"
        ).fetchall()]
        rels = [dict(r) for r in conn.execute(
            "MATCH (a)-[r]->(b) RETURN a.id AS source, type(r) AS type, b.id AS target ORDER BY source, type, target"
        ).fetchall()]
    finally:
        conn.close()
    Path(args.output).write_text(json.dumps({"nodes": nodes, "relationships": rels}, indent=2, default=str), encoding="utf-8")
    print(f"Exported {len(nodes)} nodes and {len(rels)} relationships to {args.output}")


def cmd_reset(args) -> None:
    if not args.yes:
        sys.exit("Refusing to delete the store without --yes.")
    path = store_path()
    if path == ":memory:":
        sys.exit("Nothing to reset for an in-memory store.")
    if os.path.isdir(path):
        shutil.rmtree(path)
    elif os.path.exists(path):
        os.remove(path)
    print(f"Deleted {path}")
    cmd_seed(args)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("seed").set_defaults(func=cmd_seed)
    sub.add_parser("info").set_defaults(func=cmd_info)
    q = sub.add_parser("query")
    q.add_argument("cypher")
    q.set_defaults(func=cmd_query)
    e = sub.add_parser("export")
    e.add_argument("output")
    e.set_defaults(func=cmd_export)
    r = sub.add_parser("reset")
    r.add_argument("--yes", action="store_true")
    r.set_defaults(func=cmd_reset)
    args = parser.parse_args()
    print(f"RELATE_STORE_PATH={settings.relate_store_path}", file=sys.stderr)
    args.func(args)


if __name__ == "__main__":
    main()
